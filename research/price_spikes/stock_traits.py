"""Point-in-time stock traits for experiment S (prior data only, measured on the spike day).

T1 D        : 21-session median daily ln(H/L)              (already in v2 as D_bps)
T2 beta     : beta of daily close-to-close returns to NIFTY over the 60 prior sessions
T3 liquidity: 20-session median daily traded value (Rs)
T4 price    : prior session close
T5 spikefreq: number of days with a >= 200 bps spike in the prior 250 sessions
T6 ac5      : lag-1 autocorrelation of 5-minute returns over the prior 60 sessions (all bars)

  python stock_traits.py core|holdout|h3   -> out/traits_<u>.parquet (keyed symbol, day)
"""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from detect_ohlcv import prepare
from load_history import load_symbol
from spikes_ohlcv import OUT
from spikes_v2 import _weekdays


def _daily(sym, ac=False):
    p = prepare(_weekdays(load_symbol(sym)))
    d = p.groupby("day").agg(close=("c", "last"), value=("value", "sum"), H=("h", "max"), L=("l", "min"))
    if ac:  # 5-minute return lag-1 products and squares per day (all bars)
        b = p[p["mod"] % 5 == 4][["day", "mod", "lc"]].copy()
        b["r"] = b.groupby("day").lc.diff()
        b["rl"] = b.groupby("day").r.shift(1)
        g = b.dropna().assign(xy=lambda z: z.r * z.rl, xx=lambda z: z.r ** 2).groupby("day")[["xy", "xx"]].sum()
        d = d.join(g)
    return d


def one(args):
    sym, spike_days = args
    try:
        d = _daily(sym, ac=True)
    except Exception:  # noqa: BLE001
        return pd.DataFrame()
    n = _daily("NIFTY_INDEX").close
    r = np.log(d.close).diff()
    rn = np.log(n).diff().reindex(r.index)
    cov = r.rolling(60, min_periods=40).cov(rn).shift(1)
    var = rn.rolling(60, min_periods=40).var().shift(1)
    sp = pd.Series(0, index=d.index)
    sp.loc[sp.index.isin(spike_days)] = 1
    out = pd.DataFrame({
        "symbol": sym, "day": d.index,
        "D": np.log(d.H / d.L).shift(1).rolling(21, min_periods=15).median().to_numpy(),
        "beta": (cov / var).to_numpy(),
        "liquidity": d.value.shift(1).rolling(20, min_periods=10).median().to_numpy(),
        "price": d.close.shift(1).to_numpy(),
        "spikefreq": sp.shift(1).rolling(250, min_periods=120).sum().to_numpy(),
        "ac5": (d.xy.shift(1).rolling(60, min_periods=40).sum() / d.xx.shift(1).rolling(60, min_periods=40).sum()).to_numpy(),
    })
    return out


def main():
    u = sys.argv[1] if len(sys.argv) > 1 else "core"
    x = pd.read_parquet(OUT / f"v2_{u}.parquet", columns=["symbol", "day"])
    days = x.groupby("symbol").day.apply(lambda s: set(s.unique()))
    with ProcessPoolExecutor(16) as ex:
        t = pd.concat(ex.map(one, [(s, days[s]) for s in days.index]), ignore_index=True)
    t.to_parquet(OUT / f"traits_{u}.parquet", index=False)
    print(u, len(t), "stock-days;", t[["beta", "liquidity", "price", "spikefreq"]].describe().loc[["50%"]].to_dict("records"))


if __name__ == "__main__":
    main()
