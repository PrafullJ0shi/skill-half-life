"""All figures, light and dark. Reads results/*.json. Run: python scripts/make_figures.py"""
import json
from pathlib import Path
from figlib import *

R = ROOT / "results"
scores = json.loads((R / "scores.json").read_text())
hl = json.loads((R / "halflife.json").read_text())
fade = json.loads((R / "chart_fade.json").read_text())
oh = json.loads((R / "ohw_anatomy.json").read_text())
D = ROOT / "docs" / "figures"; (D / "src").mkdir(parents=True, exist_ok=True)


def T(x, y, s, c, size=12, w=400, anchor="start", fam=None, italic=False):
    st = ' font-style="italic"' if italic else ""
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{fam or SANS}" font-weight="{w}" font-size="{size}" fill="{c}"{st}>{s}</text>'


def L(x1, y1, x2, y2, c, w=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"{d}/>'


def title(c, num, head, cap, W):
    return [T(40, 40, f"Figure {num}", c["accent"], 12, 600), T(40, 72, head, c["ink"], 20, 600, fam=SERIF)]


def caption(c, y, s):
    return T(40, y, s, c["muted"], 12)


# ---- Figure 1: architecture -------------------------------------------------
def fig_arch(mode):
    c = PAL[mode]; W, H = 1200, 300
    nodes = [("Public fills", "30 days, perp only", False), ("Daily table", "wallet x day", False),
             ("Windows", "W1, W2, W3", False), ("Rules", "categories, rank", False),
             ("Lock", "SHA-256, commit", True), ("Score W3", "fixed script", True), ("Outputs", "JSON, tables", False)]
    NW, NH, GAP, X0, Y0 = 128, 80, 36, 40, 120
    out = title(c, 1, "How a wallet gets from raw fills to a trust weight", "", W)
    for i in range(6):
        x1 = X0 + i * (NW + GAP) + NW; y = Y0 + NH // 2
        acc = i == 4
        out.append(L(x1, y, x1 + GAP - 2, y, c["accent"] if acc else c["muted"], 1.5 if acc else 1.25).replace("/>", f' marker-end="url(#arch-{"ac" if acc else "ar"})"/>'))
    for i, (n, sub, f) in enumerate(nodes):
        x = X0 + i * (NW + GAP)
        out.append(f'<rect x="{x}" y="{Y0}" width="{NW}" height="{NH}" rx="6" fill="{c["tint"] if f else c["paper"]}" stroke="{c["accent"] if f else c["ink"]}" stroke-width="{1.5 if f else 1}"/>')
        out.append(T(x + NW // 2, Y0 + 34, n, c["ink"], 16, 600, "middle"))
        out.append(T(x + NW // 2, Y0 + 58, sub, c["muted"], 12, 400, "middle"))
        out.append(T(x, Y0 - 12, str(i + 1), c["accent"] if f else c["muted"], 12, 600))
    out.append(note_img("lock", mode, X0 + 4 * (NW + GAP) - 24, Y0 + NH + 24, 220))
    out.append(caption(c, H - 20, "Steps 1 to 4 read 19 Oct to 7 Nov only. Step 5 writes the hashes. Step 6 is the first code that reads 8 to 17 Nov."))
    return out, W, H


# ---- Figure 2: windows --------------------------------------------------------
def fig_windows(mode):
    c = PAL[mode]; W, H = 1200, 280
    out = title(c, 2, "Three 10-day windows: was good, turned bad, scored", "", W)
    x0, x1, y = 40, 1160, 150
    per = (x1 - x0) / 30
    labels = [("W1  19 to 28 Oct", "was it good?", 0), ("W2  29 Oct to 7 Nov", "did it turn bad? lock input", 10), ("W3  8 to 17 Nov", "scoring only", 20)]
    for n, sub, k in labels:
        xa, xb = x0 + k * per, x0 + (k + 10) * per
        sc = k == 20
        out.append(f'<rect x="{xa + 2}" y="{y - 24}" width="{xb - xa - 4}" height="48" fill="{c["tint"] if sc else "none"}" stroke="{c["accent"] if sc else c["ink"]}" stroke-width="{1.5 if sc else 1}"/>')
        out.append(T((xa + xb) / 2, y - 2, n, c["ink"], 14, 600, "middle"))
        out.append(T((xa + xb) / 2, y + 16, sub, c["muted"], 12, 400, "middle"))
    xl = x0 + 20 * per
    out.append(L(xl, y - 48, xl, y + 48, c["accent"], 1.5))
    out.append(T(xl - 8, y - 56, "lock written here", c["accent"], 12, 600, "end"))
    for k in range(0, 31, 5):
        out.append(L(x0 + k * per, y + 52, x0 + k * per, y + 58, c["muted"]))
        out.append(T(x0 + k * per, y + 74, f"day {k}", c["muted"], 12, 400, "middle"))
    out.append(note_img("lock", mode, xl + 24, y + 86, 230))
    out.append(caption(c, H - 12, "Days are UTC. The fill files for W3 already existed when the lock was written, so this proves order inside the repo, not a live forward test."))
    return out, W, H


# ---- chart helpers --------------------------------------------------------------
def frame(c, x0, y0, x1, y1, ymin, ymax, yticks, fmt, ylabel):
    out = []
    Y = lambda v: y1 - (v - ymin) / (ymax - ymin) * (y1 - y0)
    for t in yticks:
        out.append(L(x0, Y(t), x1, Y(t), c["rule"], 1))
        out.append(T(x0 - 8, Y(t) + 4, fmt(t), c["muted"], 12, 400, "end"))
    out.append(T(x0, y0 - 14, ylabel, c["muted"], 12))
    return out, Y


# ---- Figure 3: persistence curve ----------------------------------------------------
def fig_persist(mode):
    c = PAL[mode]; W, H = 1200, 520
    out = title(c, 3, "Rank persistence between 5-day windows, by lag", "", W)
    x0, x1, y0, y1 = 100, 900, 120, 420
    f, Y = frame(c, x0, y0, x1, y1, -0.1, 0.4, [-0.1, 0, 0.1, 0.2, 0.3, 0.4], lambda v: f"{v:.1f}", "Spearman rank correlation of net PnL")
    out += f
    X = lambda lag: x0 + (lag - 5) / 20 * (x1 - x0 - 60) + 20
    for lag in range(5, 30, 5):
        out.append(T(X(lag), y1 + 22, str(lag), c["muted"], 12, 400, "middle"))
    out.append(T((x0 + x1 - 60) / 2, y1 + 44, "lag in days between the two windows", c["muted"], 12, 400, "middle"))
    g = hl["groups"]; lags = [5, 10, 15, 20, 25]
    # grey groups first
    lab = {"herd_verified": "Herd verified (113)", "herd_control": "Herd control (55)", "size_small": "small", "size_mid": "mid", "size_large": "large"}
    for k in ["size_small", "size_mid", "size_large", "herd_verified", "herd_control"]:
        pts = " ".join(f"{X(l):.1f},{Y(v):.1f}" for l, v in zip(lags, g[k]["rho_net"]))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{c["muted"]}" stroke-width="1" stroke-opacity="{0.9 if "herd" in k else 0.5}"{" stroke-dasharray=\"4 3\"" if "herd" in k else ""}/>')
    ends = {"size_small": -0.012, "size_mid": 0.0, "size_large": 0.0, "herd_verified": 0.0, "herd_control": 0.0}
    a = g["all"]
    up = " ".join(f"{X(l):.1f},{Y(v):.1f}" for l, v in zip(lags, a["rho_net_hi"]))
    dn = " ".join(f"{X(l):.1f},{Y(v):.1f}" for l, v in reversed(list(zip(lags, a["rho_net_lo"]))))
    out.append(f'<polygon points="{up} {dn}" fill="{c["accent"]}" fill-opacity="0.14" stroke="none"/>')
    pts = " ".join(f"{X(l):.1f},{Y(v):.1f}" for l, v in zip(lags, a["rho_net"]))
    out.append(f'<polyline points="{pts}" fill="none" stroke="{c["accent"]}" stroke-width="2.5"/>')
    for l, v in zip(lags, a["rho_net"]):
        out.append(f'<circle cx="{X(l):.1f}" cy="{Y(v):.1f}" r="3.5" fill="{c["accent"]}"/>')
    # half life marker
    h = a["half_life_days_net"]; half = a["rho_net"][0] / 2
    out.append(L(x0, Y(half), X(h), Y(half), c["accent"], 1, "3 3")); out.append(L(X(h), Y(half), X(h), y1, c["accent"], 1, "3 3"))
    out.append(T(X(h) + 8, y1 - 8, f"half-life {h:.0f} days", c["accent"], 12, 600))
    out.append(T(X(25) + 12, Y(a["rho_net"][-1]) - 4, "all wallets (28,093)", c["accent"], 12, 600))
    out.append(T(X(25) + 12, Y(g["herd_verified"]["rho_net"][-1]) - 8, "Herd verified (113)", c["muted"], 12))
    out.append(T(X(25) + 12, Y(g["herd_control"]["rho_net"][-1]) + 4, "Herd control (55)", c["muted"], 12))
    out.append(T(X(25) + 12, Y(-0.075), "size terciles", c["muted"], 12))
    out.append(note_img("half", mode, 520, 150, 330))
    out.append(caption(c, H - 28, "Band: 95% wallet bootstrap for all wallets. Lag 25 uses a single pair of windows, so it is noisy. Herd groups are small; their bootstrap intervals at lag 25 span zero."))
    return out, W, H


# ---- Figure 4: lost charm fade ----------------------------------------------------------
def fig_fade(mode):
    c = PAL[mode]; W, H = 1200, 540
    out = title(c, 4, "Median cumulative net PnL, good-in-W1 wallets, by 30-day outcome", "", W)
    x0, x1, y0, y1 = 100, 960, 120, 440
    vals = fade["lost_median"] + fade["keep_median"] + fade["lost_q25"] + fade["lost_q75"]
    ymin, ymax = -3000, 4000
    f, Y = frame(c, x0, y0, x1, y1, ymin, ymax, [-3000, -2000, -1000, 0, 1000, 2000, 3000, 4000], lambda v: f"{v:,.0f}", "USD after fees, running total from 19 Oct")
    out += f
    X = lambda i: x0 + i / 29 * (x1 - x0)
    Y0_ = Y
    Y = lambda v: Y0_(max(ymin, min(ymax, v)))
    for k, nm in [(0, "W1"), (10, "W2"), (20, "W3")]:
        if k:
            out.append(L(X(k - 0.5), y0, X(k - 0.5), y1, c["rule"], 1, "2 3"))
        out.append(T(X(k + 4.5), y1 + 22, nm, c["muted"], 12, 600, "middle"))
    for d in (0, 9, 19, 29):
        out.append(T(X(d), y1 + 40, f"day {d + 1}", c["muted"], 12, 400, "middle"))
    n = len(fade["lost_median"])
    n = len(fade['lost_median'])
    for key, col, w in [("keep_median", c["ink"], 2), ("lost_median", c["accent"], 2.5)]:
        out.append(f'<polyline points="{" ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(fade[key]))}" fill="none" stroke="{col}" stroke-width="{w}"/>')
    out.append(T(X(29) + 12, Y(fade["lost_median"][-1]) + 4, f"lost charm ({fade['lost_n']:,})", c["accent"], 12, 600))
    out.append(T(X(29) + 12, Y(fade["keep_median"][-1]) + 4, f"kept ({fade['keep_n']:,})", c["ink"], 12, 600))
    out.append(note_img("fade", mode, 150, 340, 310))
    out.append(caption(c, H - 28, "Lost charm here is the full census: good in W1, net-losing in W3. Both groups were chosen with W3 known, so this describes the fade and does not predict it."))
    return out, W, H


# ---- Figure 5: one-hit wonder anatomy -------------------------------------------------------
def fig_ohw(mode):
    c = PAL[mode]; W, H = 1200, 440
    out = title(c, 5, "Median net PnL, 19 Oct to 7 Nov, with and without the best single closing order", "", W)
    x0, y1, maxw = 300, 360, 560
    rows = [("flagged one-hit wonders", oh["median_net_flagged_usd"], oh["median_net_after_best_trade_flagged_usd"], f"{oh['flagged']:,} wallets", True),
            ("same profit band, not flagged", oh["median_net_not_flagged_usd"], oh["median_net_after_best_trade_not_flagged_usd"], f"{oh['eligible_wallets'] - oh['flagged']:,} wallets", False)]
    sc = maxw / 1500
    for i, (nm, tot, wo, n, f) in enumerate(rows):
        y = 130 + i * 130
        out.append(T(40, y + 24, nm, c["ink"], 14, 600)); out.append(T(40, y + 44, n, c["muted"], 12))
        out.append(f'<rect x="{x0}" y="{y}" width="{tot * sc:.1f}" height="26" fill="{c["muted"]}" fill-opacity="0.45"/>')
        out.append(T(x0 + tot * sc + 8, y + 18, f"{tot:,.0f} total", c["ink"], 12))
        out.append(f'<rect x="{x0}" y="{y + 34}" width="{max(wo, 0) * sc:.1f}" height="26" fill="{c["accent"] if f else c["ink"]}"/>')
        out.append(T(x0 + max(wo, 0) * sc + 8, y + 52, f"{wo:,.0f} without the best order", c["accent"] if f else c["ink"], 12, 600))
    out.append(L(x0, 110, x0, y1 - 20, c["ink"], 1))
    out.append(T(x0, 100, "USD after fees", c["muted"], 12))
    out.append(note_img("ohw", mode, 640, 205, 330))
    out.append(caption(c, H - 20, "Eligible: net at least $250 and 20 closing fills over W1 and W2. 47% of eligible wallets are flagged, which makes the rule broad; the best-day rule alone adds 497."))
    return out, W, H


# ---- Figure 6: scorecard --------------------------------------------------------------------------
def fig_score(mode):
    c = PAL[mode]; W, H = 1200, 520
    out = title(c, 6, "Blind test on 8 to 17 Nov: observed rate against 10,000 random flags of the same size", "", W)
    x0, x1 = 360, 1000
    tests = [("T2  top skill decile: net above 0", scores["T2_top_decile"], False),
             ("T3  lost charm: net below 0 again", scores["T3_lost_charm"], True),
             ("T4  one-hit wonder: net at or below 0", scores["T4_one_hit_wonder"], True),
             ("T5  early warning: net below 0", scores["T5_early_warning"], True)]
    lo, hi = 0.2, 0.8
    X = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    for t in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
        out.append(L(X(t), 110, X(t), 400, c["rule"], 1)); out.append(T(X(t), 420, f"{t * 100:.0f}%", c["muted"], 12, 400, "middle"))
    for i, (nm, r, _) in enumerate(tests):
        y = 150 + i * 70
        out.append(T(40, y + 4, nm, c["ink"], 14, 600))
        out.append(T(40, y + 24, f"{r['flagged']:,} flagged of {r['pool']:,}", c["muted"], 12))
        b = r["random_band_95"]
        out.append(f'<rect x="{X(b[0]):.1f}" y="{y - 8}" width="{X(b[1]) - X(b[0]):.1f}" height="16" fill="{c["muted"]}" fill-opacity="0.35"/>')
        out.append(L(X(r["rate_pool"]), y - 12, X(r["rate_pool"]), y + 12, c["ink"], 1.5))
        col = c["accent"] if r["outside_band"] else c["ink"]
        out.append(f'<circle cx="{X(r["rate_flagged"]):.1f}" cy="{y}" r="6" fill="{col}"/>')
        out.append(T(X(r["rate_flagged"]) + (12 if r["rate_flagged"] < 0.6 else -12), y - 12, f"{r['rate_flagged'] * 100:.1f}%", col, 12, 600, "start" if r["rate_flagged"] < 0.6 else "end"))
    out.append(T(x0, 106, "grey bar: random 95% band. Black tick: whole pool. Dot: flagged, accent when outside the band.", c["muted"], 12))
    out.append(note_img("score", mode, 40, 440, 300))
    out.append(caption(c, H - 12, f"Rank test T1: Spearman {scores['T1_rank_vs_w3_net']['spearman']:.3f} with W3 net PnL, {scores['T1_rank_vs_w3_edge']['spearman']:.3f} with W3 edge. Five tests, no multiple-test correction."))
    return out, W, H


FIGS = {"architecture": ("arch", fig_arch, "How Skill Half-Life works", "Seven steps from public fills to a trust weight, with the lock before scoring."),
        "windows": ("win", fig_windows, "Blind-test windows", "W1, W2 and W3 with the lock between W2 and W3."),
        "persistence": ("per", fig_persist, "Rank persistence by lag", "Spearman rank correlation of 5-day net PnL against lag, all wallets and groups."),
        "lost-charm": ("fad", fig_fade, "Lost charm fade", "Median cumulative net PnL of wallets good in W1, split by whether they lost in W3."),
        "one-hit": ("ohw", fig_ohw, "One-hit wonder anatomy", "Median net PnL with and without the best single closing order."),
        "scorecard": ("sco", fig_score, "Blind-test scorecard", "Observed flagged rates against random-flag bands for four tests.")}
if __name__ == "__main__":
    import sys
    only = [a for a in sys.argv[1:] if a != "banner"] or ([] if "banner" in sys.argv else list(FIGS))
    for name in only:
        slug, fn, ttl, desc = FIGS[name]
        for mode in ("light", "dark"):
            body, W, H = fn(mode)
            html = wrap(slug, ttl, desc, W, H, "\n".join(body), mode)
            p = D / "src" / f"{name}-{mode}.html"; p.write_text(html)
            export(p, D / f"{name}-{mode}.png", check=(mode == "light"))


def banner():
    for mode in ("light", "dark"):
        c = PAL[mode]; W, H = 1200, 300
        a = hl["groups"]["all"]["rho_net"]
        out = [T(60, 110, "Skill Half-Life", c["ink"], 44, 600, fam=SERIF),
               T(60, 156, "How long a wallet's good record lasts on Hyperliquid, with a hash-locked blind test.", c["muted"], 16),
               T(60, 196, "Lost charm. One-hit wonders. Rank memory by lag.", c["ink"], 16, 500)]
        x0, y0, x1, y1 = 760, 70, 1140, 230
        out.append(L(x0, y1, x1, y1, c["rule"], 1)); out.append(L(x0, y0 + (y1 - y0) * 0.5, x1, y0 + (y1 - y0) * 0.5, c["rule"], 1))
        pts = [(x0 + i * (x1 - x0 - 20) / 4 + 10, y1 - max(v, -0.02) / 0.3 * (y1 - y0) * 0.9 - 20) for i, v in enumerate(a)]
        out.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{c["accent"]}" stroke-width="2.5"/>')
        for x, y in pts:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{c["accent"]}"/>')
        out.append(T(x0, y0 - 10, "rank correlation at lag 5, 10, 15, 20, 25 days", c["muted"], 12))
        out.append(note_img("half", mode, 760, 246, 260))
        html = wrap("ban", "Skill Half-Life", "Banner with the rank persistence curve.", W, H, "\n".join(out), mode)
        p = D / "src" / f"banner-{mode}.html"; p.write_text(html); export(p, D / f"banner-{mode}.png", check=False)


if __name__ == "__main__" and "banner" in __import__("sys").argv[1:]:
    banner()
