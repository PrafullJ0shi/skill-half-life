import argparse, json
from . import demo, pipeline


def main(argv=None):
    ap = argparse.ArgumentParser(prog="shl", description="Skill Half-Life")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="run the lock step on a small synthetic data set")
    a = ap.parse_args(argv)
    if a.cmd == "demo":
        B = pipeline.build(demo.connect())
        cat = B["cat"]
        cat["group"] = cat.index.str.extract(r"0x([a-z]+)")[0].values
        print(cat.groupby("group").agg(wallets=("category", "size"), good_w1=("good_w1", "sum"),
              lost_charm=("lost_charm", "sum"), one_hit_wonder=("ohw", "sum"), mean_weight=("weight", "mean")).round(2).to_string())
        print("population:", len(B["pop"]), " last input day:", B["last_day"])
    return 0
