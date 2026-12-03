import sys, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd, pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from shl import config as C, demo, halflife, pipeline, rules, stats


@pytest.fixture(scope="module")
def built():
    return pipeline.build(demo.connect())


def grp(cat, prefix):
    return cat[cat.index.str.startswith("0x" + prefix)]


def test_planted_categories_are_recovered(built):
    cat = built["cat"]
    assert grp(cat, "charm").lost_charm.mean() > 0.8
    assert grp(cat, "onehit").ohw.mean() > 0.9
    assert grp(cat, "steady").lost_charm.sum() == 0
    assert grp(cat, "steady").ohw.sum() == 0


def test_one_hit_wonder_gets_zero_weight_and_steady_gets_more(built):
    cat = built["cat"]
    assert (grp(cat, "onehit")[grp(cat, "onehit").ohw].weight == 0).all()
    assert grp(cat, "steady").weight.mean() > grp(cat, "noise").weight.mean()


def test_lock_refuses_data_after_w2():
    df = demo.make_fills()
    late = df.iloc[:2].copy()
    late["timestamp"] = pd.Timestamp(C.W3[0], tz="UTC") + pd.Timedelta(hours=3)
    con = demo.connect(pd.concat([df, late]))
    with pytest.raises(ValueError):
        pipeline.build(con)


def test_one_hit_rule_needs_profit_and_enough_closes():
    w = pd.DataFrame({"net": [5000.0, 100.0], "closes": [30, 30]}, index=["a", "b"])
    orders = pd.DataFrame({"address": ["a"] * 3 + ["b"] * 3, "order_id": range(6), "net": [5100, -50, -50, 60, 30, 10.0]})
    daily = pd.DataFrame({"address": ["a", "a", "b", "b"], "net": [5000.0, 0.0, 60.0, 40.0]})
    r = rules.one_hit_wonder(w, orders, daily)
    assert bool(r.loc["a", "ohw"]) and not bool(r.loc["b", "ohw"])


def test_skill_score_needs_days():
    d = pd.DataFrame({"address": ["a"] * 3 + ["b"] * 6, "net": [1, 2, 3, 1, 2, 3, 1, 2, 4.0]})
    s = rules.skill_score(d)
    assert np.isnan(s["a"]) and s["b"] > 0


def test_half_life_interpolates():
    assert halflife.half_life(np.array([0.4, 0.3, 0.2, 0.1, 0.0]))[0] == pytest.approx(15.0)
    assert halflife.half_life(np.array([0.02, 0.0, 0.0, 0.0, 0.0]))[0] is None
    v, note = halflife.half_life(np.array([0.4, 0.38, 0.36, 0.34, 0.32]))
    assert v is None and "longer" in note


def test_random_flag_band_contains_pool_rate():
    rng = np.random.default_rng(1)
    out = rng.integers(0, 2, 500)
    r = stats.flag_test(out, rng.random(500) < 0.2, n=500)
    assert r["random_band_95"][0] < r["rate_pool"] < r["random_band_95"][1]


def test_auc_perfect_and_chance():
    assert stats.auc([1, 2, 3, 4], [False, False, True, True]) == 1.0
    assert stats.auc([1, 1, 1, 1], [False, False, True, True]) == 0.5
