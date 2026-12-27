"""Offline walk-forward experiments on archived Gridcast load forecasts. The results are discussed in docs/load_experiments.md.

    python scripts/load_experiments.py --year 2025 --regional
    python scripts/load_experiments.py --year 2026 --regional

Needs data/silver from build_load_inputs.py and load_check.py for 2024 to 2026. Prints the scores and saves nothing.
"""
import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from gridcast import load_score as ls  # noqa: E402


def features(x, base):
    day = x.local_day
    h = x.local_hour
    scale = (base.q95 - base.q05) / 4
    error = ((x.load - base.q50) / scale).where(ls.usable(x)).clip(-3, 3)
    z = pd.DataFrame(index=x.index)
    for name, mask in [('night', h < 6), ('ramp', h.between(6, 8))]:
        early = error[mask].groupby(day).mean()
        z[name] = day.map(early.shift(1, freq='D'))
    daily = error.groupby(day).mean()
    for n in (3, 14, 42):
        z[f'day{n}'] = day.map(daily.rolling(f'{n}D').mean().shift(2, freq='D'))
    by_hour = error.groupby([day, h]).mean().unstack()
    for n in (7, 28):
        avg = by_hour.rolling(f'{n}D').mean().shift(2, freq='D')
        z[f'hour{n}'] = avg.stack(future_stack=True).reindex(pd.MultiIndex.from_arrays([day, h])).to_numpy()
    z['week'] = day.map(daily.shift(7, freq='D'))
    z['correction'] = (base.q50 - x.iso) / scale
    z['bias'] = x.miss_hour_faded / scale
    z['morning'] = x.miss_morning / scale
    z['revision'] = (x.iso - x.iso_older) / scale
    z['hot'] = ((x.iso_day_max - 6500) / 2000).clip(0, 1)
    z['weekend'] = (x.weekday >= 5).astype(float)
    z['sin'] = np.sin(h * np.pi / 12)
    z['cos'] = np.cos(h * np.pi / 12)
    z['change'] = (x.blend_tmean - x.blend_tmean_1) / 4
    z['trend'] = (x.blend_tmean - x.blend_tmean_2) / 5
    z['season'] = x.year_cos
    z['cold'] = ((10 - x.blend_tmean) / 10).clip(lower=0)
    z['wind'] = (x.wind - 4) / 2
    z['cloud'] = (x.cloud - 50) / 40
    z['spread'] = x.site_spread - 1
    z['sunday'] = (x.weekday == 6).astype(float)
    z['after'] = x.after_holiday
    z['share'] = (x.iso / x.iso_state - .32) / .03
    z['level'] = (x.iso - 5500) / 1200
    # Demand responds in opposite directions in heating and cooling weather.
    heating = ((18 - x.blend_tmean) / 6).clip(0, 1)
    cooling = ((x.blend_tmean - 18) / 6).clip(0, 1)
    # The sign check discards magnitude before applying the same heating weight.
    z['heating_sign'] = heating * np.sign(z['trend'])
    for col in ['change', 'trend', 'wind', 'cloud', 'spread']:
        z['heating_' + col] = z[col] * heating
        z['signed_' + col] = z[col] * (heating - cooling)
    return z.fillna(0).clip(-3, 3), scale


def neighbors(files):
    deadline = files.local_time.dt.normalize() - pd.Timedelta(days=1) + pd.Timedelta(hours=10)
    f = files[files.file_mtime <= deadline].sort_values('file_date', ascending=False)
    return f.drop_duplicates(['valid_time','zone']).pivot(index='valid_time', columns='zone', values='value')


def regional(x, zones):
    w = x.blend_tmean
    z = pd.DataFrame(dict(iso=x.iso, solar=x.solar, morning=x.miss_morning, bias=x.miss_hour_faded,
                          lag=x.load_latest, last=x.load_last_week, hot=(w-18).clip(lower=0),
                          cold=(12-w).clip(lower=0), wet=(x.wet-16).clip(lower=0),
                          temp=(x.temp-19).clip(lower=0), holiday=x.holiday, sun=x.year_sin, cos=x.year_cos,
                          yesterday=(x.blend_tmean_1-18).clip(lower=0), cloud=x.cloud, wind=x.wind))
    return z.join(pd.get_dummies(x.weekday, prefix='wd', dtype=float)).join(zones.drop(columns=['N.Y.C.', 'NYISO']))


def regional_shift(train, now, y):
    m = train.median().fillna(0)
    t = train.fillna(m)
    sd = t.std().clip(lower=.01)
    a, b = ((v.fillna(m)-m).div(sd).clip(-5, 5).to_numpy() for v in (train, now))
    return b @ np.linalg.solve(a.T @ a + 12*np.eye(a.shape[1]), a.T @ y)


MORNING = ['night', 'ramp']
HISTORY = MORNING + ['day3', 'day14', 'day42', 'hour7', 'hour28', 'week']
ISO = ['correction', 'bias', 'morning', 'revision']
TIME = ['hot', 'weekend', 'sin', 'cos']
FRONT = ['change', 'trend', 'season']
CALENDAR = ['sunday', 'after']
WEATHER = FRONT + ['cold', 'wind', 'cloud', 'spread'] + CALENDAR
SHARE = ['share', 'level']
GROUPS = {
    'morning': MORNING, 'history': HISTORY, 'full': HISTORY + ISO + TIME,
    'front': FRONT, 'weather': WEATHER, 'context': TIME + WEATHER + SHARE,
    'all': HISTORY + ISO + TIME + WEATHER + SHARE, 'calendar': CALENDAR, 'share': SHARE,
    'temperature change': ['change', 'trend'],
    'exposure': ['wind', 'cloud', 'spread'],
    'heating': ['heating_change', 'heating_trend'],
    'heating change only': ['heating_change'],
    'heating trend only': ['heating_trend'],
    'heating sign only': ['heating_sign'],
    'signed': ['signed_change', 'signed_trend'],
    'signed weather': ['signed_change', 'signed_trend', 'signed_wind', 'signed_cloud', 'signed_spread'],
    'combined': ['change', 'trend', 'wind', 'cloud', 'spread'] + CALENDAR,
}


def forecast(x, base, year, zones=None):
    """Fit monthly on archived out-of-sample errors, using two days of embargo."""
    if not x.index.equals(base.index) or not x.index.is_unique or not x.index.is_monotonic_increasing:
        raise ValueError('Expected aligned, unique, chronological archives')
    if (base.q95 <= base.q05).any():
        raise ValueError('Expected positive interval widths')
    z, scale = features(x, base)
    target = ((x.load - base.q50) / scale).clip(-3, 3)
    designs = {}
    if zones is not None:
        reg = regional(x, zones)
        other = zones.columns.difference(['N.Y.C.', 'NYISO'])
        designs = {'regional': reg, 'local': reg.drop(columns=other), 'cross': reg[other]}
    test = x[x.local_day.dt.year == year]
    shifts = pd.DataFrame(index=test.index, columns=[*GROUPS, *designs], dtype=float)
    for month, rows in test.groupby(test.local_day.dt.to_period('M')):
        past = ls.usable(x) & (x.local_day < month.start_time - pd.Timedelta(days=2))
        for name, columns in GROUPS.items():
            a = z.loc[past, columns].to_numpy()
            weights = np.linalg.solve(a.T @ a + 2400 * np.eye(len(columns)), a.T @ target[past].to_numpy())
            shift = np.clip(z.loc[rows.index, columns].to_numpy() @ weights, -1, 1)
            shifts.loc[rows.index, name] = shift * scale.loc[rows.index]
        for name, design in designs.items():
            for h, block in rows.groupby('local_hour'):
                idx = x.index[past & (x.local_hour == h)]
                shifts.loc[block.index, name] = .5 * regional_shift(
                    design.loc[idx], design.loc[block.index], (x.load.loc[idx] - base.q50.loc[idx]).to_numpy()
                )

    ref = base.loc[test.index]
    forecasts = {'frozen': ref}
    for name, v in shifts.items():
        forecasts[name] = ref.add(v, axis=0)
    width = ref.sub(ref.q50, axis=0)
    hot = z.hot.loc[test.index]
    for name, delta in {'peak': .2 * hot, 'season': .2 * hot - .04,
                        'adaptive': .18 * hot + .1 * z.after.loc[test.index]}.items():
        forecasts[name] = ref + width.mul(delta, axis=0)
    # Exploratory guard introduced after inspecting summer 2026.
    keep_base = test.local_day.dt.month.isin([6, 7, 8]) | ~test.iso_day_max.lt(8000)
    forecasts['guarded weather'] = forecasts['signed weather'].where(~keep_base, ref, axis=0)
    for name, f in forecasts.items():
        if not np.isfinite(f.to_numpy()).all() or (np.diff(f.to_numpy(), axis=1) < 0).any():
            raise ValueError(f'Invalid quantiles for {name}')
    return forecasts


def trend_vs_sign(x, forecasts):
    """Paired savings from keeping the two-day change's magnitude. Positive favors trend."""
    trend, sign = forecasts['heating trend only'], forecasts['heating sign only']
    if not trend.index.equals(sign.index):
        raise ValueError('Heating forecasts must cover identical hours')
    rows = x.loc[trend.index]
    rows = rows[ls.usable(rows)]
    y = rows.load.to_numpy()
    a, b = (f.loc[rows.index].to_numpy() for f in (trend, sign))
    losses = {
        'MAE': (np.abs(a[:, ls.MIDDLE] - y), np.abs(b[:, ls.MIDDLE] - y)),
        'range loss': (ls.pinball(y, a), ls.pinball(y, b)),
    }
    # Resample whole local weeks together. Weight partial and DST weeks by their
    # usable hours, including in the denominator of each bootstrap replicate.
    week = rows.local_day.dt.to_period('W-SUN')
    totals = pd.DataFrame({k: old - new for k, (new, old) in losses.items()}, index=rows.index)
    sums = totals.assign(hours=1).groupby(week).sum()
    pick = np.random.default_rng(0).integers(0, len(sums), (4000, len(sums)))
    hours = sums.hours.to_numpy()[pick].sum(axis=1)
    out = {}
    for name, (new, old) in losses.items():
        draws = sums[name].to_numpy()[pick].sum(axis=1) / hours
        out[name] = {
            'MW': [totals[name].mean(), *np.quantile(draws, [.025, .975])],
            'gain': ls.gain(new, old, rows.index),
        }
    return out


def heating_sensitivity(x, forecasts):
    """Remove dates from the paired scores, leaving all fitted forecasts fixed."""
    rows = x.loc[forecasts['frozen'].index]
    rows = rows[ls.usable(rows)]
    names = ['heating', 'heating change only', 'heating trend only']
    losses = pd.DataFrame({
        name: ls.pinball(rows.load.to_numpy(), forecasts[name].loc[rows.index].to_numpy())
        for name in ['frozen', *names]
    }, index=rows.index)
    months = losses.groupby(rows.local_day.dt.to_period('M')).sum()
    weeks = losses.groupby(rows.local_day.dt.to_period('W-SUN')).sum()
    total = losses.sum()
    out = {}
    for name in names:
        remaining = 1 - (total[name] - months[name]) / (total.frozen - months.frozen)
        best = (weeks.frozen - weeks[name]).nlargest(3).index
        kept = weeks.drop(best).sum()
        out[name] = {
            'all': 1 - total[name] / total.frozen,
            'month omitted': str(remaining.idxmin()),
            'worst monthly omission': remaining.min(),
            'without best three weeks': 1 - kept[name] / kept.frozen,
            'weeks omitted': [str(w.start_time.date()) for w in best.sort_values()],
        }
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--year', type=int, choices=[2025, 2026], default=2025)
    parser.add_argument('--regional', action='store_true')
    args = parser.parse_args()
    folder = ROOT / 'data/silver'
    base = pd.concat(pd.read_parquet(folder / f'load_model_{y}.parquet') for y in range(2024, args.year + 1))
    x = pd.read_parquet(folder / 'load_inputs.parquet').loc[base.index]
    zones = neighbors(pd.read_parquet(folder / 'nyiso_load_forecast.parquet')) if args.regional else None
    forecasts = forecast(x, base, args.year, zones)
    ls.show(ls.compare(x, forecasts, 'frozen'))
    print('\nTwo-day trend savings versus direction alone (paired weekly 95% intervals)')
    for name, result in trend_vs_sign(x, forecasts).items():
        mw, low, high = result['MW']
        gain, lo, hi = result['gain']
        print(f"  {name}  {mw:+.3f} MW [{low:+.3f}, {high:+.3f}]  {gain:+.3%} [{lo:+.3%}, {hi:+.3%}]")
    print('\nHeating sensitivity (range loss gain, forecasts held fixed)')
    for name, result in heating_sensitivity(x, forecasts).items():
        print(f"  {name}  all {result['all']:+.3%}  "
              f"without {result['month omitted']} {result['worst monthly omission']:+.3%}  "
              f"without weeks starting {', '.join(result['weeks omitted'])} {result['without best three weeks']:+.3%}")
