"""Rank, categorise and hash-lock using ONLY W1 and W2 (data up to 7 Nov). Never reads W3."""
import sys, json, hashlib, datetime as dt
from pathlib import Path
import duckdb, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from shl import config as C, pipeline

OUT = ROOT / "out"; OUT.mkdir(exist_ok=True)
con = duckdb.connect(); con.execute("pragma threads=4; pragma memory_limit='6GB'")
con.execute("create view f as select * from 'data/fills_lock.parquet'")

B = pipeline.build(con)
pop, cat, warn, ohw, good, traits = B['pop'], B['cat'], B['warn'], B['ohw'], B['good'], B['traits']
ranking, mx = B['ranking'], B['last_day']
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
traits.to_parquet(OUT / "traits.parquet")
print(json.dumps(lock, indent=2))
