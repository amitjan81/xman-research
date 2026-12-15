"""Spikes scaled by DAILY volatility instead of 1-minute volatility.

D(stock, day) = median of the daily high-low range ln(H/L) over the previous 21 sessions.
A spike is a close-to-close move over 1 or 5 minutes of at least M x D (M from the grid),
plus the same guards as before: >= 5 ticks, every bar in the window traded >= Rs 5 lakh,
window starts at or after 09:20, stock liquid that day (20-session median value >= Rs 50 cr),
weekend mock sessions dropped. Episodes and outcomes as in spikes_ohlcv.py.

  python spikes_daily.py 0.25 0.5 0.75 1.0   -> out/daily_spikes_m<M>.parquet
"""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from detect_ohlcv import FIRST, MIN_BAR_VALUE, TICKS, episodes, prepare
from load_history import load_symbol
from spikes_ohlcv import LIVE_SATURDAYS, MIN_DAY_VALUE, OUT, outcomes_and_features
from tickfeat import DATA, DAYS


def one(args):
    sym, ms, tick = args
    nb = load_symbol("NIFTY_INDEX")
    nifty = prepare(nb).set_index(["day", "mod"]).lc
    raw = load_symbol(sym)
    wd = pd.to_datetime(raw.day).dt.dayofweek
    p = prepare(raw[(wd < 5) | raw.day.isin(LIVE_SATURDAYS)])
    daily = p.groupby("day").agg(H=("h", "max"), L=("l", "min"), value=("value", "sum"))
    D = np.log(daily.H / daily.L).shift(1).rolling(21, min_periods=15).median().rename("D")
    elig = (daily.value.shift(1).rolling(20, min_periods=10).median() >= MIN_DAY_VALUE).rename("eligible")
    p = p.merge(D, left_on="day", right_index=True, how="left").merge(elig, left_on="day", right_index=True, how="left")
    t = tick.get(sym, 0.05)
    xs = []
    for W in (1, 5):
        same = (p.symbol.to_numpy() == p.symbol.shift(W).to_numpy()) & (p.day.to_numpy() == p.day.shift(W).to_numpy())
        ok = pd.Series(same, index=p.index) & ((p["mod"] - p["mod"].shift(W)) == W)
        r = (p.lc - p.lc.shift(W)).where(ok)
        minval = p.value.rolling(W, min_periods=W).min()
        dc = (p.c - p.c.shift(W)).abs()
        L = r / p.D
        base = (dc >= TICKS * t - 1e-9) & (minval >= MIN_BAR_VALUE) & (p["mod"] - W >= FIRST) & p.eligible.fillna(False).astype(bool)
        x = pd.DataFrame({"symbol": p.symbol, "day": p.day, "mod": p["mod"], "r": r, "L": L, "sig": p.D,
                          "W": W, "row": p.index})[base & (L.abs() >= min(ms))]
        xs.append(x)
    allx = pd.concat(xs).sort_values(["symbol", "day", "mod", "W"]).reset_index(drop=True)
    out = []
    for m in ms:
        c = allx[allx.L.abs() >= m].reset_index(drop=True)
        if c.empty:
            continue
        e = episodes(c)
        o = outcomes_and_features(p, e, nifty)
        o["M"] = m
        out.append(o)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def main():
    ms = [float(a) for a in sys.argv[1:]] or [0.25, 0.5, 0.75, 1.0]
    u = pd.read_csv(DATA / DAYS[0] / "universe.csv")
    tick = dict(zip(u[u.role == "SPOT"].tradingsymbol, u[u.role == "SPOT"].tick_size))
    uni = pd.read_csv(OUT / "universe.csv")
    syms = sorted(uni[uni.keep].symbol)
    with ProcessPoolExecutor(16) as ex:
        x = pd.concat(ex.map(one, [(s, ms, tick) for s in syms]), ignore_index=True)
    for m in ms:
        d = x[x.M == m]
        d.to_parquet(OUT / f"daily_spikes_m{m:g}.parquet", index=False)
        a = d.r_bps.abs()
        print(f"M={m:g}: {len(d):,} spikes ({len(d) / d.day.nunique():.1f}/day across universe), "
              f"median move {a.median():.0f} bps, median D {1e4 * d.sig.median():.0f} bps, W=5 share {(d.W == 5).mean():.0%}")


if __name__ == "__main__":
    main()
