"""How many F&O stocks a day make big moves? COUNTS ONLY (no returns after the spike are looked at).

Per stock-day, F&O member months, liquid that day (20-session median value >= Rs 50 cr):
  w1/w5   largest |close-to-close move| over 1 / 5 minutes, same guards as spikes_v2.py
  w30/w60 same over 30 / 60 minutes (window start >= 09:20; no per-bar value guard)
  day     |close / previous close - 1|;  gap  |open / previous close - 1|

  python spike_counts.py   -> out/spike_counts.parquet + printed tables
"""
import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from detect_ohlcv import FIRST, MIN_BAR_VALUE, TICKS, prepare
from load_history import load_symbol
from membership import MEMBERSHIP, is_member
from spikes_ohlcv import MIN_DAY_VALUE, OUT
from spikes_v2 import _weekdays
from tickfeat import DATA, DAYS


def one(args):
    sym, tick = args
    raw = load_symbol(sym)
    if raw.empty:
        return pd.DataFrame()
    p = prepare(_weekdays(raw))
    d = p.groupby("day").agg(o=("o", "first"), c=("c", "last"), value=("value", "sum"))
    out = pd.DataFrame({"day_ret": d.c / d.c.shift(1) - 1, "gap": d.o / d.c.shift(1) - 1,
                        "elig": d.value.shift(1).rolling(20, min_periods=10).median() >= MIN_DAY_VALUE})
    same = lambda W: (p.day.to_numpy() == p.day.shift(W).to_numpy()) & ((p["mod"] - p["mod"].shift(W)) == W).to_numpy()
    for W in (1, 5, 30, 60):
        r = (np.exp(p.lc - p.lc.shift(W)) - 1).abs().where(same(W) & (p["mod"] - W >= FIRST))
        if W <= 5:
            r = r.where(((p.c - p.c.shift(W)).abs() >= TICKS * tick - 1e-9)
                        & (p.value.rolling(W, min_periods=W).min() >= MIN_BAR_VALUE))
        out[f"w{W}"] = r.groupby(p.day).max()
    out["symbol"] = sym
    return out.reset_index()


def main():
    u = pd.read_csv(DATA / DAYS[0] / "universe.csv")
    tick = dict(zip(u[u.role == "SPOT"].tradingsymbol, u[u.role == "SPOT"].tick_size))
    ever = set().union(*(set(v[1]) for k, v in json.load(open(MEMBERSHIP)).items() if k >= "2018-01"))
    root = "/home/qa/runtime/data/backtest/datasets/dhan_equity_min"
    syms = sorted(s for s in ever | set(pd.read_csv(OUT / "universe.csv").symbol) if os.path.isdir(f"{root}/{s}"))
    with ProcessPoolExecutor(12) as ex:
        x = pd.concat(ex.map(one, [(s, tick.get(s, 0.05)) for s in syms]), ignore_index=True)
    x = x[x.elig.astype(bool) & np.array([is_member(s, d) for s, d in zip(x.symbol, x.day)])]
    x = x[x.day_ret.abs() < 0.30]  # unadjusted splits / bad candles
    x["s5"] = x[["w1", "w5"]].max(axis=1)
    x["day_abs"], x["gap_abs"] = x.day_ret.abs(), x.gap.abs()
    x.to_parquet(OUT / "spike_counts.parquet", index=False)
    x["y"] = x.day.str[:4]
    nd = x.groupby("y").day.nunique()
    print("symbols", x.symbol.nunique(), "days", x.day.nunique(), "stocks/day by year",
          (x.groupby("y").size() / nd).round(0).to_dict())
    for lab, z in (("2018-26", x), ("2023-26", x[x.y >= "2023"]), ("2026", x[x.y == "2026"])):
        days = pd.Index(sorted(z.day.unique()))
        rows = []
        for m in ("s5", "w30", "w60", "gap_abs", "day_abs"):
            for th in (0.02, 0.03, 0.04, 0.05):
                n = z[z[m] >= th].groupby("day").size().reindex(days, fill_value=0)
                rows.append((m, th, len(z[z[m] >= th]), n.mean(), n.median(), 100 * (n >= 1).mean(), 100 * (n >= 2).mean(), n.max(), n.idxmax()))
        print(f"\n{lab} ({len(days)} days)")
        print(pd.DataFrame(rows, columns=["move", "min", "total", "avg/day", "median/day", "%days>=1", "%days>=2", "max", "maxday"]).round(2).to_string(index=False))
    print("\n5-min spikes >=3% / >=4% per year:", (x[x.s5 >= .03].groupby("y").size()).to_dict(), (x[x.s5 >= .04].groupby("y").size()).to_dict())
    print("days per year", nd.to_dict())


if __name__ == "__main__":
    main()
