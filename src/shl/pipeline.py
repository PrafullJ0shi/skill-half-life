"""The lock step as a function. Input: a duckdb connection with a view `f` of fills for W1 and W2 only."""
import pandas as pd
from . import config as C, features as F, rules as R


def build(con):
    mx = con.execute("select max(cast(timestamp at time zone 'UTC' as date)) from f").fetchone()[0]
    if mx > C.LOCK_END:
        raise ValueError(f"lock input reaches {mx}, later than {C.LOCK_END}")
    w1 = F.window_stats(con, *C.W1); w2 = F.window_stats(con, *C.W2); w12 = F.window_stats(con, C.W1[0], C.W2[1])
    pop = w12[(w12.closes >= C.POP_MIN_CLOSES) & (w12.fills_per_day <= C.POP_MAX_FILLS_PER_DAY) & (w12.maker_share <= C.POP_MAX_MAKER)]
    w1p, w2p = w1.reindex(pop.index), w2.reindex(pop.index)
    daily = F.daily_net(con, C.W1[0], C.W2[1]); daily = daily[daily.address.isin(pop.index)]
    orders = F.closing_orders(con, C.W1[0], C.W2[1]); orders = orders[orders.address.isin(pop.index)]
    rev1 = F.revenge_share(con, *C.W1); rev2 = F.revenge_share(con, *C.W2)
    cs = F.coin_switch(F.coin_volumes(con, *C.W1), F.coin_volumes(con, *C.W2))
    skill = R.skill_score(daily).reindex(pop.index)
    good = R.good_in_w1(w1p)
    lc = R.lost_charm_locked(w1p, w2p)
    ohw = R.one_hit_wonder(w12.reindex(pop.index), orders, daily)
    warn = R.early_warning(w1p, w2p, rev1, rev2, cs)
    warn["flag"] &= good & ~lc
    cat = pd.DataFrame({"skill": skill, "good_w1": good, "lost_charm": lc, "ohw": ohw.ohw, "warn": warn.flag}, index=pop.index)
    cat["category"] = "unclassified"
    cat.loc[cat.good_w1, "category"] = "good_w1"
    cat.loc[cat.lost_charm, "category"] = "lost_charm"
    cat.loc[cat.ohw, "category"] = "one_hit_wonder"
    cat["lost_charm"] = cat.lost_charm & ~cat.ohw
    cat["weight"] = R.trust_weight(cat)
    cat = cat.sort_index()
    rank = cat.skill.rank(ascending=False, method="first").rename("rank")
    ranking = pd.concat([cat.skill, rank], axis=1).sort_values("rank")
    traits = pd.concat([w1p[["avg_open", "fills_per_day", "peak_exp"]].add_suffix("_w1"),
                        w2p[["avg_open", "fills_per_day", "peak_exp"]].add_suffix("_w2"),
                        rev1.revenge_share.rename("revenge_w1"), rev2.revenge_share.rename("revenge_w2"),
                        cs, warn.drop(columns=["flag"]).add_prefix("warn_")], axis=1).reindex(pop.index)
    return {"pop": pop, "cat": cat, "ranking": ranking, "warn": warn, "traits": traits, "ohw": ohw, "good": good, "last_day": mx}
