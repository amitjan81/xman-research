"""Out-of-sample check of the Bollinger/volume filter for the fade trade.

Rule: daily-band position (spike direction) >= B and post-spike volume <= V x normal.
Pick (B, V) on 2018-2022 by average P&L net of COST (min 300 trades); then report the chosen
rule, and the whole grid, on 2023-2026. Fills: 'touch' (limit fills when a bar touches the
target) and 'through' (price must trade 2 bps past it). Costs are round-trip bps.

  python oos.py   (reads out/trade_context_daily_spikes_m0.5.csv)
"""

import itertools
import os

import numpy as np
import pandas as pd

from spikes_ohlcv import OUT

COST = 8.0
COSTS = (0.0, 5.0, 8.0, 10.0)
B = (-np.inf, 0.2, 0.35, 0.5, 0.65, 0.8, 1.0)
V = (2.0, 3.0, 4.0, 6.0, np.inf)
MIN_N = 300
ALL_DAYS = os.environ.get("ALL_DAYS") == "1"  # include expiry day + 3 days before


def sel(m, b, v):
    return m[(m.bb_day >= b) & (m.vol_post_vs_normal <= v)]


def main():
    src = "trade_context_all_daily_spikes_m0.5.csv" if ALL_DAYS else "trade_context_daily_spikes_m0.5.csv"
    m = pd.read_csv(OUT / src).dropna(subset=["pnl", "bb_day", "vol_post_vs_normal"])
    m["y"] = m.day.str[:4].astype(int)
    tr, te = m[m.y <= 2022], m[m.y >= 2023]
    grid = []
    for b, v in itertools.product(B, V):
        a, z = sel(tr, b, v), sel(te, b, v)
        grid.append({"B": b, "V": v, "n_train": len(a), "train": a.pnl.mean() - COST,
                     "n_test": len(z), "test": z.pnl.mean() - COST, "test_thru": z.pnl_thru.mean() - COST})
    g = pd.DataFrame(grid)
    ok = g[g.n_train >= MIN_N]
    best = ok.loc[ok.train.idxmax()]
    pd.set_option("display.width", 200)
    print(f"grid (net of {COST:.0f} bps, touch fills unless noted):")
    print(g.round(1).to_string(index=False))
    print(f"\nrank correlation train vs test across grid cells (n_train>={MIN_N}): "
          f"{ok.train.corr(ok.test, method='spearman'):.2f}")
    print(f"\nCHOSEN on 2018-2022: band >= {best.B}, post volume <= {best.V}x normal")
    z = sel(te, best.B, best.V)
    rows = {}
    for c in COSTS:
        for f, col in (("touch", "pnl"), ("through", "pnl_thru")):
            rows[(c, f)] = {"avg net bps": z[col].mean() - c, "win %": 100 * (z[col] - c > 0).mean()}
    print(f"test 2023-2026: {len(z)} trades ({len(z) / 4:.0f}/yr)")
    print(pd.DataFrame(rows).T.round(1).to_string())
    by = z.groupby("y").agg(n=("pnl", "size"), gross=("pnl", "mean"), thru=("pnl_thru", "mean"))
    by["net_touch"], by["net_thru"] = by.gross - COST, by.thru - COST
    print(f"\ntest by year (net of {COST:.0f} bps):")
    print(by.round(1).T.to_string())
    q = z.pnl - COST
    print(f"\ntest trade distribution net bps: p5 {q.quantile(.05):.0f}, p25 {q.quantile(.25):.0f}, "
          f"median {q.median():.0f}, p75 {q.quantile(.75):.0f}, worst {q.min():.0f}; "
          f"t-stat of mean {q.mean() / q.std() * np.sqrt(len(q)):.2f}")
    g.to_csv(OUT / ("oos_grid_all_days.csv" if ALL_DAYS else "oos_grid.csv"), index=False)
    if ALL_DAYS:
        e = m.groupby(["expiry_window", m.y >= 2023]).pnl.agg(["size", "mean"]).round(1)
        print("\nall spikes, gross avg pnl by expiry window x test period:")
        print(e.to_string())


if __name__ == "__main__":
    main()
