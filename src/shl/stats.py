import numpy as np
import pandas as pd
from . import config as C


def spearman(a, b):
    ra, rb = pd.Series(a).rank().to_numpy(), pd.Series(b).rank().to_numpy()
    return float(np.corrcoef(ra, rb)[0, 1])


def spearman_shuffle(a, b, n=C.N_SHUFFLES, seed=C.SEED):
    rng = np.random.default_rng(seed)
    ra, rb = pd.Series(a).rank().to_numpy(), pd.Series(b).rank().to_numpy()
    obs = float(np.corrcoef(ra, rb)[0, 1])
    null = np.empty(n)
    for i in range(n):
        null[i] = np.corrcoef(ra, rng.permutation(rb))[0, 1]
    return obs, np.percentile(null, [2.5, 97.5]).tolist(), float((np.abs(null) >= abs(obs)).mean())


def random_flag_band(outcome, k, n=C.N_SHUFFLES, seed=C.SEED):
    """Mean of a 0/1 outcome over k randomly chosen wallets, repeated n times."""
    rng = np.random.default_rng(seed)
    o = np.asarray(outcome, dtype=float)
    draws = np.array([o[rng.choice(len(o), k, replace=False)].mean() for _ in range(n)])
    return np.percentile(draws, [2.5, 97.5]).tolist(), draws


def flag_test(outcome, flag, n=C.N_SHUFFLES, seed=C.SEED):
    """outcome: 0/1 per wallet in the pool, flag: bool. Returns observed rates and the random band."""
    outcome = np.asarray(outcome, dtype=float); flag = np.asarray(flag, dtype=bool)
    k = int(flag.sum())
    res = {"pool": int(len(outcome)), "flagged": k,
           "rate_flagged": float(outcome[flag].mean()) if k else None,
           "rate_not_flagged": float(outcome[~flag].mean()) if (~flag).any() else None,
           "rate_pool": float(outcome.mean())}
    if k >= 5:
        band, draws = random_flag_band(outcome, k, n, seed)
        res["random_band_95"] = band
        res["p_two_sided"] = float(min(1.0, 2 * min((draws >= res["rate_flagged"]).mean(), (draws <= res["rate_flagged"]).mean())))
        res["outside_band"] = bool(res["rate_flagged"] < band[0] or res["rate_flagged"] > band[1])
    return res


def auc(score, positive):
    """Probability that a random positive has a higher score than a random negative."""
    s = pd.Series(score).rank().to_numpy(); y = np.asarray(positive, dtype=bool)
    n1, n0 = y.sum(), (~y).sum()
    if n1 == 0 or n0 == 0:
        return float("nan")
    return float((s[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
