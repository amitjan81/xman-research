"""S11u* rerun with its 1% order cap measured against a Rs 15 lakh sleeve instead of the compounding Rs 1 crore book (Fable final ruling D2).
  ONE_CRORE_FINAL=1 ./capped.sh 20G python final_size.py CACHE     (CACHE = file for final_split.py's later steps)"""
import sys

import numpy as np
import pandas as pd

import common as C
import engine as G
import final_split as F

SLEEVE = 15e5


def main(cache):
    o = F.rerun(cache)
    m = G.Market(C.load_eq())
    cr, med = C.cash_returns(m.days).to_numpy(), m.med.copy()
    old = o["star"][0]
    d = old
    for _ in range(3):                                         # the scale depends on equity, so repeat until it settles
        E = C.CAPITAL * (1 + d.ret).cumprod().reindex(m.days).ffill().fillna(1.0)
        m.med = med * (E.to_numpy() / SLEEVE)[:, None]
        new = F.simulate_stock(m, cr, "S11u", F.BAD)
        gap, d = float((new[0].ret - d.ret).abs().max()), new[0]
        print("largest daily change from the last pass", round(gap, 6))
    C.PERIODS["six"] = (F.SIX, "2026-12-24")
    for k, x in (("old size", old), ("Rs 15 lakh", d)):
        print(k, {p: {q: round(C.metrics(x, p)[q], 4) for q in ("cagr", "sharpe", "maxdd")} for p in ("six", "pre_final", "all")}, "invested", round(x.exposure[F.SIX:].mean(), 3), round(x.exposure[:"2022"].mean(), 3))
    o["star"] = new[:3]
    pd.to_pickle(o, cache)


if __name__ == "__main__":
    main(sys.argv[-1])
