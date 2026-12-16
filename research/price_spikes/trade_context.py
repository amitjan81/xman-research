"""Fade-the-spike trade split by where the stock sat in its range and whether volume faded.

Range (Bollinger, 20 periods, 2 sd), measured BEFORE the spike, at the spike's start price:
  daily     : 20 prior daily closes
  intraday  : 100 prior 1-minute closes (= 20 five-minute bars)
  position %B in the spike's direction: 0 = band the spike moves away from, 1 = band it moves
  toward (>1 already outside). An up spike from the upper band and a down spike from the lower
  band both have %B near 1.
Volume: per-minute volume in the 5 minutes after the onset / per-minute volume during the spike
  (fading < 1); also vs the stock's normal volume at those minutes (median of 20 prior days).
Because volume after the spike is only known 5 minutes later, the trade enters at the close of
onset + 5 minutes (skipped if the target was already hit by then). Target = start + 0.3 r;
not hit -> exit at the close. bps, before costs.

  SPIKES=daily_spikes_m0.5.parquet python trade_context.py
"""

import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from detect_ohlcv import prepare
from load_history import load_symbol
from reversion_t1 import expiry_window
from spikes_ohlcv import OUT

SPIKES = os.environ.get("SPIKES", "daily_spikes_m0.5.parquet")
WAIT = 5
THRU = 2e-4


def pctb(x, mu, sd):
    return (x - (mu - 2 * sd)) / (4 * sd)


def one(sym):
    x = pd.read_parquet(OUT / SPIKES, filters=[("symbol", "==", sym)]).drop_duplicates(["day", "onset_mod"])
    if x.empty:
        return pd.DataFrame()
    p = prepare(load_symbol(sym))
    piv = lambda c: p.pivot_table(index="day", columns="mod", values=c)
    C = piv("c")
    C = C.ffill(axis=1).bfill(axis=1)
    H = piv("h").reindex_like(C).fillna(C).to_numpy()
    L = piv("l").reindex_like(C).fillna(C).to_numpy()
    V = piv("v").reindex_like(C).fillna(0).to_numpy()
    days = C.index.to_numpy()
    mods = C.columns.to_numpy()
    C = C.to_numpy()
    dclose = C[:, -1]
    dmu = pd.Series(dclose).shift(1).rolling(20).mean().to_numpy()
    dsd = pd.Series(dclose).shift(1).rolling(20).std().to_numpy()
    flat = C.ravel()
    row = {d: i for i, d in enumerate(days)}
    col = {m: i for i, m in enumerate(mods)}
    nm = len(mods)
    out = []
    for ev in x.itertuples():
        d, t, t0 = row[ev.day], col.get(ev.onset_mod), col.get(ev.start_mod)
        if t is None or t0 is None or d < 21 or t + WAIT + 1 >= nm:
            continue
        s = np.sign(ev.r)
        start, onset = C[d, t0], C[d, t]
        target = np.exp(np.log(start) + 0.3 * ev.r)
        k = d * nm + t0  # 100 one-minute closes before the spike start
        hist = flat[k - 100:k + 1]
        b_day = pctb(start, dmu[d], dsd[d])
        b_in = pctb(start, hist.mean(), hist.std())
        b_day, b_in = (b_day, b_in) if s > 0 else (1 - b_day, 1 - b_in)
        spike_v = V[d, t0 + 1:t + 1].mean()
        post_v = V[d, t + 1:t + 1 + WAIT].mean()
        norm_v = np.median(V[d - 20:d, t + 1:t + 1 + WAIT].mean(axis=1))
        fav = lambda px: -s * np.log(px / onset)
        best_now = fav(L[d, t + 1:] if s > 0 else H[d, t + 1:])
        dist = fav(target)
        rec = {"symbol": sym, "day": ev.day, "onset_mod": ev.onset_mod, "r_bps": 1e4 * ev.r,
               "bb_day": b_day, "bb_intra": b_in, "vol_fade": post_v / spike_v if spike_v > 0 else np.nan,
               "vol_post_vs_normal": post_v / norm_v if norm_v > 0 else np.nan}
        hit0 = best_now.max() >= dist
        rec["pnl_now"] = 1e4 * (dist if hit0 else fav(C[d, -1]))
        rec["hit_now"] = hit0
        already = best_now[:WAIT].max() >= dist
        rec["already_hit"] = already
        if not already:
            e = C[d, t + WAIT]
            fe = lambda px: -s * np.log(px / e)
            b = fe(L[d, t + WAIT + 1:] if s > 0 else H[d, t + WAIT + 1:])
            dd = fe(target)
            if dd > 0:
                h = b.max() >= dd
                h2 = b.max() >= dd + THRU  # conservative: the limit fills only if price trades through it
                rec.update(hit=h, pnl=1e4 * (dd if h else fe(C[d, -1])), dist_bps=1e4 * dd,
                           hit_thru=h2, pnl_thru=1e4 * (dd if h2 else fe(C[d, -1])))
        out.append(rec)
    return pd.DataFrame(out)


def stats(g):
    g = g.dropna(subset=["pnl"])
    return pd.Series({"n": len(g), "hit %": 100 * g.hit.astype(bool).mean(), "avg win": g.pnl[g.hit.astype(bool)].mean(),
                      "avg miss": g.pnl[~g.hit.astype(bool)].mean(), "avg pnl": g.pnl.mean()}).round(1)


def main():
    x = pd.read_parquet(OUT / SPIKES, columns=["symbol"])
    with ProcessPoolExecutor(16) as ex:
        m = pd.concat(ex.map(one, sorted(x.symbol.unique())), ignore_index=True)
    cal = sorted(d for d in load_symbol("NIFTY_INDEX").day.unique() if pd.Timestamp(d).dayofweek < 5)
    m["expiry_window"] = m.day.isin(expiry_window(cal))
    m.to_csv(OUT / ("trade_context_all_" + SPIKES.replace(".parquet", ".csv")), index=False)
    m = m[~m.expiry_window].copy()
    m.to_csv(OUT / ("trade_context_" + SPIKES.replace(".parquet", ".csv")), index=False)
    pd.set_option("display.width", 220)
    print(f"=== {SPIKES}: {len(m):,} spikes; already back within 5 min: {100 * m.already_hit.mean():.1f}% ===")
    print("entry at onset (as before): avg pnl %.1f bps; entry at onset+5: " % m.pnl_now.mean(), stats(m).to_dict())
    cuts = {"bb_day": [-np.inf, 0.2, 0.5, 0.8, 1.0, np.inf], "bb_intra": [-np.inf, 0.2, 0.5, 0.8, 1.0, np.inf],
            "vol_fade": [0, .3, .5, .8, np.inf], "vol_post_vs_normal": [0, 1, 2, 4, np.inf]}
    for c, b in cuts.items():
        print(f"\nby {c}:")
        print(m.groupby(pd.cut(m[c], b), observed=True).apply(stats).to_string())
    m["band"] = pd.cut(m.bb_day, [-np.inf, 0.5, 0.8, np.inf], labels=["day<0.5", "day0.5-0.8", "day>0.8"])
    m["fade"] = pd.cut(m.vol_fade, [0, .3, .5, np.inf], labels=["fade<0.3", "0.3-0.5", "sustain>0.5"])
    print("\navg pnl (n) by daily band x volume fade:")
    t = m.dropna(subset=["pnl"]).groupby(["band", "fade"], observed=True).pnl.agg(["mean", "size"]).round(1)
    print(t.unstack().to_string())
    best = m[(m.band == "day>0.8") & (m.fade == "fade<0.3")]
    print("\nday>0.8 & fade<0.3, by year:")
    print(best.groupby(best.day.str[:4]).apply(stats).T.to_string())


if __name__ == "__main__":
    main()
