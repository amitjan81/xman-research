"""Reversion through the next session (T+1), with and without the days leading to expiry.

For each spike: R(t) = (ln c(t) - ln c(start)) / r along the path from the onset through
the close of the stock's next session. Reverted = R <= 0.3 (less than 30% of the move left).
Chance: same stock, same minute, 40 random other sessions, path to that session's next
close; it counts when price falls back >= 0.7|r| from the onset level. 'Post-spike vol'
scales the placebo path by the spike day's next-60-minute bar-range ratio (an upper bound,
since that ratio is measured over minutes that include any reversion).

Expiry: monthly stock F&O expiry = last Thursday of the month up to Aug 2025, last Tuesday
from Sep 2025; on a holiday, the previous trading day. 'Expiry window' = the expiry day and
the 3 trading days before it.
"""

import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from detect_ohlcv import prepare
from load_history import load_symbol
from spikes_ohlcv import OUT

N = 40
SPIKES = os.environ.get("SPIKES", "ohlcv_spikes_history.parquet")
PRE = 3


def expiry_window(trading_days: list[str]) -> set[str]:
    td = pd.DatetimeIndex(sorted(trading_days))
    out = set()
    for (y, m), _ in pd.Series(td, index=td).groupby([td.year, td.month]):
        wd = 3 if (y, m) < (2025, 9) else 1  # Thursday / Tuesday
        last = pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0)
        while last.dayofweek != wd:
            last -= pd.Timedelta(days=1)
        i = td.searchsorted(last, side="right") - 1  # previous trading day if a holiday
        if i < 0:
            continue
        for j in range(max(0, i - PRE), i + 1):
            out.add(td[j].strftime("%Y-%m-%d"))
    return out


def one(sym):
    rng = np.random.default_rng(abs(hash(sym)) % 2**32)
    x = pd.read_parquet(OUT / SPIKES, filters=[("symbol", "==", sym)])
    x = x.drop_duplicates(["day", "onset_mod"])
    if x.empty:
        return pd.DataFrame()
    p = prepare(load_symbol(sym))
    p["lr"] = np.log(p.h / p.l)
    mat = p.pivot_table(index="day", columns="mod", values="lc").ffill(axis=1).bfill(axis=1)
    rr = p.pivot_table(index="day", columns="mod", values="lr").reindex(index=mat.index, columns=mat.columns).to_numpy()
    M = mat.to_numpy()
    days = mat.index.to_numpy()
    row = {d: i for i, d in enumerate(days)}
    col = {m: i for i, m in enumerate(mat.columns)}
    out = []
    for ev in x.itertuples():
        d, t, t0 = row[ev.day], col.get(ev.onset_mod), col.get(ev.start_mod)
        if t is None or t0 is None or d + 1 >= len(days):
            continue
        s, r = np.sign(ev.r), ev.r
        same, nxt = M[d, t + 1:], M[d + 1]
        R_same = (same - M[d, t0]) / r
        R_next = (nxt - M[d, t0]) / r
        thr = -0.7 * abs(r)
        cand = np.flatnonzero(np.arange(len(days) - 1) != d)
        idx = rng.choice(cand, size=min(N, len(cand)), replace=False)
        base = M[idx, t]
        ps = s * (M[idx, t + 1:] - base[:, None])
        pn = s * (M[idx + 1] - base[:, None])
        w = slice(t + 1, min(t + 61, M.shape[1]))
        k = np.nanmean(rr[d, w]) / np.nanmean(rr[idx, w]) if w.start < M.shape[1] else 1.0
        k = k if np.isfinite(k) else 1.0
        mn_same = ps.min(axis=1) if ps.shape[1] else np.full(len(idx), np.inf)
        mn_t1 = np.minimum(mn_same, pn.min(axis=1))
        out.append({
            "symbol": sym, "day": ev.day, "onset_mod": ev.onset_mod, "W": ev.W, "next_day": days[d + 1],
            "rev_any_T": (R_same.min() <= .3) if len(R_same) else False,
            "rev_any_T1": min(R_same.min() if len(R_same) else np.inf, R_next.min()) <= .3,
            "rev_T1_close": R_next[-1] <= .3,
            "R_T1_close": R_next[-1],
            "gap_R": (nxt[0] - M[d, -1]) / r,
            "chance_any_T": (mn_same <= thr).mean(), "chance_any_T1": (mn_t1 <= thr).mean(),
            "chance_T1_close": (pn[:, -1] <= thr).mean(),
            "chanceV_any_T": (k * mn_same <= thr).mean(), "chanceV_any_T1": (k * mn_t1 <= thr).mean(),
            "chanceV_T1_close": (k * pn[:, -1] <= thr).mean(),
        })
    return pd.DataFrame(out)


def table(m: pd.DataFrame) -> pd.DataFrame:
    rows = {}
    for lab, a, b in [("any time before close (T)", "rev_any_T", "any_T"),
                      ("any time before next close (T+1)", "rev_any_T1", "any_T1"),
                      ("at next close (T+1)", "rev_T1_close", "T1_close")]:
        rows[lab] = {"spikes reverted %": round(100 * m[a].mean(), 1),
                     "chance, normal vol %": round(100 * m["chance_" + b].mean(), 1),
                     "chance, post-spike vol %": round(100 * m["chanceV_" + b].mean(), 1)}
    return pd.DataFrame(rows).T


def main():
    x = pd.read_parquet(OUT / SPIKES)
    with ProcessPoolExecutor(16) as ex:
        m = pd.concat(ex.map(one, sorted(x.symbol.unique())), ignore_index=True)
    cal = sorted(load_symbol("NIFTY_INDEX").day.unique())
    cal = [d for d in cal if pd.Timestamp(d).dayofweek < 5]
    exp = expiry_window(cal)
    m["expiry_window"] = m.day.isin(exp)
    m["next_in_expiry_window"] = m.next_day.isin(exp)
    pd.set_option("display.width", 200)
    for lab, d in [("ALL spikes", m), ("EXCLUDING expiry day + 3 days before", m[~m.expiry_window]),
                   ("ONLY expiry day + 3 days before", m[m.expiry_window])]:
        print(f"\n=== {lab}: {len(d):,} spikes ===")
        print(table(d).to_string())
    e = m[~m.expiry_window]
    print("\nexcluding expiry window, by year (reverted any time before T+1 close vs chance post-spike vol):")
    print(e.groupby(e.day.str[:4]).agg(n=("rev_any_T1", "size"), rev=("rev_any_T1", "mean"),
                                        chanceV=("chanceV_any_T1", "mean")).assign(
        rev=lambda d: (100 * d.rev).round(0), chanceV=lambda d: (100 * d.chanceV).round(0)).T.to_string())
    print(f"\nexpiry-window days: {len(exp)} of {len(cal)} sessions; median overnight gap toward reversal "
          f"{-e.gap_R.median():.2f} of the move")
    m.to_csv(OUT / ("reversion_t1.csv" if SPIKES == "ohlcv_spikes_history.parquet" else
                    "reversion_t1_" + SPIKES.replace(".parquet", ".csv")), index=False)


if __name__ == "__main__":
    main()
