# Preregistration

Written before any wallet was ranked, flagged or scored. Edited only by appending a dated "Amendments" entry at the end.

## Question

1. How long does a wallet's good record last before its rank falls back toward the middle?
2. Can wallets that were clearly profitable and then turned net-losing ("lost charm") be told apart, and could they be spotted early?
3. Can wallets whose profit came from one or two trades or one day ("one-hit wonders") be found in advance, and do they fail later?

## Data

Public Hyperliquid fill files, perp fills only, 19 Oct 2026 to 17 Nov 2026 (UTC days), about 183 million fills, from the collector in Herd of Top Traders. Net PnL of a wallet in a window is the sum of `realized_pnl` minus the sum of `fee`. Funding payments are not in the files and are not counted. Leverage and account value are not in the files either.

Hyperliquid files carry no flag for who is a person. Bots are screened with the rules below, nothing else.

## Windows

| Name | UTC days | Used for |
| --- | --- | --- |
| W1 | 19 to 28 Oct (10 days) | "was good" test |
| W2 | 29 Oct to 7 Nov (10 days) | "turned bad" test, lock input |
| W3 | 8 to 17 Nov (10 days) | scoring only, never read before the lock |

## Population (decided from W1 and W2 only)

A wallet is in the population when, over W1 and W2 together, it has at least 20 closing fills, at most 300 fills per active day on average, and at most 70% maker fills.

## Definitions (fixed now)

- **Closing fill**: a fill with non-zero realized PnL, a direction starting with "Close", or a liquidation.
- **Edge (bps)**: net PnL divided by notional opened in the same window, times 10,000.
- **GOOD in W1**: at least 20 closing fills in W1, net PnL at least $250 after fees, edge at least 20 bps. (Chosen after looking at the W1 distribution of winners only: median winner net about $99, 90th percentile about $2,700.)
- **LOST CHARM, locked**: GOOD in W1, at least 10 closing fills in W2, net PnL in W2 below zero.
- **LOST CHARM, full census** (descriptive only): GOOD in W1, at least 10 closing fills in W3, net PnL in W3 below zero. Fade speed is "fast" if W2 was already net negative, "slow" if W2 was not.
- **ONE-HIT WONDER, locked**: over W1 and W2, net PnL at least $250 and at least 20 closing fills, and removing the best single closing fill leaves net PnL at or below zero (rule A), or removing the best two closing fills does (rule B), or removing the best UTC day does (rule C). Any one rule flags.
- **Skill score** for ranking: t-statistic of daily net PnL over W1 and W2 (mean over standard error), for wallets with at least 5 active days. Higher is better. Rank is by skill score.
- **Early-warning flag** (for wallets GOOD in W1 and not yet net-losing in W2): at least two of: average opened notional per fill in W2 at least 1.5 times W1; fills per day in W2 at least 1.5 times W1; at least 50% of W2 notional in coins outside W1's top three by notional; revenge share in W2 at least 0.30 and above W1 (revenge share = share of losing closes followed within 10 minutes by an open in the same wallet with larger notional than the open before the loss).
- **Peak exposure growth** (reported next to leverage, because leverage itself is not observable): peak absolute position notional in W2 divided by the same in W1, from `start_position` times price.

## Lock

After W1 and W2 are processed, three artefacts are written: the full ranking, the category assignments, and the early-warning flags. Each is hashed with SHA-256. The hashes and the UTC time go into `results/lock.json` and are committed to git. The scoring script reads W3 only after it has re-computed those hashes and they match.

The lock proves the order of events inside this repo. It does not make the test forward-looking in real time, because the W3 fills already existed on disk. Nothing in the lock step reads W3 (a test checks that the lock code is given only data up to 7 Nov).

## Scoring (W3, fixed script `scripts/04_score.py`)

Only wallets with at least 10 closing fills in W3 can be scored on W3 PnL. The share of the population that is active in W3 is reported too.

| Test | Statistic | Baseline |
| --- | --- | --- |
| T1 rank | Spearman of skill score against W3 net PnL, and against W3 edge | 0, tested with 10,000 shuffles |
| T2 top decile | share of top-decile wallets with W3 net above zero, and their median W3 net | base rate of the whole population |
| T3 lost charm | among GOOD-in-W1 wallets active in W3, share net-losing in W3 for flagged against not flagged | 10,000 random flags of the same size |
| T4 one-hit wonder | share of flagged with W3 net at or below zero, against not flagged with the same locked net PnL band | 10,000 random flags of the same size |
| T5 early warning | among GOOD-in-W1 wallets with W2 net at or above zero and active in W3, share net-losing in W3, flagged against not flagged | 10,000 random flags of the same size |

A result counts as "predictive" only if the observed value lies outside the 2.5th to 97.5th percentile of the random-flag band. Five tests are run and none is corrected for multiple tests, so a single pass at this level is weak evidence. Whatever the outcome, every test is printed.

## Half-life

Population: wallets with at least 20 closing fills in days 1 to 10. Six non-overlapping 5-day windows cover the 30 days. In each window a wallet is ranked by net PnL among wallets with at least 3 closing fills in it. For lag k = 1..5 windows, rho(k) is the mean Spearman correlation between window i and window i+k over all i. The half-life of a group is the first lag at which rho(k) falls to half of rho(1), found by linear interpolation and given in days (5 days per window). If rho(1) is below 0.05, the group has no persistence to halve and is reported as such. If the curve never halves in 25 days, it is reported as "longer than 25 days". Groups: all, Herd verified, Herd control (from `skill_forward/frozen.json`), and the top decile of window 1 (measured as the mean excess of percentile rank over 50, which halves instead).

## Trust weight for Herd

Weight 0 for a locked one-hit wonder, 0.25 for locked lost charm, otherwise 0.25 plus 0.75 times the wallet's percentile of skill score. The output carries `"validated": false` unless T1 or T2 passes its band. Herd is not changed by this repo.

## Not claimed

No profit claim, no trading rule, no claim that a wallet is a person. 30 days is short. Any positive result here is a hypothesis for the next window.

## Amendments

1. 4 Dec 2026, before any ranking or lock: the one-hit wonder rules A and B count a **closing order** (all closing fills of one wallet that share an order id) as one trade, not a single fill. One order often fills in many slices, and counting slices would hide a one-trade profit. Activity thresholds ("at least 20 closing fills") still count fills. Nothing else changes.
2. 4 Dec 2026, after the lock and after T1 to T5 had been scored, before any half-life was computed: the half-life population also uses the bot screen (at most 300 fills per active day and at most 70% maker fills, both measured over days 1 to 10), because without it market makers dominate rank correlations. This was left out of the text above by mistake. The half-life step is run once with this rule. Two additions that were not in the original text and are labelled exploratory in the README: a second half-life on edge (basis points) instead of net PnL, and groups by size tercile (opened notional in days 1 to 10). Each is reported next to the preregistered curve, never instead of it.
3. 4 Dec 2026, after scoring: the revenge-share query ordered fills only by timestamp, so fills with the same timestamp were read in an unspecified order and the early-warning flags were not reproducible bit for bit (471 flagged in the locked file; a deterministic re-run, ordered by timestamp, order id, price, size, direction and PnL, flags 468 and differs on 35 wallets). The locked file and the T5 result are kept exactly as they were scored; the code now uses the deterministic order. Lost charm, one-hit wonder and rank files were checked and re-compute to the same SHA-256.

