"""v2 (after Fable review 1): spikes >= 200 bps with onset at the first crossing that meets 200 bps,
plus a realistic fade simulation over a grid of stops and time stops.

Spike  : close-to-close move >= 200 bps over 1 or 5 minutes; guards: >= 5 ticks, every bar in the
         window traded >= Rs 5 lakh, window starts >= 09:20, stock liquid that day (20-session median
         daily value >= Rs 50 cr), weekend mock sessions dropped, D > 0. Same-sign crossings < 10 min
         apart form one episode; onset = its first crossing. W=1 onset = 'jump', W=5 = 'build-up'.
Trade  : fade. Entry at the OPEN of bar onset+2. Target start + 0.3 r (limit, fills on touch).
         Stop k x |r| beyond entry, filled at max(stop, bar open) + SLIP bps. Stop first if both in
         one bar. Time stop after T minutes (exit at that bar's close). Otherwise exit at the 15:15
         bar's open. Gross bps; costs applied in evaluation. No entry after 15:00.
Features (point-in-time): size_D = |r|/D; band = daily Bollinger %B (20 prior closes, 2 sd) of the
         start price in the spike's direction; nifty_dir_bps = NIFTY move over the spike window in
         the spike's direction; first_of_day; jump.

  python spikes_v2.py core|holdout   -> out/v2_<universe>.parquet
"""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from detect_ohlcv import FIRST, MIN_BAR_VALUE, TICKS, episodes, prepare
from load_history import load_symbol
from spikes_ohlcv import LIVE_SATURDAYS, MIN_DAY_VALUE, OUT
from tickfeat import DATA, DAYS

MIN_R = 0.02
SLIP = 5e-4
KS = (0.25, 0.35, 0.5, 0.75, 1.0, np.inf)
TS = (15, 30, 60, None)
EXIT_MOD = 15 * 60 + 15
LAST_ENTRY = 15 * 60


def _weekdays(raw):
    wd = pd.to_datetime(raw.day).dt.dayofweek
    return raw[(wd < 5) | raw.day.isin(LIVE_SATURDAYS)]


def one(args):
    sym, tick = args
    try:
        raw = load_symbol(sym)
    except Exception:  # noqa: BLE001
        return pd.DataFrame()
    if raw.empty:
        return pd.DataFrame()
    p = prepare(_weekdays(raw))
    nifty = prepare(_weekdays(load_symbol("NIFTY_INDEX"))).set_index(["day", "mod"]).lc
    nifty = nifty[~nifty.index.duplicated(keep="last")]
    daily = p.groupby("day").agg(H=("h", "max"), L=("l", "min"), value=("value", "sum"), close=("c", "last"))
    D = np.log(daily.H / daily.L).shift(1).rolling(21, min_periods=15).median().rename("D")
    elig = (daily.value.shift(1).rolling(20, min_periods=10).median() >= MIN_DAY_VALUE).rename("eligible")
    mu, sd = daily.close.shift(1).rolling(20).mean(), daily.close.shift(1).rolling(20).std()
    p = p.merge(D, left_on="day", right_index=True, how="left").merge(elig, left_on="day", right_index=True, how="left")
    xs = []
    for W in (1, 5):
        ok = (p.day.to_numpy() == p.day.shift(W).to_numpy()) & ((p["mod"] - p["mod"].shift(W)) == W).to_numpy()
        r = (p.lc - p.lc.shift(W)).where(ok)
        base = (((p.c - p.c.shift(W)).abs() >= TICKS * tick - 1e-9) & (p.value.rolling(W, min_periods=W).min() >= MIN_BAR_VALUE)
                & (p["mod"] - W >= FIRST) & p.eligible.fillna(False).astype(bool) & (p.D > 0) & (r.abs() >= MIN_R))
        xs.append(pd.DataFrame({"symbol": p.symbol, "day": p.day, "mod": p["mod"], "r": r, "L": r / p.D, "sig": p.D,
                                "W": W, "row": p.index})[base])
    c = pd.concat(xs).sort_values(["symbol", "day", "mod", "W"]).reset_index(drop=True)
    if c.empty:
        return pd.DataFrame()
    e = episodes(c)
    piv = lambda col: p.pivot_table(index="day", columns="mod", values=col)
    C = piv("c").ffill(axis=1).bfill(axis=1)
    O, H, L = (np.log(piv(k).reindex_like(C).fillna(C)).to_numpy() for k in ("o", "h", "l"))
    days, mods = C.index.to_numpy(), C.columns.to_numpy()
    C = np.log(C.to_numpy())
    row = {d: i for i, d in enumerate(days)}
    col = {m: i for i, m in enumerate(mods)}
    xcol = int(np.searchsorted(mods, EXIT_MOD))
    e["first_of_day"] = ~e.duplicated(["day"])
    e["n_spikes_day"] = e.groupby("day").day.transform("size")
    out = []
    for ev in e.itertuples():
        d, t, t0 = row[ev.day], col.get(ev.onset_mod), col.get(ev.start_mod)
        if t is None or t0 is None or t + 2 >= xcol or mods[t + 2] > LAST_ENTRY:
            continue
        s, a = np.sign(ev.r), abs(ev.r)
        b = (np.exp(C[d, t0]) - (mu[ev.day] - 2 * sd[ev.day])) / (4 * sd[ev.day]) if sd.get(ev.day, 0) > 0 else np.nan
        n0, n1 = nifty.get((ev.day, ev.start_mod)), nifty.get((ev.day, ev.onset_mod))
        rec = {"symbol": sym, "day": ev.day, "onset_mod": ev.onset_mod, "W": ev.W, "jump": ev.W == 1,
               "r_bps": 1e4 * ev.r, "D_bps": 1e4 * ev.sig, "size_D": a / ev.sig,
               "band": b if s > 0 else 1 - b, "first_of_day": ev.first_of_day, "n_spikes_day": ev.n_spikes_day,
               "nifty_dir_bps": 1e4 * s * (n1 - n0) if n0 is not None and n1 is not None else np.nan}
        te = t + 2
        ent = O[d, te]
        dist = -s * ((C[d, t0] + 0.3 * ev.r) - ent)
        rec["dist_bps"] = 1e4 * dist
        if not dist > 0:
            rec["skipped_reverted"] = True
            out.append(rec)
            continue
        rec["skipped_reverted"] = False
        fav = -s * ((L if s > 0 else H)[d, te:xcol] - ent)
        adv = s * ((H if s > 0 else L)[d, te:xcol] - ent)
        opn = s * (O[d, te:xcol] - ent)
        cls = -s * (C[d, te:xcol] - ent)
        eod = -s * (O[d, xcol] - ent) if xcol < len(mods) else cls[-1]
        n = len(fav)
        ht = np.flatnonzero(fav >= dist)
        it = ht[0] if len(ht) else n
        for k in KS:
            hs = np.flatnonzero(adv >= k * a) if np.isfinite(k) else np.array([], int)
            i_s = hs[0] if len(hs) else n
            for T in TS:
                h = min(n, T) if T else n
                if i_s < h and i_s <= it:
                    pnl, ex = -(max(k * a, opn[i_s]) + SLIP), "stop"
                elif it < h:
                    pnl, ex = dist, "target"
                else:
                    pnl, ex = (cls[h - 1] if T and h < n else eod), "time" if T and h < n else "eod"
                tag = f"k{k:g}_t{T or 'eod'}"
                rec[f"pnl_{tag}"], rec[f"exit_{tag}"] = 1e4 * pnl, ex
        out.append(rec)
    return pd.DataFrame(out)


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "core"
    u = pd.read_csv(DATA / DAYS[0] / "universe.csv")
    tick = dict(zip(u[u.role == "SPOT"].tradingsymbol, u[u.role == "SPOT"].tick_size))
    uni = pd.read_csv(OUT / "universe.csv")
    syms = sorted(uni[uni.keep].symbol if which == "core" else uni[~uni.keep].symbol)
    with ProcessPoolExecutor(16) as ex:
        x = pd.concat(ex.map(one, [(s, tick.get(s, 0.05)) for s in syms]), ignore_index=True)
    x.to_parquet(OUT / f"v2_{which}.parquet", index=False)
    t = x[~x.skipped_reverted.astype(bool)]
    print(f"{which}: {len(x):,} spikes ({x.symbol.nunique()} stocks), {len(t):,} tradeable; jump share {x.jump.mean():.0%}; "
          f"median |r| {x.r_bps.abs().median():.0f} bps; first-of-day {x.first_of_day.mean():.0%}")


if __name__ == "__main__":
    main()
