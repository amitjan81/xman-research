"""Rupee splits of the capital over 2021-2026 (owner: latest six years). Reset each April; no borrowing; before tax. Output: out/splits_six_years.csv."""
import numpy as np
import pandas as pd

import common as C
from evaluate import load

A, B = "2021-01-01", "2026-12-24"
S = ["S8", "S11u", "S2b", "S1"]
BOOKS = {"S8 only": (100, 0, 0, 0), "S11u only": (0, 100, 0, 0), "S2b only": (0, 0, 100, 0), "S1 only": (0, 0, 0, 100), "Careful": (15, 0, 15, 15), "Recommended": (30, 0, 30, 30),
         "40% stocks": (20, 20, 25, 25), "50% stocks": (25, 25, 20, 20), "60% stocks": (30, 30, 15, 15), "70% stocks": (35, 35, 15, 15), "100% stocks": (50, 50, 0, 0)}


def book(w, D):
    cash = D[S[0]].cash
    R = np.column_stack([D[s].ret for s in S] + [cash])
    w = np.array([*w, 100 - sum(w)]) / 100
    v, out, days = w.copy(), [], cash.index
    for i in range(len(R)):
        if i and days[i].month == 4 and days[i - 1].month == 3:
            v = v.sum() * w
        a = v.sum()
        v = v * (1 + R[i])
        out.append(v.sum() / a - 1)
    return pd.DataFrame({"ret": out, "cash": cash.to_numpy()}, index=days)


def tail(r, n=10000, years=8, block=20, seed=3):
    """1-in-10 worst fall over 8 years, blocks of about a month drawn from the six years only."""
    g, T, x = np.random.default_rng(seed), int(252 * years), r.to_numpy()
    out = []
    for _ in range(n // 1000):
        st = g.integers(0, len(x), (1000, T // block + 1))
        p = x[(st[:, :, None] + np.arange(block)).reshape(1000, -1)[:, :T] % len(x)]
        w = np.cumprod(1 + p, axis=1)
        out.append((w / np.maximum(np.maximum.accumulate(w, axis=1), 1) - 1).min(axis=1))
    return np.percentile(np.concatenate(out), 10)


def main():
    D = {s: load(s)[A:B] for s in S}
    C.PERIODS["six"] = (A, B)
    rows = {}
    for k, w in BOOKS.items():
        d = book(w, D)
        m = C.metrics(d, "six")
        y = (1 + d.ret).groupby(d.index.year).prod() - 1
        rows[k] = {"cagr": 100 * m["cagr"], "sharpe": m["sharpe"], "worst_fall": 100 * m["maxdd"], "one_in_10_fall": 100 * tail(d.ret), "worst_year": 100 * y.min(),
                   "since_Oct_2024": 100 * ((1 + d.ret["2024-10-01":]).prod() ** (365.25 / 814) - 1), **{str(a): 100 * b for a, b in y.items()}}
    n = C.nifty().tri.pct_change()[A:B]
    q = pd.DataFrame({"ret": n, "cash": C.cash_returns(n.index)})
    m, y = C.metrics(q, "six"), (1 + n).groupby(n.index.year).prod() - 1
    rows["NIFTY"] = {"cagr": 100 * m["cagr"], "sharpe": m["sharpe"], "worst_fall": 100 * m["maxdd"], "one_in_10_fall": 100 * tail(n), "worst_year": 100 * y.min(),
                     "since_Oct_2024": 100 * ((1 + n["2024-10-01":]).prod() ** (365.25 / 814) - 1), **{str(a): 100 * b for a, b in y.items()}}
    t = pd.DataFrame(rows).T
    t.to_csv(C.OUT / "splits_six_years.csv")
    print(t.round(1).assign(sharpe=t.sharpe.round(2)).to_string())


if __name__ == "__main__":
    main()
