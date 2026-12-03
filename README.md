<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/banner-dark.png">
  <img alt="Skill Half-Life: how long a wallet's good record lasts on Hyperliquid, with a hash-locked blind test" src="docs/figures/banner-light.png">
</picture>

[![tests](https://img.shields.io/badge/tests-8%20passing-1B1A18)](tests/test_shl.py)
[![python](https://img.shields.io/badge/python-3.10%2B-1B1A18)](pyproject.toml)
[![licence](https://img.shields.io/badge/licence-MIT-1B1A18)](LICENSE)
[![preregistered](https://img.shields.io/badge/preregistered-yes-A3123A)](PREREGISTRATION.md)
[![claims](https://img.shields.io/badge/profit%20claims-none-A3123A)](#limits)

Skill Half-Life asks how long a Hyperliquid wallet's good record lasts before it fades toward average. It also builds two categories of wallet that [Herd of Top Traders](https://github.com/PrafullJ0shi/herd-of-top-traders) should trust less: **lost charm** (clearly profitable, then net-losing) and **one-hit wonders** (profit that comes from one or two trades or one day). Everything is read-only, uses the public fill files, and places no orders.

This is a personal research project, not a trading rule. The result is a faint signal, and the README says where it is not even that.

## Results in short

Population: 50,171 wallets with at least 20 closing fills over 19 Oct to 7 Nov 2026 and no bot signature. Numbers below come from the runs in `results/`.

| Question | Answer from this data |
| --- | --- |
| How many wallets were good in W1? | 3,146 |
| Lost charm, locked on W1 and W2 | **953** of those 3,146 (30%) |
| Lost charm, full census (good in W1, net-losing in W3) | **1,407** of the 2,083 good wallets still trading in W3 (67.5%) |
| One-hit wonders, locked | **3,009** of 6,408 eligible wallets (47%) |
| Half-life of rank persistence, all wallets | **18 days** on net PnL (16 days on edge); about 0 at 25 days |
| Does early rank predict later PnL? | Barely. Spearman 0.027 on net PnL, -0.001 on edge |
| Do lost-charm flags beat a random flag? | Yes, in the direction that flagged wallets keep losing: 76.8% against a random band of 64.6% to 70.4% |
| Do one-hit-wonder flags predict later failure? | Yes, weakly: 69.0% against a random band of 61.2% to 64.6% |
| Can lost charm be spotted early from behaviour? | No. The preregistered early-warning flag did not beat random (60.2% against a band of 56.8% to 65.4%) |

W3 is 8 to 17 Nov. The test is described in [PREREGISTRATION.md](PREREGISTRATION.md), written before anything was ranked.

## 1. How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/architecture-dark.png">
  <img alt="Seven steps from public fills to a trust weight; the lock sits before the scoring step" src="docs/figures/architecture-light.png">
</picture>

The 30 days of public fills (183 million fills, perp only) are cut into three 10-day windows.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/windows-dark.png">
  <img alt="W1 19 to 28 Oct, W2 29 Oct to 7 Nov, W3 8 to 17 Nov, with the lock between W2 and W3" src="docs/figures/windows-light.png">
</picture>

The lock step sees only W1 and W2. It writes a skill ranking, the category of every wallet and the early-warning flags, hashes each file with SHA-256, and `results/lock.json` plus the code were committed (`1f688b5`, author date 4 Dec 2026, 00:52 IST; the history was rewritten once, before the first push, to drop a 129 MB data file added by mistake, so the committer dates of all commits read 01:05 IST while the author dates keep the real order) before `scripts/04_score.py` ran. The scorer recomputes the hashes first and stops if a file changed.

| File | SHA-256 |
| --- | --- |
| ranking | `6162c4178a5f2f909ed3224da1540aa7882960e258f2abf7389bf0ce821e755f` |
| categories | `bd147ff68a474fdeb7c4176c4ca5073c2c212d90302f755a7843e440f3397100` |
| early-warning flags | `253e3346a31cb41267e5c362d71702f577474475951001fe385a3674eab9af60` |

The locked files hold full wallet addresses, so they stay on the author's machine; the hashes are public. A public file with short addresses is in `results/herd_weights_short.json`.

## 2. Half-life of rank memory

Windows of 5 days; each wallet is ranked on net PnL after fees among wallets with at least 3 closing fills in the window; the curve is the mean Spearman correlation between window i and window i+k. The half-life is where the curve falls to half of its lag-5 value.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/persistence-dark.png">
  <img alt="Rank correlation falls from 0.25 at 5 days to about 0 at 25 days, half-life 18 days" src="docs/figures/persistence-light.png">
</picture>

| Group | Wallets | Rho at 5 days | Half-life on net PnL | Half-life on edge |
| --- | ---: | ---: | --- | --- |
| All | 28,093 | 0.254 | 18.1 days | 16.1 days |
| Herd verified | 113 | 0.236 | 17.9 days | 15.5 days |
| Herd control | 55 | 0.201 | 12.0 days | 13.1 days |
| Small (size tercile) | 9,365 | 0.251 | 15.8 days | 15.3 days |
| Mid | 9,364 | 0.234 | 16.2 days | 16.3 days |
| Large | 9,364 | 0.226 | 17.3 days | 17.0 days |

The Herd groups come from `skill_forward/frozen.json` and only 113 and 55 of their wallets pass the activity screen here, so their intervals are wide (the lag-5 interval for Herd verified is 0.12 to 0.36). The edge column and the size terciles were added after the first scoring and are exploratory (amendment 2). Top-decile persistence (does a top-decile wallet stay above the middle) is in `results/halflife.json`: the excess over the 50th percentile is 4.0 points at 5 days for all wallets, below the 5-point floor, so there is no half-life to report for that group.

## 3. Lost charm

Preregistered rule: at least 20 closing fills, net at least $250 and edge at least 20 bps of opened notional in W1 (3,146 wallets), then net-losing in W2 with at least 10 closing fills (953 wallets, "locked"). The full census asks the same about W3 instead.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/lost-charm-dark.png">
  <img alt="Median cumulative net PnL: wallets that lost charm peak near $1,200 on day 10 and end near minus $2,000; the others end near $3,300" src="docs/figures/lost-charm-light.png">
</picture>

- **How many.** 953 locked, 1,407 in the full census. Of the 1,407, 715 had already turned net-negative in W2 (fast) and 692 only in W3 (slow).
- **How fast.** The median lost-charm wallet peaked on day 13 and lost about $3,058 (median) in W3 alone. It gave back about 2.0 times its peak running profit.
- **Base rate matters.** 72.2% of all active wallets are net-negative in W3. Good-in-W1 wallets are net-negative 67.5% of the time, only a little better. A large part of "lost charm" is the usual state of an after-fees trader.
- **Common traits** (W2 against W1, medians, lost against kept): opened size per fill 1.16 against 1.16; fills per day 1.15 against 1.02; peak position notional 1.14 against 1.05; share of notional in new coins 0.25 against 0.41; revenge share 0 against 0. Leverage is not in the fill files, so peak position notional stands in for it. No trait separates the groups well: the best single AUC for predicting W3 loss is 0.57 (peak exposure growth, wallets not yet losing in W2), the worst 0.41 (coin switch, in the opposite direction). These are exploratory and uncorrected.
- **Could it be spotted early?** The preregistered flag (two or more of: size growth, rate growth, coin switch, revenge) did **not** beat a random flag: 60.2% net-losing against 61.5% unflagged, inside the random band (p = 0.74). From this data, no.

## 4. One-hit wonders

Preregistered rule over W1 and W2: net at least $250 and at least 20 closing fills, and removing the best closing order, the best two closing orders or the best UTC day leaves net at or below zero. A closing order is all closing fills that share an order id (amendment 1).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/one-hit-dark.png">
  <img alt="Flagged wallets have a median net of 1,148 dollars that falls to 35 without the best order; unflagged wallets fall from 1,340 to 850" src="docs/figures/one-hit-light.png">
</picture>

3,009 wallets are flagged out of 6,408 eligible. By rule: best order 1,413, best two orders 2,510, best day 2,237 (these overlap; 497 are caught only by the best-day rule). For the flagged wallets the best order is a median 96% of their net profit, against 31% for the rest.

The rule is broad: nearly half of all eligible winners trip it. It is also not a guarantee of failure, because a wallet can be one big trade and still keep winning: the largest flagged wallet here (0x5f91..65aa, $2.6M over W1 and W2) made another $1.9M in W3. Examples with short addresses are in [results/examples.md](results/examples.md).

## 5. Blind test

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/scorecard-dark.png">
  <img alt="Observed flagged rates against random-flag bands for four tests" src="docs/figures/scorecard-light.png">
</picture>

| Test | Result on W3 | Random band (95%) | Outside band? |
| --- | --- | --- | --- |
| T1 rank vs W3 net PnL | Spearman 0.027 (n = 23,655, p < 0.0001) | -0.013 to 0.013 | yes, tiny |
| T1 rank vs W3 edge | Spearman -0.001 (n = 23,308) | -0.013 to 0.013 | no |
| T2 top skill decile | 42.7% have W3 net above 0, against 26.1% of the rest and 27.8% of all | 26.2% to 29.4% | yes |
| T3 lost charm | 76.8% net-losing in W3 (672 flagged of 2,083), against 63.1% unflagged | 64.6% to 70.4% | yes |
| T4 one-hit wonder | 69.0% at or below zero (1,728 flagged of 4,103), against 58.4% unflagged | 61.2% to 64.6% | yes |
| T5 early warning | 60.2% net-losing (347 flagged of 1,070), against 61.5% unflagged | 56.8% to 65.4% | no |

Read these with care.

- **T1 is nearly nothing.** The skill score (t-statistic of daily net PnL) has a Spearman of 0.027 with later net PnL and nothing with later edge. Ranking by raw W1+W2 net PnL gives 0.195, but that mostly measures account size: big wallets have big PnL in every window.
- **T2 is the strongest result and still small.** Top-decile wallets are more likely to be positive in W3 (43% against 28%), but their median W3 net is still negative (-$24, against -$40 for all active wallets), and they are more likely to still be trading (66% against 52%).
- **T3 and T4 say the flags do not wash out.** Wallets flagged as lost charm or one-hit wonder lose again at a higher rate than random picks from the same pool. T3's flag is selected on a W2 loss, so some of that is simple persistence of losing.
- **T5 fails.** The early-warning idea did not work.
- Five tests were run and no multiple-test correction was applied. T2 to T4 sit well outside their bands, but all come from one 30-day period.
- **Scored wallets only.** 47.6% of the population stopped trading in W3 (fewer than 10 closing fills) and cannot be scored. One-hit wonders are less likely to still be active (57% against 70%), so their failure rate is probably understated.
- **The lock is retrospective.** The W3 fill files already existed. The lock proves the order inside this repo (hashes, then commit, then scoring), not a live forward test. The next step that would count is rerunning the same locked rules on fills that arrive after the lock.

## 6. Output for Herd

`out/herd_wallet_weights.json` (full addresses, local) maps each wallet to a category and a trust weight; `results/herd_weights_short.json` is the public version by short address. Weight 0 for a locked one-hit wonder, 0.25 for locked lost charm, otherwise 0.25 plus 0.75 times the wallet's skill percentile. The file says `"validated": true` because T1 and T2 fall outside their bands, with the note that the signal is weak. Herd is not changed by this repo; whether to use the weights is Herd's call, and I would test them in its forward log first.

Public aggregate table (`results/aggregate_by_category.csv`, medians in USD after fees):

| Category | Wallets | Median W1 | Median W2 | Active in W3 | Median W3 (active) | Net-negative in W3 (active) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| all wallets | 50,171 | -5 | -13 | 52.4% | -40 | 72.2% |
| good in W1 | 3,146 | 1,087 | 1 | 66.2% | -960 | 67.5% |
| lost charm (locked) | 953 | 969 | -2,084 | 70.5% | -1,163 | 76.8% |
| good in W1, not lost charm | 2,193 | 1,161 | 610 | 64.3% | -777 | 63.1% |
| one-hit wonder (locked) | 3,009 | 271 | 805 | 57.4% | -960 | 69.0% |
| unclassified | 44,841 | -8 | -17 | 51.2% | -32 | 72.8% |

## Install and quickstart

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest -q                 # 8 tests
python -m shl demo        # lock step on a small synthetic set with planted wallets
```

The demo uses made-up wallets (steady, lost charm, one-hit, noise) and prints how the real rules sort them. To reproduce the real run you need the public fill files (parquet, one per UTC day, with the columns in `scripts/02_extract.py`):

```bash
python scripts/01_daily.py <fills_dir>      # per wallet per day table
python scripts/02_extract.py                # population fills for W1 and W2 only
python scripts/03_lock.py                   # ranking, categories, hashes, lock.json
git add results/lock.json && git commit     # commit the lock BEFORE the next step
python scripts/04_score.py                  # first code that reads W3
python scripts/05_halflife.py
python scripts/06_outputs.py
python scripts/make_figures.py
```

Runtime on 183 million fills, 4 threads, 15 GB of memory: about 25 s, 20 s, 40 s, 11 s, 18 s and 32 s for the six steps, under three minutes in total.

## Limits

- 30 days, three windows of 10 days. Half-life lags beyond 20 days rest on one or two pairs of windows.
- Fill files carry realised PnL and fees only. Funding payments, account value and leverage are not there, so "edge" is net PnL per opened notional, not return on equity, and "leverage jump" is replaced by peak position notional.
- A wallet is not a person. One person can run several wallets and the bot screen is a rule of thumb (at most 300 fills a day, at most 70% maker fills).
- Wallets that stop trading drop out of every W3 test.
- The early-warning flags in the locked file were produced by a query whose tie order was not fixed; a deterministic re-run flags 468 wallets instead of 471 (35 differ). The locked file was scored as it was. The other two locked files re-compute to the same hashes. See amendment 3.
- This is not advice, not a trading rule and not a claim of edge.

## Files

| Path | What it is |
| --- | --- |
| `PREREGISTRATION.md` | Rules and tests, written first, with dated amendments |
| `DESIGN.md` | The visual rules for this repo |
| `src/shl/` | Rules, features, half-life, statistics, lock pipeline, demo |
| `scripts/` | Numbered pipeline steps, figure and handwriting scripts |
| `results/` | `lock.json`, `scores.json`, `halflife.json`, tables, short-address Herd file |
| `docs/` | Figures (light and dark) and the handwritten notes, written with [Ductus](https://github.com/PrafullJ0shi/ductus) |

MIT licence. Built by Prafull Joshi.
