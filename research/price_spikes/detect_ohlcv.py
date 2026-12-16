"""Spike detection from OHLCV only (no quotes, no order book).

Input panel: symbol, day, mod, o, h, l, c, v (1-minute bars; minute-of-day IST).
For W in {1, 5}:
  r_W(t)      ln(c_t / c_{t-W}), both bars in the same session
  range_W(t)  ln(max h / min l) over bars t-W+1..t
  f_W(b)      intraday shape: median over symbol-days of range_W / that symbol-day's median,
              per 5-minute bucket b (whole-sample estimate)
  level_W(t)  median of range_W / f_W over the trailing 60*W bars that end at t-W
              (strictly before the window; spans earlier sessions)
  sigma_W(t)  a_W * level_W(t) * f_W(bucket t); a_W calibrated once so that the bulk of
              |r_W / sigma_W| has the median of a standard normal (0.6745)
  L_W(t)      r_W / sigma_W
Spike crossing: |L_W| >= K, |c_t - c_{t-W}| >= 5 ticks, every bar in the window traded at
least MIN_BAR_VALUE rupees, window starts at or after 09:20.
Episode: same-sign crossings on a symbol-day less than GAP bars apart (either W).
Onset = first crossing (the moment the spike is known). Move = that crossing's r.
Nothing else filters: volume, VWAP, wick and path shape are recorded as features.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

K = 5.0
TICKS = 5
MIN_BAR_VALUE = 5e5  # rupees per 1-minute bar
GAP = 10
TRAIL = 60
FIRST = 9 * 60 + 20
OPEN, CLOSE = 9 * 60 + 15, 15 * 60 + 29


def prepare(p: pd.DataFrame) -> pd.DataFrame:
    p = p[(p["mod"] >= OPEN) & (p["mod"] <= CLOSE)].sort_values(["symbol", "day", "mod"]).reset_index(drop=True)
    p["lc"] = np.log(p.c)
    p["bucket"] = (p["mod"] - OPEN) // 5
    p["value"] = p.v * p.c
    return p


def add_window(p: pd.DataFrame, W: int, a: float | None = None) -> pd.DataFrame:
    """Vectorised: rolling ops run over each symbol's whole series and are masked where the
    window would cross a session boundary. Pass a to reuse a calibration; else it is fitted."""
    same = (p.symbol.to_numpy() == p.symbol.shift(W).to_numpy()) & (p.day.to_numpy() == p.day.shift(W).to_numpy())
    ok = pd.Series(same, index=p.index) & ((p["mod"] - p["mod"].shift(W)) == W)
    p[f"r{W}"] = (p.lc - p.lc.shift(W)).where(ok)
    okw = ok if W > 1 else pd.Series(True, index=p.index)
    hi = p.h.rolling(W, min_periods=W).max()
    lo = p.l.rolling(W, min_periods=W).min()
    rng = np.log(hi / lo).where(okw)
    p[f"rng{W}"] = rng
    p[f"minval{W}"] = p.value.rolling(W, min_periods=W).min().where(okw)
    sd = [p.symbol, p.day]
    norm = rng / rng.groupby(sd).transform("median")
    f = norm.groupby(p.bucket).median()
    f = f / f.median()
    p[f"f{W}"] = p.bucket.map(f)
    d = (rng / p[f"f{W}"]).where(rng > 0)
    lvl = d.groupby(p.symbol).transform(lambda x: x.shift(W).rolling(TRAIL * W, min_periods=TRAIL * W // 2).median())
    raw = lvl * p[f"f{W}"]
    if a is None:
        a = 0.6745 / (p[f"r{W}"].abs() / raw).median()
    p[f"sig{W}"] = a * raw
    p[f"L{W}"] = p[f"r{W}"] / p[f"sig{W}"]
    p.attrs[f"a{W}"] = a
    return p


def crossings(p: pd.DataFrame, tick: dict[str, float]) -> pd.DataFrame:
    out = []
    t = p.symbol.map(tick).fillna(0.05)
    for W in (1, 5):
        g = p.groupby(["symbol", "day"], sort=False)
        dc = (p.c - g.c.shift(W)).abs()
        m = ((p[f"L{W}"].abs() >= K) & (dc >= TICKS * t - 1e-9) & (p[f"minval{W}"] >= MIN_BAR_VALUE)
             & (p["mod"] - W >= FIRST))
        x = p.loc[m, ["symbol", "day", "mod", f"r{W}", f"L{W}", f"sig{W}"]].copy()
        x.columns = ["symbol", "day", "mod", "r", "L", "sig"]
        x["W"] = W
        x["row"] = x.index
        out.append(x)
    return pd.concat(out).sort_values(["symbol", "day", "mod", "W"]).reset_index(drop=True)


def episodes(x: pd.DataFrame) -> pd.DataFrame:
    x = x.copy()
    x["sgn"] = np.sign(x.r)
    new = ((x.symbol != x.symbol.shift()) | (x.day != x.day.shift()) | (x.sgn != x.sgn.shift())
           | (x["mod"] - x["mod"].shift() >= GAP))
    x["ep"] = new.cumsum()
    first = x.groupby("ep").first()
    agg = x.groupby("ep").agg(last_mod=("mod", "max"), max_absL=("L", lambda s: s.abs().max()),
                              n_cross=("L", "size"), has_W1=("W", lambda s: (s == 1).any()),
                              has_W5=("W", lambda s: (s == 5).any()))
    e = first[["symbol", "day", "mod", "W", "r", "L", "sig", "row"]].rename(
        columns={"mod": "onset_mod", "row": "onset_row"}).join(agg).reset_index(drop=True)
    e["start_mod"] = e.onset_mod - e.W
    e["r_bps"] = e.r * 1e4
    return e
