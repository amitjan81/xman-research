"""Run the OHLCV-only spike detector, attach outcomes and features.

  python spikes_ohlcv.py ticks     -> 5-day tick-built bars  (out/ohlcv_spikes_ticks.csv)
  python spikes_ohlcv.py history   -> Dhan 1-min history     (out/ohlcv_spikes_history.parquet)

Outcome, from the onset bar (the moment the spike is known), as the share of the move
still held: R(h) = (ln c[onset+h] - ln c[start]) / r.  R <= 0.3 = reverted.
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from detect_ohlcv import add_window, crossings, episodes, prepare
from tickfeat import DATA, DAYS, OUT

HORIZONS = (1, 2, 5, 15, 30, 60)
LIVE_SATURDAYS = {"2020-02-01", "2024-01-20", "2025-02-01"}
MIN_DAY_VALUE = 50e7  # Rs 50 crore
SIG_FLOOR = 0.3


def outcomes_and_features(p: pd.DataFrame, e: pd.DataFrame, nifty: pd.Series | None = None) -> pd.DataFrame:
    sym, day, mod = p.symbol.to_numpy(), p.day.to_numpy(), p["mod"].to_numpy()
    lc, h, l, v, c = (p[k].to_numpy() for k in ("lc", "h", "l", "v", "c"))
    # session bounds per row
    first_row = p.groupby(["symbol", "day"]).cumcount().to_numpy()
    sess_len = p.groupby(["symbol", "day"])["mod"].transform("size").to_numpy()
    last_row = np.arange(len(p)) - first_row + sess_len - 1
    if nifty is None:
        nifty = p[p.symbol == "NIFTY_INDEX"].set_index(["day", "mod"]).lc
    rows = []
    for ev in e.itertuples():
        i, W, r = ev.onset_row, ev.W, ev.r
        s = np.sign(r)
        i0 = i - W
        end = last_row[i]
        R = lambda j: (lc[j] - lc[i0]) / r if j <= end else np.nan  # noqa: E731
        o = {f"R{hh}": R(i + hh) for hh in HORIZONS}
        o["R_eod"] = (lc[end] - lc[i0]) / r
        fut30 = lc[i + 1:min(i + 30, end) + 1]
        fut = lc[i + 1:end + 1]
        o["Rmin30"] = ((fut30 - lc[i0]) / r).min() if len(fut30) else np.nan
        o["Rmin_eod"] = ((fut - lc[i0]) / r).min() if len(fut) else np.nan
        o["Rmax_eod"] = ((fut - lc[i0]) / r).max() if len(fut) else np.nan
        o["mins_left"] = end - i
        win = slice(i0 + 1, i + 1)
        H, Lo = h[win].max(), l[win].min()
        pre = slice(max(i0 - 60, i - first_row[i]), i0 + 1)
        vpre = np.median(v[pre]) if i0 - (i - first_row[i]) >= 10 else np.nan
        sess0 = i - first_row[i]
        o.update({
            "vol_ratio": np.log1p(v[win].mean()) - np.log1p(vpre),
            "vwap_ratio": (np.log((((h + l + c) / 3)[win] * v[win]).sum() / v[win].sum()) - lc[i0]) / r if v[win].sum() > 0 else np.nan,
            "clv_dir": ((c[i] - Lo) / (H - Lo) if s > 0 else (H - c[i]) / (H - Lo)) if H > Lo else np.nan,
            "overshoot": (np.log(H) - lc[i0]) / r if s > 0 else (np.log(Lo) - lc[i0]) / r,
            "path_eff": abs(lc[i] - lc[i0]) / np.abs(np.diff(lc[i0:i + 1])).sum() if W > 1 else 1.0,
            "pre_trend30": s * (lc[i0] - lc[max(sess0, i0 - 30)]) / (ev.sig / np.sqrt(W) * np.sqrt(30)),
            "new_extreme": int((c[i] > h[sess0:i0 + 1].max()) if s > 0 else (c[i] < l[sess0:i0 + 1].min())),
            "nifty_dir_bps": s * (nifty.get((ev.day, ev.onset_mod), np.nan) - nifty.get((ev.day, ev.start_mod), np.nan)) * 1e4,
        })
        rows.append(o)
    out = pd.concat([e.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    out["nifty_share"] = out.nifty_dir_bps / out.r_bps.abs()
    return out


def summary(x: pd.DataFrame) -> None:
    print(f"\nepisodes {len(x):,}  symbols {x.symbol.nunique()}  days {x.day.nunique()}  "
          f"({len(x) / x.day.nunique() / x.symbol.nunique():.2f} per stock-day)")
    print("move size |bps| by first window:")
    print(x.assign(a=x.r_bps.abs()).groupby("W").a.describe(percentiles=[.1, .25, .5, .75, .9]).round(0).to_string())
    print("\nreverted (<30% of move left), % of spikes with that horizon available:")
    rows = {}
    for c in [f"R{h}" for h in HORIZONS] + ["R_eod"]:
        y = x[c].dropna()
        rows[c.replace("R", "after ").replace("_eod", "close") + ("m" if c != "R_eod" else "")] = {
            "n": len(y), "reverted %": round(100 * (y <= .3).mean()), "fully back %": round(100 * (y <= 0).mean()),
            "median held": round(y.median(), 2)}
    print(pd.DataFrame(rows).T.to_string())
    print(f"reverted at any point within 30m: {100 * (x.Rmin30 <= .3).mean():.0f}%   "
          f"before close: {100 * (x.Rmin_eod <= .3).mean():.0f}%")


def run(p: pd.DataFrame, tick: dict) -> pd.DataFrame:
    p = prepare(p)
    for W in (1, 5):
        p = add_window(p, W)
    stocks = p[p.symbol != "NIFTY_INDEX"]
    e = episodes(crossings(stocks, tick))
    return outcomes_and_features(p, e)


def _one_symbol(args):
    sym, tick = args
    from load_history import load_symbol
    nb = load_symbol("NIFTY_INDEX")
    nifty = prepare(nb).set_index(["day", "mod"]).lc if len(nb) else pd.Series(dtype=float)
    raw = load_symbol(sym)
    if raw.empty:
        return pd.DataFrame()
    # weekend days are NSE mock sessions, except these live special sessions
    wd = pd.to_datetime(raw.day).dt.dayofweek
    raw = raw[(wd < 5) | raw.day.isin(LIVE_SATURDAYS)]
    p = prepare(raw)
    for W in (1, 5):
        p = add_window(p, W)  # calibration fitted per symbol over its own history
    e = episodes(crossings(p, tick))
    # point-in-time liquidity, same bar as the universe rule: median daily traded value over
    # the previous 20 sessions >= Rs 50 cr
    dv = p.groupby("day").value.sum()
    elig = (dv.shift(1).rolling(20, min_periods=10).median() >= MIN_DAY_VALUE).rename("eligible")
    e = e.merge(elig, left_on="day", right_index=True, how="left")
    e = e[e.eligible.fillna(False).astype(bool)].drop(columns="eligible").reset_index(drop=True)
    # sigma sanity: a window's sigma must be at least SIG_FLOOR x the stock's typical sigma
    # (median of daily medians over the previous 250 sessions). Guards against compressed
    # sigma in circuit-locked or stale periods, where tiny moves would score as 5-sigma.
    for W in (1, 5):
        dm = p.groupby("day")[f"sig{W}"].median()
        typ = dm.shift(1).rolling(250, min_periods=60).median().rename(f"typ{W}")
        e = e.merge(typ, left_on="day", right_index=True, how="left")
    typ_w = np.where(e.W == 1, e.typ1, e.typ5)
    e["sig_vs_typical"] = e.sig / typ_w
    e = e[e.sig_vs_typical >= SIG_FLOOR].drop(columns=["typ1", "typ5"]).reset_index(drop=True)
    x = outcomes_and_features(p, e, nifty)
    x["a1"], x["a5"] = p.attrs["a1"], p.attrs["a5"]
    return x


def run_history(tick: dict) -> pd.DataFrame:
    from concurrent.futures import ProcessPoolExecutor
    uni = pd.read_csv(OUT / "universe.csv")
    syms = sorted(uni[uni.keep].symbol)
    with ProcessPoolExecutor(max_workers=16) as ex:
        parts = list(ex.map(_one_symbol, [(s, tick) for s in syms]))
    return pd.concat([q for q in parts if len(q)], ignore_index=True)


def main() -> None:
    u = pd.read_csv(DATA / DAYS[0] / "universe.csv")
    tick = dict(zip(u[u.role == "SPOT"].tradingsymbol, u[u.role == "SPOT"].tick_size))
    mode = sys.argv[1] if len(sys.argv) > 1 else "ticks"
    if mode == "ticks":
        x = run(pd.read_parquet(OUT / "ohlcv_ticks_1m.parquet"), tick)
        x.to_csv(OUT / "ohlcv_spikes_ticks.csv", index=False)
    else:
        x = run_history(tick)
        x.to_parquet(OUT / "ohlcv_spikes_history.parquet", index=False)
    summary(x)


if __name__ == "__main__":
    main()
