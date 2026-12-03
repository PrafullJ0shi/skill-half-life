"""Half-life of rank persistence per group. Reads data/daily.parquet only."""
import warnings; warnings.filterwarnings("ignore")
import sys, json
from pathlib import Path
import duckdb, numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from shl import config as C, halflife as H

FROZEN = Path("/workspace/herd-of-top-traders/data/skill_forward/frozen.json")
con = duckdb.connect(); con.execute("pragma threads=4")
first10 = con.execute(f"""select address from 'data/daily.parquet' where "day" between '{C.W1[0]}' and '{C.W1[1]}'
   group by 1 having sum(closes)>={C.HL_MIN_CLOSES_POP} and sum(fills)*1.0/count(*)<={C.POP_MAX_FILLS_PER_DAY}
   and sum(maker_fills)*1.0/sum(fills)<={C.POP_MAX_MAKER}""").df().address
d = con.execute("select address, \"day\", pnl-fee as net, closes, open_vol from 'data/daily.parquet' where address in (select unnest(?))",
                [list(first10)]).df()
wt = H.window_table(d, C.W1[0])
fz = json.loads(FROZEN.read_text())["groups"]
ver, ctl = set(fz["verified"]), set(fz["control"])
ov10 = wt["open_vol"][[0, 1]].sum(axis=1)
groups = {"all": wt["net"].index,
          "herd_verified": wt["net"].index.intersection(list(ver)),
          "herd_control": wt["net"].index.intersection(list(ctl))}
q = ov10.quantile([1 / 3, 2 / 3]).to_numpy()
groups["size_small"] = ov10.index[ov10 <= q[0]]
groups["size_mid"] = ov10.index[(ov10 > q[0]) & (ov10 <= q[1])]
groups["size_large"] = ov10.index[ov10 > q[1]]
edge = wt["net"] / wt["open_vol"].where(wt["open_vol"] > 0) * 1e4
rng = np.random.default_rng(C.SEED)
res = {"hl_population": int(len(first10)), "window_days": C.HL_WINDOW_DAYS, "groups": {}}
rows = []
for name, idx in groups.items():
    net, cl, ed = wt["net"].loc[idx], wt["closes"].loc[idx], edge.loc[idx]
    rho = H.persistence_curve(net, cl); rho_e = H.persistence_curve(ed, cl); ex = H.excess_curve(net, cl)
    hl, note = H.half_life(rho); hle, notee = H.half_life(rho_e); hlx, notex = H.half_life(ex)
    # wallet bootstrap for the lag-1 and lag-5 correlation
    boots = []
    for _ in range(100):
        s = rng.choice(len(idx), len(idx), replace=True)
        n2, c2 = net.iloc[s].reset_index(drop=True), cl.iloc[s].reset_index(drop=True)
        boots.append(H.persistence_curve(n2, c2))
    boots = np.array(boots)
    res["groups"][name] = {"wallets": int(len(idx)),
        "rho_net": rho.round(4).tolist(), "rho_net_lo": np.nanpercentile(boots, 2.5, axis=0).round(4).tolist(),
        "rho_net_hi": np.nanpercentile(boots, 97.5, axis=0).round(4).tolist(),
        "half_life_days_net": hl, "half_life_note_net": note,
        "rho_edge": rho_e.round(4).tolist(), "half_life_days_edge": hle, "half_life_note_edge": notee,
        "top_decile_excess_pct": ex.round(4).tolist(), "half_life_days_top_decile": hlx, "half_life_note_top_decile": notex}
    rows.append({"group": name, "wallets": len(idx), "rho_5d": rho[0], "rho_25d": rho[-1], "half_life_net": hl or note,
                 "rho_edge_5d": rho_e[0], "half_life_edge": hle or notee, "top_decile_excess_5d": ex[0], "half_life_top_decile": hlx or notex})
(ROOT / "results" / "halflife.json").write_text(json.dumps(res, indent=2, default=float) + "\n")
pd.DataFrame(rows).round(4).to_csv(ROOT / "results" / "halflife_groups.csv", index=False)
print(pd.DataFrame(rows).round(3).to_string())
print(json.dumps({k: (v["rho_net"], v["rho_net_lo"], v["rho_net_hi"], v["top_decile_excess_pct"]) for k, v in res["groups"].items()}))
