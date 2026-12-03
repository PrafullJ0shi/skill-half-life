"""Aggregate tables, Herd JSON and chart data. Reads lock files, scores.json and the parquet files."""
import sys, json
from pathlib import Path
import duckdb, numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from shl import config as C, features as F, rules as R

OUT, RES = ROOT / "out", ROOT / "results"
cat = pd.read_csv(OUT / "lock_categories.csv", index_col=0)
sc = pd.read_parquet(OUT / "scored.parquet")
scores = json.loads((RES / "scores.json").read_text())
short = lambda a: f"{a[:6]}..{a[-4:]}"

# --- Herd file (full addresses, stays local) and a short-address public version
validated = bool(scores["T1_rank_vs_w3_net"]["outside_band"] or scores["T2_top_decile"]["outside_band"])
herd = {"source": "skill-half-life", "locked_utc": scores["lock"]["locked_utc"], "validated": validated,
        "validation_note": "weak: T1 rho is tiny, T2 passed once on 10 days; see README. Not a trading rule.",
        "wallets": {a: {"category": r.category, "weight": float(r.weight)} for a, r in cat.iterrows()}}
(OUT / "herd_wallet_weights.json").write_text(json.dumps(herd))
pub = {a_short: v for a, r in cat[cat.category != "unclassified"].iterrows()
       for a_short, v in [(short(a), {"category": r.category, "weight": float(r.weight)})]}
(RES / "herd_weights_short.json").write_text(json.dumps({"validated": validated, "locked_utc": herd["locked_utc"],
    "note": "short addresses only; the full-address file stays on the author's machine", "wallets": pub}, indent=1) + "\n")

# --- public aggregate table by locked category
df = cat.join(sc)
act = df.closes_w3.fillna(0) >= C.W3_MIN_CLOSES
rows = []
for name, m in [("all wallets", df.index == df.index), ("good in W1", df.good_w1), ("lost charm (locked)", df.lost_charm),
                ("good in W1, not lost charm", df.good_w1 & ~df.lost_charm), ("one-hit wonder (locked)", df.ohw),
                ("unclassified", df.category == "unclassified")]:
    x, a = df[m], act[m]
    rows.append({"category": name, "wallets": int(m.sum()), "median_net_w1_usd": x.net_w1.median(), "median_net_w2_usd": x.net_w2.median(),
                 "active_in_w3": float(a.mean()), "median_net_w3_usd_active": x.net_w3[a].median(),
                 "share_w3_net_negative_active": float((x.net_w3[a] < 0).mean()), "mean_weight": x.weight.mean()})
agg = pd.DataFrame(rows)
agg.round(4).to_csv(RES / "aggregate_by_category.csv", index=False)

# --- one-hit wonder anatomy (W1+W2 only), from the lock fills
con = duckdb.connect(); con.execute("pragma threads=4; pragma memory_limit='6GB'")
con.execute("create view f as select * from 'data/fills_lock.parquet'")
ohw_a = cat.index[cat.ohw]
orders = F.closing_orders(con, C.W1[0], C.W2[1]); orders = orders[orders.address.isin(cat.index)]
daily = F.daily_net(con, C.W1[0], C.W2[1]); daily = daily[daily.address.isin(cat.index)]
w12 = F.window_stats(con, C.W1[0], C.W2[1]).reindex(cat.index)
oh = R.one_hit_wonder(w12, orders, daily)
el = oh[oh.eligible]
def share(s): return float((s).median())
anat = {"eligible_wallets": int(len(el)), "flagged": int(el.ohw.sum()),
        "flagged_share_of_eligible": float(el.ohw.mean()),
        "rule_A_best_trade": int(el.ruleA.sum()), "rule_B_best_two": int(el.ruleB.sum()), "rule_C_best_day": int(el.ruleC.sum()),
        "only_A": int((el.ruleA & ~el.ruleB & ~el.ruleC).sum()), "only_C": int((el.ruleC & ~el.ruleA & ~el.ruleB).sum()),
        "median_best_trade_share_of_net_flagged": share(el.best1[el.ohw] / el.net[el.ohw]),
        "median_best_trade_share_of_net_not_flagged": share(el.best1[~el.ohw] / el.net[~el.ohw]),
        "median_best_day_share_of_net_flagged": share(el.bestday[el.ohw] / el.net[el.ohw]),
        "median_best_day_share_of_net_not_flagged": share(el.bestday[~el.ohw] / el.net[~el.ohw]),
        "median_net_flagged_usd": float(el.net[el.ohw].median()), "median_net_not_flagged_usd": float(el.net[~el.ohw].median()),
        "median_net_after_best_trade_flagged_usd": float((el.net - el.best1)[el.ohw].median()),
        "median_net_after_best_trade_not_flagged_usd": float((el.net - el.best1)[~el.ohw].median())}
(RES / "ohw_anatomy.json").write_text(json.dumps(anat, indent=2) + "\n")

# --- examples by short address (largest locked W1+W2 profit among flagged / lost charm)
ex_o = el[el.ohw].sort_values("net", ascending=False).head(6)
ex_l = df[df.lost_charm].sort_values("net_w1", ascending=False).head(6)
lines = ["# Examples (short addresses, public on-chain ids)", "", "Largest locked cases of each category. Amounts in USD after fees, from the public fill files.", "",
         "## One-hit wonders (W1 and W2 together)", "", "| Wallet | Net W1+W2 | Best trade | Best day | Net without best trade | Net W3 |", "|---|---:|---:|---:|---:|---:|"]
for a, r in ex_o.iterrows():
    lines.append(f"| {short(a)} | {r.net:,.0f} | {r.best1:,.0f} | {r.bestday:,.0f} | {r.net - r.best1:,.0f} | {sc.net_w3.get(a, np.nan):,.0f} |")
lines += ["", "## Lost charm (locked)", "", "| Wallet | Net W1 | Net W2 | Net W3 |", "|---|---:|---:|---:|"]
for a, r in ex_l.iterrows():
    lines.append(f"| {short(a)} | {r.net_w1:,.0f} | {r.net_w2:,.0f} | {r.net_w3:,.0f} |")
(RES / "examples.md").write_text("\n".join(lines) + "\n")

# --- chart data: median cumulative net by day, lost charm (full census) vs good and not lost
d = duckdb.connect().execute('select address, "day", pnl-fee as net, closes from \'data/daily.parquet\' where address in (select unnest(?))', [list(cat.index[cat.good_w1])]).df()
d["day"] = pd.to_datetime(d["day"]).dt.date
days = pd.date_range(C.W1[0], C.W3[1]).date
piv = d.pivot_table(index="address", columns="day", values="net", aggfunc="sum").reindex(columns=days).fillna(0).cumsum(axis=1)
lostfull = (sc.closes_w3.fillna(0) >= C.W3_MIN_CLOSES) & (sc.net_w3 < 0) & cat.good_w1
act_g = (sc.closes_w3.fillna(0) >= C.W3_MIN_CLOSES) & cat.good_w1
g_lost, g_keep = piv.loc[piv.index.isin(lostfull[lostfull].index)], piv.loc[piv.index.isin(act_g[act_g & ~lostfull].index)]
chart = {"days": [str(x) for x in days], "lost_n": int(len(g_lost)), "keep_n": int(len(g_keep)),
         "lost_median": g_lost.median().round(1).tolist(), "keep_median": g_keep.median().round(1).tolist(),
         "lost_q25": g_lost.quantile(.25).round(1).tolist(), "lost_q75": g_lost.quantile(.75).round(1).tolist()}
(RES / "chart_fade.json").write_text(json.dumps(chart) + "\n")
print(agg.round(3).to_string()); print(json.dumps(anat, indent=1)); print(open(RES / "examples.md").read())
