"""A tiny synthetic data set with planted wallets, used by the quickstart and the tests.
Nothing here is real trading data."""
import datetime as dt
import duckdb, numpy as np, pandas as pd
from . import config as C


def make_fills(seed=7):
    rng = np.random.default_rng(seed)
    rows = []
    oid = [1]

    def trade(addr, day, pnl, notional=10_000.0, hour=None):
        ts = pd.Timestamp(day) + pd.Timedelta(hours=int(rng.integers(0, 23)) if hour is None else hour, minutes=int(rng.integers(0, 59)))
        px = 100.0
        for direction, p in (("Open Long", 0.0), ("Close Long", pnl)):
            rows.append(dict(address=addr, timestamp=ts.tz_localize("UTC") + pd.Timedelta(minutes=0 if p == 0 else 30), coin="SOL",
                             price=px, size=notional / px, direction=direction, pnl=p, fee=0.1, start_pos=0.0, liq=False,
                             crossed=True, order_id=oid[0]))
            oid[0] += 1

    days = list(pd.date_range(C.W1[0], C.W2[1]).date)
    w1 = [d for d in days if d <= C.W1[1]]; w2 = [d for d in days if d > C.W1[1]]
    for i in range(20):                       # steady winners
        a = f"0xsteady{i:02d}"
        for d in days:
            for _ in range(3):
                trade(a, d, float(rng.normal(25, 15)))
    for i in range(20):                       # lost charm: good in W1, bad in W2
        a = f"0xcharm{i:02d}"
        for d in w1:
            for _ in range(3):
                trade(a, d, float(rng.normal(35, 15)))
        for d in w2:
            for _ in range(3):
                trade(a, d, float(rng.normal(-60, 25)))
    for i in range(20):                       # one-hit wonders: flat, one big win
        a = f"0xonehit{i:02d}"
        for d in days:
            for _ in range(2):
                trade(a, d, float(rng.normal(-1, 2)))
        trade(a, days[3], 6000.0)
    for i in range(60):                       # noise
        a = f"0xnoise{i:02d}"
        for d in days:
            for _ in range(2):
                trade(a, d, float(rng.normal(0, 40)))
    return pd.DataFrame(rows)


def connect(df=None):
    con = duckdb.connect()
    df = make_fills() if df is None else df
    con.register("raw", df)
    con.execute("create view f as select * from raw")
    return con
