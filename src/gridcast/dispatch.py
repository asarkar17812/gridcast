"""Simulate a battery that revises its plan before every hour.

Both modes start and end every day half full and use an expected-price table
``view``: one row per hour t, one column per lead, holding the price expected for
hour t + lead when bids for t closed. Hours beyond the last column use the
day-ahead price.

- ``fixed_schedule``: commit to a quantity for the hour; settles on hourly prices.
- ``price_bids``: commit to a selling and a buying price for the hour; the battery
  then follows actual five-minute prices. No forecast is needed for this to work,
  so it is the harder benchmark for one.
"""
from __future__ import annotations

import numpy as np
from scipy.ndimage import maximum_filter1d

from gridcast.battery import Battery, cash_flow, optimise

BINS = 12  # five-minute bins per hour
MIN_OFFER = 2.0  # MWh: always keep an offer in for at least this much, in case the battery is not where expected
CARRY = 0.7  # share of the last known price gap assumed to hold until the hour starts, for every view alike
TIE_DRAWS = 5  # day-ahead prices are whole cents, so equal plans are common: average over random choices


def day_ahead_view(dam: np.ndarray, leads: int) -> np.ndarray:
    """The view of someone with no short-range forecast: day-ahead prices for t, t+1, ..."""
    padded = np.r_[dam, np.full(leads, dam[-1])]
    return np.stack([padded[k : k + len(dam)] for k in range(leads)], axis=1)


def _layout(day: np.ndarray):
    day = np.unique(day, return_inverse=True)[1]
    first = np.r_[True, day[1:] != day[:-1]]
    position = np.arange(len(day)) - np.maximum.accumulate(np.where(first, np.arange(len(day)), 0))
    return day, position


def _path(view: np.ndarray, dam: np.ndarray, day: np.ndarray, position: np.ndarray, now: int):
    """Expected price for every remaining hour of each day, as seen before hour ``now``."""
    rest = np.isin(day, day[position == now]) & (position >= now)
    ahead = position[rest] - now
    row = np.full(day.max() + 1, -1)
    row[day[position == now]] = np.flatnonzero(position == now)
    path = dam[rest].copy()
    near = ahead < view.shape[1]
    path[near] = view[row[day[rest][near]], ahead[near]]
    return rest, ahead, path


def fixed_schedule(view, dam, rt_hourly, day, b: Battery) -> np.ndarray:
    """Cash flow per day when each hour's quantity is fixed at bid close."""
    rng, draws = np.random.default_rng(0), []
    for _ in range(TIE_DRAWS):
        draws.append(_fixed_once(view + rng.uniform(0, 1e-4, view.shape), dam + rng.uniform(0, 1e-4, len(dam)), rt_hourly, day, b))
    return np.mean(draws, axis=0)


def _fixed_once(view, dam, rt_hourly, day, b: Battery) -> np.ndarray:
    day, position = _layout(day)
    charge, discharge = np.zeros(len(dam)), np.zeros(len(dam))
    level = np.full(day.max() + 1, b.start_mwh)
    for now in range(position.max() + 1):
        rest, ahead, path = _path(view, dam, day, position, now)
        c, d = optimise(path, day[rest], b, start=level[day[rest]])
        rows, act = np.flatnonzero(rest)[ahead == 0], ahead == 0
        charge[rows], discharge[rows] = c[act], d[act]
        level[day[rows]] = np.clip(level[day[rows]] + b.eta_charge * c[act] - d[act] / b.eta_discharge, 0, b.energy_mwh)
    if not np.allclose(level, b.start_mwh, atol=1e-5):
        raise AssertionError("a day did not close at the starting level")
    return np.bincount(day, cash_flow(charge, discharge, rt_hourly, b))


def ratio_nodes(ratio: np.ndarray, hour: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Spread of actual over expected price by clock hour, scaled to average one.

    Returns (24, m) values and m weights. Narrow top groups keep the spikes.
    """
    edges = np.array([0, 0.05, 0.15, 0.3, 0.45, 0.6, 0.75, 0.85, 0.92, 0.96, 0.98, 0.99, 1.0])
    table = np.empty((24, len(edges) - 1))
    for h in range(24):
        x = np.sort(ratio[(hour == h) & np.isfinite(ratio)])
        cut = np.round(edges * len(x)).astype(int)
        table[h] = [x[i:j].mean() for i, j in zip(cut[:-1], cut[1:])]
    weight = np.diff(edges)
    return table / (table @ weight)[:, None], weight


class _Value:
    """Worth of stored energy over the rest of the day, on a grid of levels."""

    def __init__(self, b: Battery, step: float = 0.25):
        self.b, self.step = b, step
        self.grid = np.arange(0, b.energy_mwh + step / 2, step)
        self.up = b.power_mw * b.eta_charge  # stored in a full hour of charging
        self.down = b.power_mw / b.eta_discharge  # drawn in a full hour of selling
        closed = np.abs(self.grid - b.start_mwh)
        self.end = -1e4 * closed  # leaving the day off target is ruled out in practice

    def at(self, value: np.ndarray, level: np.ndarray) -> np.ndarray:
        """Linear interpolation of (days, levels) at one or many levels per day."""
        x = np.clip(level, 0, self.b.energy_mwh) / self.step
        i = np.minimum(x.astype(int), len(self.grid) - 2)
        low, high = np.take_along_axis(value, i, 1), np.take_along_axis(value, i + 1, 1)
        return low + (high - low) * (x - i)

    def back(self, later: np.ndarray, price: np.ndarray, weight: np.ndarray) -> np.ndarray:
        """One hour earlier: average over prices of the best of selling, buying and waiting.

        Every reachable level is compared. A rule with one level to sell down to and
        one to buy up to is not enough: at negative prices both directions can look
        attractive, and ``later`` need not stay concave.
        """
        g, k = self.grid, self.b.throughput_cost
        gain, pay = (price - k) * self.b.eta_discharge, (price + k) / self.b.eta_charge  # USD per stored MWh
        best = np.broadcast_to(later[:, None, :], (*price.shape, len(g)))  # waiting
        for rate, reach in ((gain, -self.down), (pay, self.up)):
            net = later[:, None, :] - rate[:, :, None] * g
            steps = min(int(abs(reach) / self.step + 1e-9), len(g) - 1)
            size = steps + 1
            shift = steps - size // 2 if reach < 0 else -(size // 2)  # levels below, or levels above
            inside = maximum_filter1d(net, size, axis=2, mode="constant", cval=-np.inf, origin=shift)
            end = np.clip(g + reach, 0, self.b.energy_mwh)  # a full hour can end between two grid levels
            edge = self.at(later, np.broadcast_to(end, (len(later), len(g))))[:, None, :] - rate[:, :, None] * end
            best = np.maximum(best, np.maximum(inside, edge) + rate[:, :, None] * g)
        return np.einsum("dpl,p->dl", best, weight)


def price_bids(view, dam, rt_bins, day, hour, nodes, weight, b: Battery, raise_by: float = 0.0, delay: int = 0, trace: dict | None = None) -> np.ndarray:
    """Cash flow per day when each hour's selling and buying prices are fixed at bid close.

    The bid prices are the average worth of the energy a full hour would use, at
    the level the battery is expected to have when the hour starts. The level is
    last observed 75 minutes before; expected dispatch, given the last published
    five-minute price, fills the gap. The first column of ``view`` is not used:
    what matters is the worth of energy after the hour, not the price during it.

    ``raise_by`` lifts both bid prices by a fixed share, a benchmark that needs no
    forecast. ``delay`` makes the battery respond to the price that many
    five-minute intervals ago, while settling on the current one. ``trace``
    receives levels and bid prices.
    """
    signal = np.r_[np.full(delay, rt_bins.flat[0]), rt_bins.ravel()[: rt_bins.size - delay]].reshape(rt_bins.shape)
    # price ending 80 minutes before each hour, as a gap to its own hour's day-ahead price
    last_gap = np.r_[0.0, 0.0, rt_bins[:-2, 7] - dam[:-2]]
    day, position = _layout(day)
    n_days, n = day.max() + 1, position.max() + 1
    v = _Value(b)
    hours = np.bincount(day)
    level = np.full(n_days, b.start_mwh)
    history = np.full((n_days, n * BINS + 1), b.start_mwh)  # level before every bin
    sell_at, buy_at = np.full((n_days, n), np.inf), np.full((n_days, n), -np.inf)
    cash = np.zeros(n_days)
    tiny = 1e-9
    for now in range(n):
        rest, ahead, path = _path(view, dam, day, position, now)
        live = np.flatnonzero(hours > now)
        value = np.repeat(v.end[None, :], n_days, axis=0)
        for k in range(ahead.max(), 0, -1):  # value at the end of hour ``now``
            rows = np.flatnonzero(rest)[ahead == k]
            value[day[rows]] = v.back(value[day[rows]], path[ahead == k][:, None] * nodes[hour[rows]], weight)

        # level expected at the start of this hour
        seen = max((now - 1) * BINS - 3, 0)
        guess = history[:, seen].copy()
        for past, share in ((now - 2, 0.25), (now - 1, 1.0)):
            if past < 0:
                continue
            here = np.flatnonzero((position == past) & (hours[day] > now))
            keep = 1.0 if share < 1 else CARRY  # the first quarter-hour starts right after the last known price
            middle = np.maximum(dam[here] + keep * last_gap[here + now - past], 0.1 * np.abs(dam[here]))
            spread = middle[:, None] * nodes[hour[here]]
            p_sell = (spread >= sell_at[day[here], past][:, None]) @ weight
            p_buy = (spread <= buy_at[day[here], past][:, None]) @ weight
            guess[day[here]] += share * (p_buy * v.up - p_sell * v.down)
        guess = np.clip(guess, 0, b.energy_mwh)[:, None]

        after = (hours - now - 1)[:, None]  # full hours left once this one ends
        lowest = np.maximum(b.start_mwh - v.up * after, 0)  # from here the day can still close half full
        highest = np.minimum(b.start_mwh + v.down * after, b.energy_mwh)

        def offers(high, low):
            out = np.clip(high - lowest, 0, v.down)
            into = np.clip(highest - low, 0, v.up)
            with np.errstate(divide="ignore", invalid="ignore"):
                x = (v.at(value, high) - v.at(value, high - out)) / (out * b.eta_discharge) + b.throughput_cost
                y = (v.at(value, low + into) - v.at(value, low)) / (into / b.eta_charge) - b.throughput_cost
            return np.where(out > tiny, x, np.inf)[:, 0], np.where(into > tiny, y, -np.inf)[:, 0]

        x, y = offers(np.maximum(guess, lowest + MIN_OFFER), np.minimum(guess, highest - MIN_OFFER))
        plain_x, plain_y = offers(guess, guess)
        crossed = x < y  # near the close both can look attractive: go back to the expected level
        sell_at[live, now] = np.where(crossed, plain_x, x)[live] * (1 + raise_by)
        buy_at[live, now] = np.where(crossed, plain_y, y)[live] * (1 + raise_by)

        rows = np.flatnonzero(position == now)
        d = day[rows]
        for k in range(BINS):
            p, seen_price = rt_bins[rows, k], signal[rows, k]
            left = (hours[d] - now) - (k + 1) / BINS  # hours left in the day after this bin
            floor = np.maximum(b.start_mwh - v.up * left, 0)
            ceiling = np.minimum(b.start_mwh + v.down * left, b.energy_mwh)
            s = level[d]
            want = np.where(seen_price >= sell_at[d, now], -v.down / BINS, np.where(seen_price <= buy_at[d, now], v.up / BINS, 0.0))
            to = np.clip(s + want, floor, ceiling)  # the day must still be able to close half full
            to = np.clip(to, s - v.down / BINS, s + v.up / BINS)
            move = to - s
            sold, bought = np.maximum(-move, 0) * b.eta_discharge, np.maximum(move, 0) / b.eta_charge
            cash[d] += p * (sold - bought) - b.throughput_cost * (sold + bought)
            level[d] = to
            history[d, now * BINS + k + 1] = to
    if not np.allclose(level, b.start_mwh, atol=1e-6):
        raise AssertionError("a day did not close at the starting level")
    if trace is not None:
        trace.update(level=history, sell_at=sell_at, buy_at=buy_at)
    return cash
