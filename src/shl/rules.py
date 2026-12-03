"""Category rules. Pure functions on dataframes, no file access, so they can be tested."""
import numpy as np
import pandas as pd
from . import config as C


def good_in_w1(w1):
    return (w1.closes >= C.GOOD_MIN_CLOSES) & (w1.net >= C.GOOD_MIN_NET) & (w1.edge_bps >= C.GOOD_MIN_EDGE_BPS)


def lost_charm_locked(w1, w2):
    good = good_in_w1(w1)
    w2c = w2.reindex(w1.index)
    return good & (w2c.closes.fillna(0) >= C.W2_MIN_CLOSES) & (w2c.net < 0)


def lost_charm_full(w1, w3, w2):
    good = good_in_w1(w1)
    w3c = w3.reindex(w1.index)
    lost = good & (w3c.closes.fillna(0) >= C.W3_MIN_CLOSES) & (w3c.net < 0)
    w2n = w2.reindex(w1.index).net
    speed = np.where(w2n < 0, "fast", "slow")
    return lost, pd.Series(speed, index=w1.index)


def one_hit_wonder(wal12, orders, daily):
    """wal12: stats over W1+W2 (net, closes). orders: closing-order PnL. daily: per-day net.
    Returns a frame with flags A, B, C and the combined flag."""
    o = orders.sort_values(["address", "net"], ascending=[True, False])
    g = o.groupby("address").net
    best1 = g.max()
    second = o.groupby("address").net.apply(lambda s: s.nlargest(2).sum())
    bestday = daily.groupby("address").net.max()
    df = wal12[["net", "closes"]].copy()
    df["best1"], df["best2"], df["bestday"] = best1, second, bestday
    elig = (df.net >= C.OHW_MIN_NET) & (df.closes >= C.OHW_MIN_CLOSES)
    df["ruleA"] = elig & ((df.net - df.best1) <= 0)
    df["ruleB"] = elig & ((df.net - df.best2) <= 0)
    df["ruleC"] = elig & ((df.net - df.bestday) <= 0)
    df["ohw"] = df.ruleA | df.ruleB | df.ruleC
    df["eligible"] = elig
    return df


def skill_score(daily):
    """t-statistic of daily net PnL, for wallets with at least SKILL_MIN_DAYS active days."""
    g = daily.groupby("address").net
    n, m, s = g.count(), g.mean(), g.std(ddof=1)
    t = m / (s / np.sqrt(n))
    t = t.where((n >= C.SKILL_MIN_DAYS) & (s > 0))
    return t.rename("skill")


def early_warning(w1, w2, rev1, rev2, cs):
    hits = pd.DataFrame(index=w1.index)
    a = w2.reindex(w1.index)
    hits["size"] = (a.avg_open / w1.avg_open) >= C.WARN_SIZE_GROWTH
    hits["rate"] = (a.fills_per_day / w1.fills_per_day) >= C.WARN_FILL_RATE_GROWTH
    hits["coin"] = cs.reindex(w1.index) >= C.WARN_COIN_SWITCH
    r2, r1 = rev2.revenge_share.reindex(w1.index), rev1.revenge_share.reindex(w1.index).fillna(0)
    hits["revenge"] = (r2 >= C.WARN_REVENGE) & (r2 > r1)
    hits = hits.fillna(False).astype(bool)
    hits["n"] = hits.sum(axis=1)
    hits["flag"] = hits.n >= C.WARN_MIN_HITS
    return hits


def trust_weight(df):
    """df has skill (may be NaN), ohw (bool), lost_charm (bool)."""
    pct = df.skill.rank(pct=True).fillna(0.0)
    w = 0.25 + 0.75 * pct
    w = w.where(~df.lost_charm, 0.25)
    w = w.where(~df.ohw, 0.0)
    return w.round(4)
