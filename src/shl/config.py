"""Every threshold and window in one place. These are the values in PREREGISTRATION.md."""
from datetime import date

W1 = (date(2026, 10, 19), date(2026, 10, 28))
W2 = (date(2026, 10, 29), date(2026, 11, 7))
W3 = (date(2026, 11, 8), date(2026, 11, 17))
LOCK_END = W2[1]

POP_MIN_CLOSES = 20          # over W1+W2
POP_MAX_FILLS_PER_DAY = 300
POP_MAX_MAKER = 0.70

GOOD_MIN_CLOSES = 20
GOOD_MIN_NET = 250.0
GOOD_MIN_EDGE_BPS = 20.0
W2_MIN_CLOSES = 10           # to call W2 / W3 net a verdict
W3_MIN_CLOSES = 10

OHW_MIN_NET = 250.0
OHW_MIN_CLOSES = 20

WARN_SIZE_GROWTH = 1.5
WARN_FILL_RATE_GROWTH = 1.5
WARN_COIN_SWITCH = 0.5
WARN_REVENGE = 0.30
WARN_MIN_HITS = 2
REVENGE_MINUTES = 10

SKILL_MIN_DAYS = 5
N_SHUFFLES = 10000
SEED = 20261204

HL_WINDOW_DAYS = 5
HL_MIN_CLOSES_POP = 20       # in days 1..10
HL_MIN_CLOSES_WIN = 3
