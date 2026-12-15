"""Is spike reversion more than ordinary price wander?

Null for each spike: same stock, same minute of day, 40 random other sessions. From that
minute, how often does the price fall back by >= 70% of the spike's move (|r|) within the
horizon (i.e. would a 'reverted' label be hit by chance)? Two forms:
  at h      price at minute +h is back by >= 0.7|r| (matches 'reverted at h')
  any time  price touches -0.7|r| at some minute before close (matches 'reverted any time')
Ordinary minutes are calmer than post-spike minutes, so this null understates chance
reversion when volatility stays high after a spike (see the post-spike volatility check).
"""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from detect_ohlcv import prepare
from load_history import load_symbol
from spikes_ohlcv import OUT

H = (5, 30, 60)
N = 40


def one(sym):
    rng = np.random.default_rng(abs(hash(sym)) % 2**32)
    x = pd.read_parquet(OUT / "ohlcv_spikes_history.parquet", filters=[("symbol", "==", sym)])
    if x.empty:
        return pd.DataFrame()
    p = prepare(load_symbol(sym))
    mat = p.pivot_table(index="day", columns="mod", values="lc").ffill(axis=1)
    p["lr"] = np.log(p.h / p.l)
    rngm = p.pivot_table(index="day", columns="mod", values="lr").reindex(index=mat.index, columns=mat.columns).to_numpy()
    dayrow = {d: i for i, d in enumerate(mat.index)}
    days = mat.index.to_numpy()
    M = mat.to_numpy()
    cols = {m: i for i, m in enumerate(mat.columns)}
    out = []
    for ev in x.itertuples():
        t = cols.get(ev.onset_mod)
        if t is None:
            continue
        other = np.flatnonzero(days != ev.day)
        idx = rng.choice(other, size=min(N, len(other)), replace=False)
        pick = M[idx]
        # post-spike volatility vs the placebo days, from bar ranges over the next 60 minutes
        w = slice(t + 1, min(t + 61, M.shape[1]))
        k = np.nanmean(rngm[dayrow[ev.day], w]) / np.nanmean(rngm[idx, w]) if w.start < M.shape[1] else np.nan
        base = pick[:, t]
        thr = -0.7 * abs(ev.r)
        s = np.sign(ev.r)
        o = {"symbol": sym, "day": ev.day, "onset_mod": ev.onset_mod}
        for h in H:
            if t + h < M.shape[1]:
                o[f"null{h}"] = np.nanmean(s * (pick[:, t + h] - base) <= thr)
        path = s * (pick[:, t + 1:] - base[:, None])
        o["null_close"] = np.nanmean(path[:, -1] <= thr) if path.shape[1] else np.nan
        o["null_any"] = np.nanmean(np.nanmin(path, axis=1) <= thr) if path.shape[1] else np.nan
        o["vol_k"] = k
        if path.shape[1] and np.isfinite(k):
            for h in H:
                if t + h < M.shape[1]:
                    o[f"nullv{h}"] = np.nanmean(k * s * (pick[:, t + h] - base) <= thr)
            o["nullv_close"] = np.nanmean(k * path[:, -1] <= thr)
            o["nullv_any"] = np.nanmean(k * np.nanmin(path, axis=1) <= thr)
        out.append(o)
    return pd.DataFrame(out)


def main():
    x = pd.read_parquet(OUT / "ohlcv_spikes_history.parquet")
    with ProcessPoolExecutor(16) as ex:
        n = pd.concat(ex.map(one, sorted(x.symbol.unique())), ignore_index=True)
    n = n.drop_duplicates(["symbol", "day", "onset_mod"])
    m = x.drop_duplicates(["symbol", "day", "onset_mod"]).merge(n, on=["symbol", "day", "onset_mod"])
    print(f"post-spike volatility vs same minutes on other days (bar ranges, next 60m): median x{m.vol_k.median():.2f}")
    rows = {}
    for lab, a, b in [("after 5m", "R5", "5"), ("after 30m", "R30", "30"), ("after 60m", "R60", "60"),
                      ("at close", "R_eod", "_close"), ("any time before close", "Rmin_eod", "_any")]:
        d = m.dropna(subset=[a, "null" + b, "nullv" + b])
        rows[lab] = {"n": len(d), "spikes reverted %": round(100 * (d[a] <= .3).mean(), 1),
                     "chance, normal vol %": round(100 * d["null" + b].mean(), 1),
                     "chance, post-spike vol %": round(100 * d["nullv" + b].mean(), 1)}
    print(pd.DataFrame(rows).T.to_string())
    n.to_csv(OUT / "reversion_null.csv", index=False)


if __name__ == "__main__":
    main()
