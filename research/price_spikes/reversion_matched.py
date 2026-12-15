"""Chance baseline matched on volatility.

For each spike: the 40 other sessions of the same stock whose volatility over the SAME window
(the minutes after the onset minute to the close, or through the next session's close) was
closest to the spike day's. Volatility = mean 1-minute bar range ln(H/L) over the window: it is
direction-free, so a path that comes back and one that keeps going count the same.
Chance = how often price on those sessions moved >= 0.7|r| from its level at the onset minute,
averaged over both directions.

Two pools: 'all days' (any other session) and 'no-spike days' (sessions on which the stock had
no spike at this M, so placebo paths carry no reversion of their own).

  SPIKES=daily_spikes_m0.5.parquet python reversion_matched.py
"""

import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from detect_ohlcv import prepare
from load_history import load_symbol
from reversion_t1 import expiry_window
from spikes_ohlcv import OUT

N = 40
SPIKES = os.environ.get("SPIKES", "daily_spikes_m0.5.parquet")


def _hits(paths_min, paths_max, thr):
    return 0.5 * ((paths_min <= -thr).mean() + (paths_max >= thr).mean())


def one(sym):
    x = pd.read_parquet(OUT / SPIKES, filters=[("symbol", "==", sym)]).drop_duplicates(["day", "onset_mod"])
    if x.empty:
        return pd.DataFrame()
    p = prepare(load_symbol(sym))
    p["lr"] = np.log(p.h / p.l)
    mat = p.pivot_table(index="day", columns="mod", values="lc").ffill(axis=1).bfill(axis=1)
    M = mat.to_numpy()
    rr = p.pivot_table(index="day", columns="mod", values="lr").reindex(index=mat.index, columns=mat.columns).to_numpy()
    days = mat.index.to_numpy()
    row = {d: i for i, d in enumerate(days)}
    col = {m: i for i, m in enumerate(mat.columns)}
    cs = np.nancumsum(rr, axis=1)
    cc = np.cumsum(np.isfinite(rr), axis=1)
    tot, ctot = cs[:, -1], cc[:, -1]
    spike_day = np.isin(days, x.day.unique())
    nd = len(days)
    out = []
    for ev in x.itertuples():
        d, t, t0 = row[ev.day], col.get(ev.onset_mod), col.get(ev.start_mod)
        if t is None or t0 is None or d + 1 >= nd or t + 1 >= M.shape[1]:
            continue
        r, a = ev.r, 0.7 * abs(ev.r)
        R_same = (M[d, t + 1:] - M[d, t0]) / r
        R_next = (M[d + 1] - M[d, t0]) / r
        S, C = tot - cs[:, t], ctot - cc[:, t]
        volT = S / np.maximum(C, 1)
        S1 = S[:-1] + tot[1:]
        C1 = C[:-1] + ctot[1:]
        volT1 = np.append(S1 / np.maximum(C1, 1), np.nan)
        base = M[:, t]
        rec = {"symbol": sym, "day": ev.day, "onset_mod": ev.onset_mod, "W": ev.W,
               "rev_any_T": R_same.min() <= .3,
               "rev_any_T1": min(R_same.min(), R_next.min()) <= .3,
               "rev_T1_close": R_next[-1] <= .3,
               "vol_T_vs_normal": volT[d] / np.nanmedian(volT[max(0, d - 250):d]) if d > 20 else np.nan}
        for pool, ok in (("all", np.ones(nd, bool)), ("nospike", ~spike_day)):
            ok = ok.copy()
            ok[d] = False
            ok[-1] = False
            for hz, vol in (("T", volT), ("T1", volT1)):
                cand = np.flatnonzero(ok & (C > 0) & np.isfinite(vol) & (vol > 0))
                if len(cand) < N or not vol[d] > 0:
                    continue
                gap = np.abs(np.log(vol[cand] / vol[d]))
                idx = cand[np.argsort(gap)[:N]]
                ps = M[idx, t + 1:] - base[idx, None]
                if hz == "T":
                    rec[f"chance_{pool}_any_T"] = _hits(ps.min(1), ps.max(1), a)
                    rec[f"match_{pool}_T"] = np.exp(np.median(np.sort(gap)[:N])) - 1
                else:
                    pn = M[idx + 1] - base[idx, None]
                    rec[f"chance_{pool}_any_T1"] = _hits(np.minimum(ps.min(1), pn.min(1)),
                                                         np.maximum(ps.max(1), pn.max(1)), a)
                    rec[f"chance_{pool}_T1_close"] = _hits(pn[:, -1], pn[:, -1], a)
                    rec[f"match_{pool}_T1"] = np.exp(np.median(np.sort(gap)[:N])) - 1
        out.append(rec)
    return pd.DataFrame(out)


def main():
    x = pd.read_parquet(OUT / SPIKES, columns=["symbol"])
    with ProcessPoolExecutor(16) as ex:
        m = pd.concat(ex.map(one, sorted(x.symbol.unique())), ignore_index=True)
    cal = sorted(d for d in load_symbol("NIFTY_INDEX").day.unique() if pd.Timestamp(d).dayofweek < 5)
    m = m[~m.day.isin(expiry_window(cal))]
    old = pd.read_csv(OUT / ("reversion_t1_" + SPIKES.replace(".parquet", ".csv")))
    m = m.merge(old.drop_duplicates(["symbol", "day", "onset_mod"])[
        ["symbol", "day", "onset_mod", "chance_any_T", "chance_any_T1", "chance_T1_close",
         "chanceV_any_T", "chanceV_any_T1", "chanceV_T1_close"]], on=["symbol", "day", "onset_mod"], how="left")
    print(f"\n=== {SPIKES}: {len(m):,} spikes, expiry window excluded ===")
    rows = {}
    for lab, a, b in [("any time before close", "rev_any_T", "any_T"),
                      ("any time before next close", "rev_any_T1", "any_T1"),
                      ("at next close", "rev_T1_close", "T1_close")]:
        rows[lab] = {"reverted": m[a].mean(), "normal vol": m["chance_" + b].mean(),
                     "post-spike vol": m["chanceV_" + b].mean(),
                     "matched, all days": m[f"chance_all_{b}"].mean(),
                     "matched, no-spike days": m[f"chance_nospike_{b}"].mean()}
    print((100 * pd.DataFrame(rows).T).round(1).to_string())
    print("\nmedian match gap (|vol ratio - 1|):",
          {c: round(m[c].median(), 3) for c in m.columns if c.startswith("match_")})
    print("post-onset vol vs the stock's normal for that window, median:", round(m.vol_T_vs_normal.median(), 2))
    m["volq"] = pd.qcut(m.vol_T_vs_normal, 4, labels=["Q1 calm", "Q2", "Q3", "Q4 wild"])
    print("\nby post-spike volatility quartile (same day, any time):")
    print(m.groupby("volq", observed=True).agg(
        n=("rev_any_T", "size"), vol_x=("vol_T_vs_normal", "median"), reverted=("rev_any_T", "mean"),
        matched=("chance_nospike_any_T", "mean")).round(2).to_string())
    e = m.assign(y=m.day.str[:4])
    print("\nby year (same day, any time): reverted - matched (no-spike days), points")
    print((100 * e.groupby("y").apply(lambda g: g.rev_any_T.mean() - g.chance_nospike_any_T.mean())).round(1).to_frame("edge").T.to_string())
    m.to_csv(OUT / ("reversion_matched_" + SPIKES.replace(".parquet", ".csv")), index=False)


if __name__ == "__main__":
    main()
