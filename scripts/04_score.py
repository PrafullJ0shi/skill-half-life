"""Fixed scoring script. Verifies the lock hashes, then reads W3 (from data/daily.parquet) and runs T1-T5."""
import sys, json, hashlib
from pathlib import Path
import duckdb, numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from shl import config as C, stats as S, rules as R

OUT = ROOT / "out"
lock = json.loads((ROOT / "results" / "lock.json").read_text())
for k, h in lock["sha256"].items():
    got = hashlib.sha256((OUT / f"lock_{k}.csv").read_text().encode()).hexdigest()
    assert got == h, f"lock file {k} changed after locking"
print("lock verified", lock["locked_utc"])

cat = pd.read_csv(OUT / "lock_categories.csv", index_col=0)
rk = pd.read_csv(OUT / "lock_ranking.csv", index_col=0)
wn = pd.read_csv(OUT / "lock_warnings.csv", index_col=0)
traits = pd.read_parquet(OUT / "traits.parquet")
pop = cat.index

d = duckdb.connect().execute(f"""select address, "day", pnl-fee as net, closes, fills, open_vol
   from 'data/daily.parquet' where address in (select unnest(?)) """, [list(pop)]).df()
d["day"] = pd.to_datetime(d.day).dt.date
def win(lo, hi):
    x = d[(d.day >= lo) & (d.day <= hi)].groupby("address").agg(net=("net", "sum"), closes=("closes", "sum"), open_vol=("open_vol", "sum"), fills=("fills", "sum"))
    x["edge_bps"] = x.net / x.open_vol.where(x.open_vol > 0) * 1e4
    return x.reindex(pop)
w1, w2, w3 = win(*C.W1), win(*C.W2), win(*C.W3)
active3 = w3.closes.fillna(0) >= C.W3_MIN_CLOSES
res = {"lock": lock, "population": int(len(pop)),
       "active_in_w3": int(active3.sum()), "active_share_w3": float(active3.mean())}

# T1 and T2 -------------------------------------------------------------
skill = rk.skill.reindex(pop)
m = skill.notna() & active3
obs, band, p = S.spearman_shuffle(skill[m], w3.net[m])
res["T1_rank_vs_w3_net"] = {"n": int(m.sum()), "spearman": obs, "null_95": band, "p": p, "outside_band": bool(obs < band[0] or obs > band[1])}
m2 = m & w3.edge_bps.notna()
obs2, band2, p2 = S.spearman_shuffle(skill[m2], w3.edge_bps[m2])
res["T1_rank_vs_w3_edge"] = {"n": int(m2.sum()), "spearman": obs2, "null_95": band2, "p": p2, "outside_band": bool(obs2 < band2[0] or obs2 > band2[1])}
# naive baselines: rank by raw W1+W2 net
raw = (w1.net.fillna(0) + w2.net.fillna(0))
res["T1_naive_rawnet_vs_w3_net"] = {"spearman": S.spearman(raw[m], w3.net[m])}
top = skill.rank(pct=True, ascending=False) <= 0.10
ok = (w3.net > 0).astype(float)
t2 = S.flag_test(ok[active3], top[active3])
t2["median_w3_net_top"] = float(w3.net[active3 & top].median()); t2["median_w3_net_all"] = float(w3.net[active3].median())
t2["active_share_top"] = float(active3[top].mean()); t2["active_share_all"] = float(active3.mean())
res["T2_top_decile"] = t2

# T3 lost charm -----------------------------------------------------------
good = cat.good_w1.astype(bool)
lose3 = (w3.net < 0).astype(float)
pool = good & active3
res["T3_lost_charm"] = S.flag_test(lose3[pool], cat.lost_charm[pool].astype(bool))
res["T3_lost_charm"]["median_w3_net_flagged"] = float(w3.net[pool & cat.lost_charm.astype(bool)].median())
res["T3_lost_charm"]["median_w3_net_not_flagged"] = float(w3.net[pool & ~cat.lost_charm.astype(bool)].median())
res["T3_lost_charm"]["good_w1_active_share_w3_flagged"] = float(active3[good & cat.lost_charm.astype(bool)].mean())
res["T3_lost_charm"]["good_w1_active_share_w3_not_flagged"] = float(active3[good & ~cat.lost_charm.astype(bool)].mean())

# T4 one-hit wonder ---------------------------------------------------------
elig_pool = (w1.closes.fillna(0) + w2.closes.fillna(0) >= C.OHW_MIN_CLOSES) & ((w1.net.fillna(0) + w2.net.fillna(0)) >= C.OHW_MIN_NET)
fail3 = (w3.net <= 0).astype(float)
pool4 = elig_pool & active3
res["T4_one_hit_wonder"] = S.flag_test(fail3[pool4], cat.ohw[pool4].astype(bool))
res["T4_one_hit_wonder"]["median_w3_net_flagged"] = float(w3.net[pool4 & cat.ohw.astype(bool)].median())
res["T4_one_hit_wonder"]["median_w3_net_not_flagged"] = float(w3.net[pool4 & ~cat.ohw.astype(bool)].median())
res["T4_one_hit_wonder"]["active_share_flagged"] = float(active3[elig_pool & cat.ohw.astype(bool)].mean())
res["T4_one_hit_wonder"]["active_share_not_flagged"] = float(active3[elig_pool & ~cat.ohw.astype(bool)].mean())

# T5 early warning -----------------------------------------------------------
pool5 = good & (w2.net >= 0) & active3
res["T5_early_warning"] = S.flag_test(lose3[pool5], wn.flag.reindex(pop)[pool5].astype(bool))
res["T5_early_warning"]["good_w1_w2_not_losing"] = int((good & (w2.net >= 0)).sum())

# Descriptive: full lost-charm census (W1 good, W3 losing) -----------------------
good_idx = good[good].index
w1g, w2g, w3g = w1.loc[good_idx], w2.loc[good_idx], w3.loc[good_idx]
lost, speed = R.lost_charm_full(w1g, w3g, w2g)
act = w3g.closes.fillna(0) >= C.W3_MIN_CLOSES
census = {"good_w1": int(len(good_idx)), "active_in_w3": int(act.sum()), "lost_charm_full": int(lost.sum()),
          "share_of_active": float(lost.sum() / act.sum()),
          "fast_fade_w2_already_negative": int(((speed == "fast") & lost).sum()),
          "slow_fade_w2_not_negative": int(((speed == "slow") & lost).sum()),
          "median_net_w1": float(w1g.net[lost].median()), "median_net_w2": float(w2g.net[lost].median()),
          "median_net_w3": float(w3g.net[lost].median()),
          "median_net_w1_not_lost": float(w1g.net[act & ~lost].median()), "median_net_w3_not_lost": float(w3g.net[act & ~lost].median())}
# give-back of peak cumulative net
dd = d[d.address.isin(good_idx)].sort_values(["address", "day"])
dd["cum"] = dd.groupby("address").net.cumsum()
gb = dd.groupby("address").cum.agg(peak="max", last="last")
gb["giveback"] = (gb.peak - gb["last"]) / gb.peak.where(gb.peak > 0)
census["median_giveback_of_peak_lost"] = float(gb.giveback[gb.index.isin(lost[lost].index)].median())
pk = dd.loc[dd.groupby("address").cum.idxmax()].set_index("address").day
first = pd.Timestamp(C.W1[0]).date()
census["median_peak_day_lost"] = float(pd.Series([(x - first).days + 1 for x in pk[pk.index.isin(lost[lost].index)]]).median())
res["lost_charm_census"] = census

# traits: lost vs not lost among good, W1->W2 changes and AUC for spotting
tr = traits.reindex(good_idx)
tt = pd.DataFrame({
  "size_growth": tr.avg_open_w2 / tr.avg_open_w1, "rate_growth": tr.fills_per_day_w2 / tr.fills_per_day_w1,
  "peak_exposure_growth": tr.peak_exp_w2 / tr.peak_exp_w1, "coin_switch": tr.coin_switch,
  "revenge_w2": tr.revenge_w2, "revenge_change": tr.revenge_w2 - tr.revenge_w1.fillna(0), "warn_hits": wn.n.reindex(good_idx)})
rows = []
for c in tt.columns:
    x = tt[c].replace([np.inf, -np.inf], np.nan)
    mm = act & x.notna()
    rows.append({"trait": c, "n": int(mm.sum()), "median_lost": float(x[mm & lost].median()), "median_not_lost": float(x[mm & ~lost].median()),
                 "auc_for_w3_loss": S.auc(x[mm], lost[mm])})
res["lost_charm_traits"] = rows
# same traits, only wallets not yet losing in W2 (could it be spotted early?)
nl = act & (w2g.net >= 0)
rows2 = []
for c in tt.columns:
    x = tt[c].replace([np.inf, -np.inf], np.nan); mm = nl & x.notna()
    rows2.append({"trait": c, "n": int(mm.sum()), "lost": int(lost[mm].sum()), "auc_for_w3_loss": S.auc(x[mm], lost[mm])})
res["early_spot_traits_w2_not_losing"] = rows2

# One-hit wonder census: top trade share (needs only locked values)
res["ohw_census"] = {"population_eligible": int(cat.shape[0]), "flagged": int(cat.ohw.sum()),
                     "locked_rule_counts": lock["counts"]}
(ROOT / "results" / "scores.json").write_text(json.dumps(res, indent=2, default=float) + "\n")
# scored frame for figures (stays local)
sc = pd.DataFrame({"net_w1": w1.net, "net_w2": w2.net, "net_w3": w3.net, "closes_w3": w3.closes})
sc.to_parquet(OUT / "scored.parquet")
for k in ["T1_rank_vs_w3_net", "T1_rank_vs_w3_edge", "T1_naive_rawnet_vs_w3_net", "T2_top_decile", "T3_lost_charm", "T4_one_hit_wonder", "T5_early_warning"]:
    print(k, json.dumps(res[k], default=float))
print(json.dumps(census, indent=1))
for r in rows + rows2: print(r)
