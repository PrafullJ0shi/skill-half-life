"""Rank-persistence half-life from per-window wallet results."""
import numpy as np
import pandas as pd
from . import config as C


def window_table(daily, start, n_windows=6, size=C.HL_WINDOW_DAYS):
    """daily: address, day (date), net, closes, open_vol. Returns net, closes, open_vol matrices (wallet x window)."""
    day0 = pd.Timestamp(start)
    k = ((pd.to_datetime(daily.day) - day0).dt.days // size)
    d = daily.assign(w=k)
    d = d[(d.w >= 0) & (d.w < n_windows)]
    g = d.groupby(["address", "w"]).agg(net=("net", "sum"), closes=("closes", "sum"), open_vol=("open_vol", "sum")).reset_index()
    out = {}
    for col in ["net", "closes", "open_vol"]:
        out[col] = g.pivot(index="address", columns="w", values=col).reindex(columns=range(n_windows))
    return out


def _spearman_pair(x, y):
    m = x.notna() & y.notna()
    if m.sum() < 30:
        return np.nan
    return float(np.corrcoef(x[m].rank(), y[m].rank())[0, 1])


def persistence_curve(metric, closes, max_lag=5, min_closes=C.HL_MIN_CLOSES_WIN):
    """Mean Spearman between window i and i+k over all i, for k = 1..max_lag."""
    m = metric.where(closes >= min_closes)
    n = m.shape[1]
    out = []
    for k in range(1, max_lag + 1):
        r = [_spearman_pair(m[i], m[i + k]) for i in range(n - k)]
        out.append(np.nanmean(r))
    return np.array(out)


def excess_curve(metric, closes, max_lag=5, min_closes=C.HL_MIN_CLOSES_WIN):
    """Top decile in window i: mean percentile rank in window i+k minus 0.5, averaged over i."""
    m = metric.where(closes >= min_closes)
    pct = m.rank(pct=True)
    n = m.shape[1]
    out = []
    for k in range(1, max_lag + 1):
        v = []
        for i in range(n - k):
            top = pct[i] >= 0.9
            later = pct[i + k][top].dropna()
            if len(later) >= 20:
                v.append(later.mean() - 0.5)
        out.append(np.mean(v) if v else np.nan)
    return np.array(out)


def half_life(curve, size=C.HL_WINDOW_DAYS, floor=0.05):
    """Days until the curve falls to half of its lag-1 value. Returns (value, note)."""
    c0 = curve[0]
    if not np.isfinite(c0) or c0 < floor:
        return None, "no persistence to halve"
    target = c0 / 2
    for k in range(1, len(curve)):
        if curve[k] <= target:
            x0, x1 = curve[k - 1], curve[k]
            frac = (x0 - target) / (x0 - x1) if x0 != x1 else 0
            return float((k + frac) * size), "interpolated"
    return None, f"longer than {len(curve) * size} days"
