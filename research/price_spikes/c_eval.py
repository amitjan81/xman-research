"""Pre-registered C-narrow (see LEARNINGS.md): continuation in the groups v2 excluded.

  python c_eval.py
"""

import itertools

import numpy as np
import pandas as pd

from load_history import load_symbol
from spikes_ohlcv import OUT

COST = 12.0
KC, TC, GC = ("0.5", "1", "inf"), ("30", "60", "eod"), ("0", "1")
MIN_YEAR = 20
MAX_PER_DAY = 10


def sample(x):
    x = x[x.first_of_day.astype(bool) & ~x.entry_locked.astype(bool) & ((x.band <= 0) | (x.size_D > 1.5))].copy()
    x = x.sort_values(["day", "onset_mod"])
    x = x[x.groupby("day").cumcount() < MAX_PER_DAY]
    x["y"] = x.day.str[:4].astype(int)
    x["wk"] = pd.to_datetime(x.day).dt.to_period("W")
    return x


def daily(x, col, cost=COST):
    return (x[col] - cost).groupby(x.day).mean()


def week_t(x, col, cost=COST):
    d = daily(x, col, cost)
    w = pd.Series(pd.to_datetime(d.index).to_period("W"), index=d.index)
    # week-clustered SE of the mean of daily P&L
    resid = (d - d.mean()).groupby(w.values).sum()
    se = np.sqrt((resid ** 2).sum()) / len(d)
    return d.mean(), d.mean() / se, len(d)


def objective(x, col):
    by = x.groupby("y").apply(lambda g: pd.Series({"n": len(g), "m": daily(g, col).mean()}))
    by = by[by.n >= MIN_YEAR]
    return by.m.median() if len(by) else np.nan


def report(x, col, label, nifty=None):
    m, t, nd = week_t(x, col)
    by = x.groupby("y").apply(lambda g: (len(g), round(daily(g, col).mean(), 1)))
    d = daily(x, col)
    wk = d.groupby(pd.to_datetime(d.index).to_period("W")).sum()
    no_best = (d[pd.to_datetime(d.index).to_period("W") != wk.idxmax()]).mean()
    print(f"\n[{label}] trades {len(x)}, days {nd}; daily-portfolio @8/12/15: "
          + ", ".join(f"{daily(x, col, c).mean():.1f}" for c in (8, 12, 15))
          + f"; week-clustered t @12 {t:.2f}; years +ve {(np.array([v[1] for v in by.values]) > 0).sum()}/{len(by)}; "
          f"without best week ({wk.idxmax()}): {no_best:.1f}; daily SD {d.std():.0f} -> days for t=2 at +10: {int((2 * d.std() / 10) ** 2)}")
    print("  by year (n, daily net):", {int(k): v for k, v in by.items()})
    print("  exits:", x[col.replace("pnl_", "exit_")].value_counts(normalize=True).round(2).to_dict(),
          "| per-trade gross", round(x[col].mean(), 1))
    for nm, g in (("band<=0", x[x.band <= 0]), ("size>1.5", x[x.size_D > 1.5]),
                  ("down", x[x.r_bps < 0]), ("up", x[x.r_bps > 0])):
        print(f"  {nm}: n {len(g)}, daily net {daily(g, col).mean():.1f}")
    if nifty is not None:
        hedged(x, col, nifty)


def hedged(x, col, nifty):
    """NIFTY move over each trade's actual holding window, in the position's direction."""
    xm = col.replace("pnl_", "xmod_")
    s = np.sign(x.r_bps)
    ent = [nifty.get((d, m + 1)) for d, m in zip(x.day, x.onset_mod)]  # close of onset+1 = open of onset+2
    ext = [nifty.get((d, min(int(e) - 1, 929))) if e < 9999 else np.nan for d, e in zip(x.day, x[xm])]
    mk = 1e4 * s * (np.array(ext, float) - np.array(ent, float))
    ok = np.isfinite(mk)
    beta = np.cov(x[col][ok], mk[ok])[0, 1] / np.var(mk[ok])
    print(f"  market part: NIFTY over the holding window {np.nanmean(mk):.1f} bps (in position direction); "
          f"beta {beta:.2f}; stock-specific (P&L - beta x NIFTY) {np.nanmean(x[col][ok] - beta * mk[ok]):.1f} bps gross")


def main():
    nb = load_symbol("NIFTY_INDEX")
    nb = nb[pd.to_datetime(nb.day).dt.dayofweek < 5]
    nifty = nb.drop_duplicates(["day", "mod"], keep="last").set_index(["day", "mod"]).c.map(np.log).to_dict()
    core, h1 = sample(pd.read_parquet(OUT / "v2_core.parquet")), sample(pd.read_parquet(OUT / "v2_holdout.parquet"))
    tr, seen = core[core.y <= 2022], core[core.y >= 2023]
    rows = [{"k": k, "t": t, "g": g, "col": f"pnl_c_k{k}_t{t}_g{g}", "obj": objective(tr, f"pnl_c_k{k}_t{t}_g{g}")}
            for k, t, g in itertools.product(KC, TC, GC)]
    g = pd.DataFrame(rows).sort_values("obj", ascending=False)
    g.to_csv(OUT / "c_grid.csv", index=False)
    print(f"C-narrow sample: core train {len(tr)}, seen {len(seen)}, H1 {len(h1)}")
    print(g.round(1).to_string(index=False))
    b = g.iloc[0]
    print("\nCHOSEN:", b.col, round(b.obj, 1), "-> KILL RULE: no continuation edge" if b.obj <= 0 else "")
    report(tr, b.col, "core 2018-22 (selection)", nifty)
    report(seen, b.col, "core 2023-26 (seen, consistency)", nifty)
    report(h1, b.col, "H1 holdout (PROOF)", nifty)


if __name__ == "__main__":
    main()
