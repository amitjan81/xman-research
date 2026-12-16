"""Fade-the-spike trade on real spikes vs the same trade on volatility-matched placebo days.

Trade: enter against the spike at the onset minute's close. Target = start + 0.3 r (70% of the
move back). Not hit -> exit at that day's close. P&L in bps of entry, before costs.
Placebo: same stock, same minute, the 40 no-spike sessions whose rest-of-day volatility
(mean 1-min bar range) was closest to the spike day's; same target distance, both directions.

  SPIKES=daily_spikes_m0.5.parquet python trade_pnl.py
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


def trade(best, close, dist):
    """best: entry-relative best price each minute in the trade's favour (bar low for a short,
    bar high for a long); close: entry-relative last close in the trade's favour. A limit order
    at the target fills when a bar touches it."""
    hit = best.max(-1) >= dist
    pnl = np.where(hit, dist, close)
    return hit, pnl


def one(sym):
    x = pd.read_parquet(OUT / SPIKES, filters=[("symbol", "==", sym)]).drop_duplicates(["day", "onset_mod"])
    if x.empty:
        return pd.DataFrame()
    p = prepare(load_symbol(sym))
    p["lr"] = np.log(p.h / p.l)
    mat = p.pivot_table(index="day", columns="mod", values="lc").ffill(axis=1).bfill(axis=1)
    M = mat.to_numpy()
    lo = np.log(p.pivot_table(index="day", columns="mod", values="l").reindex(index=mat.index, columns=mat.columns)).to_numpy()
    hi = np.log(p.pivot_table(index="day", columns="mod", values="h").reindex(index=mat.index, columns=mat.columns)).to_numpy()
    lo = np.where(np.isfinite(lo), lo, M)
    hi = np.where(np.isfinite(hi), hi, M)
    rr = p.pivot_table(index="day", columns="mod", values="lr").reindex(index=mat.index, columns=mat.columns).to_numpy()
    days = mat.index.to_numpy()
    row = {d: i for i, d in enumerate(days)}
    col = {m: i for i, m in enumerate(mat.columns)}
    cs, cc = np.nancumsum(rr, axis=1), np.cumsum(np.isfinite(rr), axis=1)
    nospike = ~np.isin(days, x.day.unique())
    out = []
    for ev in x.itertuples():
        d, t, t0 = row[ev.day], col.get(ev.onset_mod), col.get(ev.start_mod)
        if t is None or t0 is None or t + 1 >= M.shape[1]:
            continue
        s = np.sign(ev.r)
        entry = M[d, t]
        dist = s * (entry - (M[d, t0] + 0.3 * ev.r))  # distance to target, in the trade's favour
        if not dist > 0:
            continue
        ext = lo if s > 0 else hi
        hit, pnl = trade(-s * (ext[d, t + 1:] - entry), -s * (M[d, -1] - entry), dist)
        S, C = cs[:, -1] - cs[:, t], cc[:, -1] - cc[:, t]
        vol = S / np.maximum(C, 1)
        normal = np.nanmedian(vol[max(0, d - 250):d]) if d > 20 else np.nan
        ok = nospike & (C > 0) & (vol > 0)
        ok[d] = False
        cand = np.flatnonzero(ok)
        if len(cand) < N:
            continue
        idx = cand[np.argsort(np.abs(np.log(vol[cand] / vol[d])))[:N]]
        b = M[idx, t][:, None]
        ph, pq = trade(np.vstack([hi[idx, t + 1:] - b, b - lo[idx, t + 1:]]),
                       np.concatenate([M[idx, -1] - b[:, 0], b[:, 0] - M[idx, -1]]), dist)
        miss = ~ph
        out.append({"symbol": sym, "day": ev.day, "onset_mod": ev.onset_mod, "r_bps": 1e4 * ev.r,
                    "D_bps": 1e4 * ev.sig, "dist_bps": 1e4 * dist, "mins_left": M.shape[1] - 1 - t,
                    "vol_after_x": vol[d] / normal, "vol_placebo_x": np.median(vol[idx]) / normal,
                    "hit": hit, "pnl_bps": 1e4 * pnl,
                    "p_hit": ph.mean(), "p_pnl_bps": 1e4 * pq.mean(),
                    "p_loss_bps": 1e4 * pq[miss].mean() if miss.any() else np.nan})
    return pd.DataFrame(out)


def main():
    x = pd.read_parquet(OUT / SPIKES, columns=["symbol"])
    with ProcessPoolExecutor(16) as ex:
        m = pd.concat(ex.map(one, sorted(x.symbol.unique())), ignore_index=True)
    cal = sorted(d for d in load_symbol("NIFTY_INDEX").day.unique() if pd.Timestamp(d).dayofweek < 5)
    m = m[~m.day.isin(expiry_window(cal))]
    m.to_csv(OUT / ("trade_pnl_" + SPIKES.replace(".parquet", ".csv")), index=False)
    pd.set_option("display.width", 220)

    def summ(g):
        miss = g[~g.hit]
        return pd.Series({
            "n": len(g), "spike move": g.r_bps.abs().median(), "daily range D": g.D_bps.median(),
            "target dist": g.dist_bps.median(), "vol after (x normal)": g.vol_after_x.median(),
            "placebo vol (x normal)": g.vol_placebo_x.median(),
            "hit %": 100 * g.hit.mean(), "avg win": g.dist_bps[g.hit].mean(), "avg miss": miss.pnl_bps.mean(),
            "avg pnl": g.pnl_bps.mean(), "median pnl": g.pnl_bps.median(),
            "worst 5% pnl": g.pnl_bps.quantile(.05),
            "placebo hit %": 100 * g.p_hit.mean(), "placebo avg miss": g.p_loss_bps.mean(),
            "placebo avg pnl": g.p_pnl_bps.mean()})

    print(f"=== {SPIKES}, expiry window excluded, bps before costs ===")
    print(summ(m).round(1).to_string())
    print("\nby year:")
    print(m.groupby(m.day.str[:4]).apply(summ)[["n", "hit %", "avg win", "avg miss", "avg pnl",
                                                "placebo hit %", "placebo avg pnl"]].round(1).T.to_string())


if __name__ == "__main__":
    main()
