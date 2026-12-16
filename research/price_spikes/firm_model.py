"""The firm model: fade spikes of at least 200 bps, with a stop-loss.

Spike : close-to-close move >= 200 bps within 1 or 5 minutes (same guards as daily_spikes:
        >= 5 ticks, >= Rs 5 lakh per bar, from 09:20, liquid stock, no weekend sessions).
        All days, expiry included.
Entry : against the spike, at the close of the minute after the onset.
Target: start + 0.3 r (70% of the move back); limit fills when a bar touches it.
Stop  : k x |r| beyond the entry; fills at the stop, or at the bar's open if it opened past it.
        If target and stop fall in the same bar, the stop is assumed first.
Exit  : otherwise at the day's close.
k is picked on 2018-2022 (net of COST) and reported on 2023-2026.

  python firm_model.py
"""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from detect_ohlcv import prepare
from load_history import load_symbol
from spikes_ohlcv import OUT

MIN_BPS = 200
COST = 8.0
KS = (0.5, 0.75, 1.0, 1.5, 2.0, np.inf)


def one(sym):
    x = pd.read_parquet(OUT / "daily_spikes_m0.25.parquet", filters=[("symbol", "==", sym)])
    x = x[x.r_bps.abs() >= MIN_BPS].drop_duplicates(["day", "onset_mod"])
    if x.empty:
        return pd.DataFrame()
    p = prepare(load_symbol(sym))
    piv = lambda c: p.pivot_table(index="day", columns="mod", values=c)
    C = piv("c").ffill(axis=1).bfill(axis=1)
    O = np.log(piv("o").reindex_like(C).fillna(C)).to_numpy()
    H = np.log(piv("h").reindex_like(C).fillna(C)).to_numpy()
    L = np.log(piv("l").reindex_like(C).fillna(C)).to_numpy()
    days, mods = C.index.to_numpy(), C.columns.to_numpy()
    C = np.log(C.to_numpy())
    dc = pd.Series(C[:, -1])
    dmu, dsd = dc.shift(1).rolling(20).mean().to_numpy(), dc.shift(1).rolling(20).std().to_numpy()
    row = {d: i for i, d in enumerate(days)}
    col = {m: i for i, m in enumerate(mods)}
    out = []
    for ev in x.itertuples():
        d, t, t0 = row[ev.day], col.get(ev.onset_mod), col.get(ev.start_mod)
        if t is None or t0 is None or t + 2 >= len(mods):
            continue
        s, a = np.sign(ev.r), abs(ev.r)
        e = C[d, t + 1]
        dist = -s * ((C[d, t0] + 0.3 * ev.r) - e)  # favourable distance to target
        if not dist > 0:
            continue  # already 70% back one minute after the onset
        fav = -s * ((L if s > 0 else H)[d, t + 2:] - e)  # best price each bar, in the trade's favour
        adv = s * ((H if s > 0 else L)[d, t + 2:] - e)   # worst price each bar, against the trade
        opn = s * (O[d, t + 2:] - e)                     # bar open, against the trade
        last = -s * (C[d, -1] - e)
        hit_t = np.flatnonzero(fav >= dist)
        it = hit_t[0] if len(hit_t) else np.inf
        bb = (np.exp(C[d, t0]) - np.exp(dmu[d] - 2 * dsd[d])) / (np.exp(dmu[d] + 2 * dsd[d]) - np.exp(dmu[d] - 2 * dsd[d])) \
            if d >= 20 and dsd[d] > 0 else np.nan
        rec = {"symbol": sym, "day": ev.day, "onset_mod": ev.onset_mod, "r_bps": 1e4 * ev.r, "D_bps": 1e4 * ev.sig,
               "bb_day": bb if s > 0 else 1 - bb, "dist_bps": 1e4 * dist}
        for k in KS:
            stop = k * a
            hs = np.flatnonzero(adv >= stop)
            i_s = hs[0] if len(hs) else np.inf
            if i_s <= it and np.isfinite(i_s):
                pnl, ex = -max(stop, opn[int(i_s)]), "stop"
            elif np.isfinite(it):
                pnl, ex = dist, "target"
            else:
                pnl, ex = last, "close"
            rec[f"pnl_k{k}"], rec[f"exit_k{k}"] = 1e4 * pnl, ex
        out.append(rec)
    return pd.DataFrame(out)


def summ(g, k):
    q = g[f"pnl_k{k}"] - COST
    ex = g[f"exit_k{k}"]
    return {"trades": len(g), "target %": 100 * (ex == "target").mean(), "stopped %": 100 * (ex == "stop").mean(),
            "avg win": q[q > 0].mean(), "avg loss": q[q <= 0].mean(), "avg net": q.mean(),
            "worst": q.min(), "t-stat": q.mean() / q.std() * np.sqrt(len(q))}


def main():
    syms = sorted(pd.read_parquet(OUT / "daily_spikes_m0.25.parquet", columns=["symbol"]).symbol.unique())
    with ProcessPoolExecutor(16) as ex:
        m = pd.concat(ex.map(one, syms), ignore_index=True)
    m.to_csv(OUT / "firm_model.csv", index=False)
    m["y"] = m.day.str[:4].astype(int)
    tr, te = m[m.y <= 2022], m[m.y >= 2023]
    pd.set_option("display.width", 200)
    print(f"spikes >= {MIN_BPS} bps: {len(m):,} (train 2018-22 {len(tr):,}, test 2023-26 {len(te):,}); "
          f"median move {m.r_bps.abs().median():.0f} bps, median target dist {m.dist_bps.median():.0f} bps")
    tab = pd.DataFrame({(per, "none" if np.isinf(k) else f"{k}x"): summ(g, k)
                        for per, g in (("train", tr), ("test", te)) for k in KS}).T
    print(f"\nnet of {COST:.0f} bps, bps per trade:")
    print(tab.round(1).to_string())
    kk = max((k for k in KS), key=lambda k: summ(tr, k)["avg net"])
    print(f"\nstop picked on train: {kk}x the spike move")
    c = f"pnl_k{kk}"
    print("test by year:", (te.groupby("y")[c].mean() - COST).round(1).to_dict(), te.groupby("y").size().to_dict())
    print("train by year:", (tr.groupby("y")[c].mean() - COST).round(1).to_dict())
    for lab, g in (("band >= 0.5", te[te.bb_day >= 0.5]), ("band < 0.5", te[te.bb_day < 0.5])):
        print(f"test {lab}:", {k: round(v, 1) for k, v in summ(g, kk).items()})
    i = m[(m.symbol == "INDUSINDBK") & (m.day == "2025-03-11")]
    print("\nINDUSINDBK 2025-03-11:", i[["r_bps", "dist_bps", c, f"exit_k{kk}", "pnl_kinf"]].round(0).to_dict("records"))


if __name__ == "__main__":
    main()
