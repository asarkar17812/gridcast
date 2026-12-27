"""Idealised price-taking battery: schedule by linear programme, settle at realised price.

Cash flow is SIMULATED energy arbitrage only. Price-taking: its trades do not move
the price. No bids (see dispatch.py), fees, reserves, outages, network limits or
degradation beyond the throughput cost.

A row is one hour, so MW and MWh are the same number. For five-minute rows
shortrange.py passes a twelfth of the power.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import sparse
from scipy.optimize import Bounds, LinearConstraint, milp


@dataclass(frozen=True)
class Battery:
    energy_mwh: float = 20.0
    power_mw: float = 10.0
    eta_charge: float = 0.95  # stored per MWh bought
    eta_discharge: float = 0.95  # sold per MWh taken out of storage
    start_fraction: float = 0.5  # level at which every day starts and ends
    throughput_cost: float = 0.0  # USD per MWh charged or discharged

    @property
    def start_mwh(self) -> float:
        return self.energy_mwh * self.start_fraction


def optimise(price: np.ndarray, day: np.ndarray, b: Battery, start: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Best hourly (charge, discharge) MW for a price path.

    Every day starts and ends at the same state of charge, so days are
    independent and policies are comparable. ``start`` (one value per row, read
    at each day's first row) replaces the starting level when re-planning a day
    that is already under way. Hours where the relaxation charges
    and discharges at once (only profitable at negative prices) are re-solved
    with a binary for the whole day.
    """
    start = np.full(len(price), b.start_mwh) if start is None else start
    charge, discharge = _solve(price, day, b, start, integer=False)
    clash = np.unique(day[(charge > 1e-6) & (discharge > 1e-6)])
    if len(clash):
        pick = np.isin(day, clash)
        charge[pick], discharge[pick] = _solve(price[pick], day[pick], b, start[pick], integer=True)
    return charge, discharge


def _solve(price, day, b: Battery, start, integer: bool):
    n = len(price)
    eye = sparse.identity(n, format="csr")
    first = np.r_[True, day[1:] != day[:-1]]
    last = np.r_[first[1:], True]
    previous = sparse.diags((~first[1:]).astype(float), -1, shape=(n, n))
    zero = sparse.csr_matrix((n, n))
    # x = [charge, discharge, state at end of hour, (is_charging)]
    balance = [-b.eta_charge * eye, eye / b.eta_discharge, eye - previous]
    rhs = np.where(first, start, 0.0)
    cost = np.r_[price + b.throughput_cost, -price + b.throughput_cost, np.zeros(n)]
    low = np.r_[np.zeros(2 * n), np.where(last, b.start_mwh, 0.0)]
    high = np.r_[np.full(2 * n, b.power_mw), np.where(last, b.start_mwh, b.energy_mwh)]
    kind = np.zeros(3 * n)
    constraints = []
    if integer:
        balance.append(zero)
        cost, low, high = np.r_[cost, np.zeros(n)], np.r_[low, np.zeros(n)], np.r_[high, np.ones(n)]
        kind = np.r_[kind, np.ones(n)]
        constraints = [
            LinearConstraint(sparse.hstack([eye, zero, zero, -b.power_mw * eye]), -np.inf, 0),
            LinearConstraint(sparse.hstack([zero, eye, zero, b.power_mw * eye]), -np.inf, b.power_mw),
        ]
    constraints.append(LinearConstraint(sparse.hstack(balance), rhs, rhs))
    r = milp(cost, constraints=constraints, bounds=Bounds(low, high), integrality=kind)
    if r.status != 0:  # re-planning can start a rounding error outside the last level that still closes the day
        slack = np.zeros(len(cost))
        slack[2 * n : 3 * n] = 1e-6
        r = milp(cost, constraints=constraints, bounds=Bounds(low - slack, high + slack), integrality=kind)
    if r.status != 0:
        raise RuntimeError(f"solver: {r.message}")
    return r.x[:n].copy(), r.x[n : 2 * n].copy()


def fixed_clock(hour: np.ndarray, b: Battery) -> tuple[np.ndarray, np.ndarray]:
    """No forecast at all: fill overnight, sell in the early evening, refill to start level.

    Each move takes two hours, so a battery that needs longer to fill or empty is refused.
    """
    c, d = np.zeros(len(hour)), np.zeros(len(hour))
    fill = (b.energy_mwh - b.start_mwh) / b.eta_charge / 2
    refill = b.start_mwh / b.eta_charge / 2
    c[np.isin(hour, [3, 4])] = fill
    d[np.isin(hour, [17, 18])] = b.energy_mwh * b.eta_discharge / 2
    c[np.isin(hour, [22, 23])] = refill
    if max(c.max(), d.max()) > b.power_mw + 1e-9:
        raise ValueError(f"the fixed clock needs {max(fill, refill, b.energy_mwh * b.eta_discharge / 2):.1f} MW, but this battery has {b.power_mw:g} MW")
    return c, d


def cash_flow(charge, discharge, realised, b: Battery) -> np.ndarray:
    return realised * (discharge - charge) - b.throughput_cost * (charge + discharge)


def state_of_charge(charge, discharge, day, b: Battery) -> np.ndarray:
    """State at the end of each hour, restarting every day at the start level."""
    step = b.eta_charge * charge - discharge / b.eta_discharge
    first = np.r_[True, day[1:] != day[:-1]]
    total = np.cumsum(step)
    before = np.where(first, total - step, 0.0)
    offset = before[np.maximum.accumulate(np.where(first, np.arange(len(step)), 0))]
    return b.start_mwh + total - offset
