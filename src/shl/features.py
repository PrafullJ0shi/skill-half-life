"""Per-wallet window features from a fills table (duckdb view named `f`).

Columns of `f`: address, timestamp, coin, price, size, direction, pnl, fee, start_pos, liq, crossed, order_id.
"""
import pandas as pd
from . import config as C

DAY = "cast(timestamp at time zone 'UTC' as date)"


def _between(lo, hi):
    return f"{DAY} between date '{lo}' and date '{hi}'"


def window_stats(con, lo, hi):
    """One row per wallet for the days lo..hi inclusive."""
    q = f"""
    with x as (select *, {DAY} d,
        (pnl<>0 or direction like 'Close%' or liq) is_close,
        (direction like 'Open%') is_open
      from f where {_between(lo, hi)})
    select address,
      sum(is_close::int) closes, count(*) fills, count(distinct d) nd,
      sum(pnl)-sum(fee) net,
      sum(case when is_open then price*size else 0 end) open_vol,
      sum(is_open::int) n_open,
      max(abs(start_pos)*price) peak_exp,
      avg((not crossed)::int) maker_share
    from x group by 1"""
    df = con.execute(q).df()
    df["avg_open"] = df.open_vol / df.n_open.where(df.n_open > 0)
    df["edge_bps"] = df.net / df.open_vol.where(df.open_vol > 0) * 1e4
    df["fills_per_day"] = df.fills / df.nd
    return df.set_index("address")


def daily_net(con, lo, hi):
    q = f"""select address, {DAY} d, sum(pnl)-sum(fee) net, sum((pnl<>0 or direction like 'Close%' or liq)::int) closes
            from f where {_between(lo, hi)} group by 1,2"""
    return con.execute(q).df()


def closing_orders(con, lo, hi):
    """Net realised PnL per closing order (fees of those fills included)."""
    q = f"""select address, order_id, sum(pnl)-sum(fee) net from f
            where {_between(lo, hi)} and (pnl<>0 or direction like 'Close%' or liq)
            group by 1,2"""
    return con.execute(q).df()


def revenge_share(con, lo, hi):
    """Share of losing closing fills followed within REVENGE_MINUTES by an open that is bigger
    than the last open before the loss."""
    q = f"""
    with x as (select address, timestamp, order_id, price, size, direction, pnl,
        case when direction like 'Open%' then price*size end open_n
      from f where {_between(lo, hi)}),
    y as (select address, timestamp, pnl,
        last_value(open_n ignore nulls) over w_prev prev_open,
        first_value(open_n ignore nulls) over w_next next_open,
        first_value(case when open_n is not null then timestamp end ignore nulls) over w_next next_ts
      from x
      window w_prev as (partition by address order by timestamp, order_id, price, size, direction, pnl rows between unbounded preceding and 1 preceding),
             w_next as (partition by address order by timestamp, order_id, price, size, direction, pnl rows between 1 following and unbounded following))
    select address, count(*) filter (where pnl<0) losses,
      count(*) filter (where pnl<0 and next_ts is not null and prev_open is not null
        and epoch(next_ts)-epoch(timestamp) <= {C.REVENGE_MINUTES*60} and next_open > prev_open) revenge
    from y group by 1"""
    df = con.execute(q).df().set_index("address")
    df["revenge_share"] = df.revenge / df.losses.where(df.losses > 0)
    return df[["losses", "revenge", "revenge_share"]]


def coin_volumes(con, lo, hi):
    q = f"""select address, coin, sum(price*size) vol from f where {_between(lo, hi)} group by 1,2"""
    return con.execute(q).df()


def coin_switch(cv_early, cv_late):
    """Share of late notional in coins outside the early top three."""
    top3 = (cv_early.sort_values("vol", ascending=False).groupby("address").head(3)[["address", "coin"]])
    top3["in_top"] = True
    m = cv_late.merge(top3, on=["address", "coin"], how="left")
    m["in_top"] = m.in_top.fillna(False).astype(bool)
    m["out_vol"] = m.vol.where(~m.in_top, 0.0)
    t = m.groupby("address")[["out_vol", "vol"]].sum()
    g = t.out_vol / t.vol
    return g.rename("coin_switch")
