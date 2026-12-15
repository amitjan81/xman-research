"""Pre-registered v2 evaluation (see LEARNINGS.md). Selection on core 2018-22; report on core 2023-26
(seen) and, with `holdout`, on H1.

  python v2_eval.py            -> selection + seen-set report, writes out/v2_choice.json
  python v2_eval.py holdout    -> applies the saved choice to out/v2_holdout.parquet
"""

import itertools
import json
import sys

import numpy as np
import pandas as pd

from spikes_ohlcv import OUT

COST = 12.0
SIZE = (1.0, 1.5)
NIFTY = (None, 30.0, 0.0)
KS = ("0.25", "0.35", "0.5", "0.75", "1", "inf")
TS = ("15", "30", "60", "eod")
MIN_YEAR = 30


def base(x):
    x = x[~x.skipped_reverted.astype(bool) & x.first_of_day.astype(bool) & (x.band > 0)].copy()
    x["y"] = x.day.str[:4].astype(int)
    return x


def apply(x, size, nifty):
    x = x[x.size_D <= size]
    if nifty is not None:
        x = x[~(x.nifty_dir_bps > nifty)]
    return x


def objective(x, col):
    by = x.groupby("y")[col].agg(["mean", "size"])
    by = by[by["size"] >= MIN_YEAR]
    return (by["mean"] - COST).median() if len(by) else np.nan, by


def daily_t(x, col, cost):
    d = (x[col] - cost).groupby(x.day).mean()
    return d.mean(), d.mean() / d.std() * np.sqrt(len(d)), len(d)


def report(x, col, label):
    q = x[col] - COST
    m, t, nd = daily_t(x, col, COST)
    ex = x[col.replace("pnl_", "exit_")].value_counts(normalize=True).round(2).to_dict()
    print(f"\n[{label}] trades {len(x)}, days {nd}; per-trade net @12 {q.mean():.1f} bps (median {q.median():.0f}, "
          f"worst {q.min():.0f}); daily-portfolio @8/12/15: "
          + ", ".join(f"{daily_t(x, col, c)[0]:.1f}" for c in (8, 12, 15)) + f"; daily t @12 {t:.2f}; exits {ex}")
    by = x.groupby("y")[col].agg(n="size", net=lambda s: s.mean() - COST)
    print("  by year:", {int(k): (int(v.n), round(v.net, 1)) for k, v in by.iterrows()})
    best = (x[col] - COST).groupby(x.day).sum().idxmax()
    print(f"  without best day ({best}): {(x[x.day != best][col] - COST).mean():.1f}")
    for nm, g in (("down", x[x.r_bps < 0]), ("up", x[x.r_bps > 0]), ("jump", x[x.jump]), ("build-up", x[~x.jump])):
        print(f"  {nm}: n {len(g)}, net {(g[col] - COST).mean():.1f}")
    sd = q.std()
    print(f"  per-trade SD {sd:.0f} bps -> trades needed for t=2 at +10 bps: {int((2 * sd / 10) ** 2)}")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "holdout":
        ch = json.loads((OUT / "v2_choice.json").read_text())
        h = apply(base(pd.read_parquet(OUT / "v2_holdout.parquet")), ch["size"], ch["nifty"])
        report(h, ch["col"], "H1 holdout, all years")
        return
    x = base(pd.read_parquet(OUT / "v2_core.parquet"))
    tr, seen = x[x.y <= 2022], x[x.y >= 2023]
    rows = []
    for size, nifty, k, t in itertools.product(SIZE, NIFTY, KS, TS):
        col = f"pnl_k{k}_t{t}"
        a = apply(tr, size, nifty)
        obj, by = objective(a, col)
        rows.append({"size": size, "nifty": nifty, "k": k, "t": t, "col": col, "obj": obj, "n": len(a),
                     "years": len(by), "pooled": a[col].mean() - COST})
    g = pd.DataFrame(rows).astype({"obj": float, "pooled": float}).sort_values("obj", ascending=False)
    g.to_csv(OUT / "v2_grid.csv", index=False)
    pd.set_option("display.width", 200)
    print(f"core after fixed rules: {len(x)} trades (train {len(tr)}, seen {len(seen)})")
    print("top 10 cells on 2018-22 (objective = median yearly net @12):")
    print(g.head(10).round(1).to_string(index=False))
    print("objective by stop (best over other params):", g.groupby("k")["obj"].max().round(1).to_dict())
    print("objective by time stop:", g.groupby("t")["obj"].max().round(1).to_dict())
    b = g.iloc[0]
    ch = {"size": b["size"], "nifty": None if pd.isna(b.nifty) else b.nifty, "col": b.col, "obj": b.obj}
    (OUT / "v2_choice.json").write_text(json.dumps(ch))
    print("\nCHOSEN:", ch, "-> KILL RULE TRIGGERED (no fade edge)" if b.obj <= 0 else "")
    report(apply(tr, ch["size"], ch["nifty"]), b.col, "core 2018-22 (selection)")
    report(apply(seen, ch["size"], ch["nifty"]), b.col, "core 2023-26 (seen)")


if __name__ == "__main__":
    main()
