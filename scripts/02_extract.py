"""Copy the fills of the population (W1 and W2 days only) into data/fills_lock.parquet.
W3 is never extracted: scoring reads W3 totals from data/daily.parquet."""
import sys, duckdb
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from shl import config as C
SRC = "/workspace/herd-of-top-traders/data/hf"
part = "lock"
c = duckdb.connect(); c.execute("pragma threads=4; pragma memory_limit='6GB'")
if part == "lock":
    lo, hi = C.W1[0], C.LOCK_END
else:
    lo, hi = C.W3
c.execute(f"""create table pop as select address from 'data/daily.parquet'
  where day between '{C.W1[0]}' and '{C.LOCK_END}' group by 1
  having sum(closes)>={C.POP_MIN_CLOSES} and sum(fills)*1.0/count(*)<={C.POP_MAX_FILLS_PER_DAY}
  and sum(maker_fills)*1.0/sum(fills)<={C.POP_MAX_MAKER}""")
print("population", c.execute("select count(*) from pop").fetchone())
files = [f"{SRC}/fills_{d}.parquet" for d in
         [str(x.date()) for x in __import__("pandas").date_range(lo, hi)]]
c.execute(f"""copy (select f.address, f.timestamp, f.coin, f.price::double price, f.size::double size,
   f.direction, f.realized_pnl::double pnl, f.fee::double fee, f.start_position::double start_pos,
   f.is_liquidation liq, f.crossed, f.order_id
   from read_parquet({files}) f semi join pop using(address) where f.asset_class='perp'
   order by f.address, f.timestamp) to 'data/fills_{part}.parquet' (format parquet)""")
print(c.execute(f"select count(*), count(distinct address) from 'data/fills_{part}.parquet'").fetchall())
