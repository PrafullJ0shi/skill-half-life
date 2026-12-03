"""Rank, categorise and hash-lock using ONLY W1 and W2 (data up to 7 Nov). Never reads W3."""
import sys, json, hashlib, datetime as dt
from pathlib import Path
import duckdb, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from shl import config as C, features as F, rules as R

OUT = ROOT / "out"; OUT.mkdir(exist_ok=True)
con = duckdb.connect(); con.execute("pragma threads=4; pragma memory_limit='6GB'")
con.execute("create view f as select * from 'data/fills_lock.parquet'")
mx = con.execute("select max(cast(timestamp at time zone 'UTC' as date)) from f").fetchone()[0]
assert mx <= C.LOCK_END, f"lock input reaches {mx}, later than {C.LOCK_END}"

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
warn["flag"] &= good & ~lc          # only wallets GOOD in W1 and not yet net-losing in W2
cat = pd.DataFrame({"skill": skill, "good_w1": good, "lost_charm": lc, "ohw": ohw.ohw,
                    "warn": warn.flag}, index=pop.index)
cat["category"] = "unclassified"
cat.loc[cat.good_w1, "category"] = "good_w1"
cat.loc[cat.lost_charm, "category"] = "lost_charm"
cat.loc[cat.ohw, "category"] = "one_hit_wonder"          # ohw wins ties with lost_charm: one trade explains it
cat["lost_charm"] = cat.lost_charm & ~cat.ohw
cat["weight"] = R.trust_weight(cat)
cat = cat.sort_index()

rank = cat.skill.rank(ascending=False, method="first").rename("rank")
ranking = pd.concat([cat.skill, rank], axis=1).sort_values("rank")
files = {
 "ranking": ranking.round(6).to_csv(),
 "categories": cat[["category", "good_w1", "lost_charm", "ohw", "weight"]].to_csv(),
 "warnings": warn[["n", "flag"]].sort_index().to_csv(),
}
hashes = {}
for k, v in files.items():
    (OUT / f"lock_{k}.csv").write_text(v)
    hashes[k] = hashlib.sha256(v.encode()).hexdigest()
lock = {"locked_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "input_last_day": str(mx), "population": int(len(pop)), "sha256": hashes,
        "counts": {"good_w1": int(good.sum()), "lost_charm_locked": int(cat.lost_charm.sum()),
                   "one_hit_wonder": int(cat.ohw.sum()), "early_warning": int(warn.flag.sum()),
                   "ohw_rule_A": int(ohw.ruleA.sum()), "ohw_rule_B": int(ohw.ruleB.sum()),
                   "ohw_rule_C": int(ohw.ruleC.sum())}}
(ROOT / "results").mkdir(exist_ok=True)
(ROOT / "results" / "lock.json").write_text(json.dumps(lock, indent=2) + "\n")
# traits table for the descriptive part (still W1 and W2 only)
traits = pd.concat([w1p[["avg_open", "fills_per_day", "peak_exp"]].add_suffix("_w1"),
                    w2p[["avg_open", "fills_per_day", "peak_exp"]].add_suffix("_w2"),
                    rev1.revenge_share.rename("revenge_w1"), rev2.revenge_share.rename("revenge_w2"),
                    cs, warn.drop(columns=["flag"]).add_prefix("warn_")], axis=1).reindex(pop.index)
traits.to_parquet(OUT / "traits.parquet")
print(json.dumps(lock, indent=2))
