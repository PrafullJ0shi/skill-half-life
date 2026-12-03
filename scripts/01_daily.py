"""Pass 1: per wallet per UTC day aggregates from the public fill files (read only)."""
import duckdb, sys
SRC = sys.argv[1] if len(sys.argv) > 1 else "/workspace/herd-of-top-traders/data/hf"
OUT = sys.argv[2] if len(sys.argv) > 2 else "data/daily.parquet"
c = duckdb.connect(); c.execute("pragma threads=4; pragma memory_limit='6GB'")
c.execute(f"""copy (
 select address, cast(timestamp at time zone 'UTC' as date) as day,
  count(*) fills,
  sum(case when realized_pnl<>0 or direction like 'Close%' or is_liquidation then 1 else 0 end) closes,
  sum(realized_pnl)::double pnl, sum(fee)::double fee,
  sum(price*size)::double vol,
  sum(case when direction like 'Open%' then price*size else 0 end)::double open_vol,
  sum(case when not crossed then 1 else 0 end) maker_fills,
  sum(case when is_liquidation then 1 else 0 end) liq_fills,
  max(case when realized_pnl<>0 then realized_pnl::double end) best_close,
  min(case when realized_pnl<>0 then realized_pnl::double end) worst_close,
  count(distinct coin) coins
 from read_parquet('{SRC}/fills_*.parquet') where asset_class='perp'
 group by 1,2) to '{OUT}' (format parquet)""")
print(c.execute(f"select count(*), count(distinct address), min(day), max(day) from '{OUT}'").fetchall())
