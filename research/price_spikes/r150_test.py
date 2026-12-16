"""Pre-registered R150 test (LEARNINGS.md): frozen composite spikiness score on 150-200 bps spikes.

  python r150_test.py counts   # power statement from counts only
  python r150_test.py          # full test
"""

import sys

import numpy as np
import pandas as pd
from scipy import stats

from experiment_s import nifty_map, spikes
from h3_test import daily_t, ranks, slope
from membership import is_member
from spikes_ohlcv import OUT
from spikes_v2 import EXIT_MOD, _weekdays
from detect_ohlcv import prepare
from load_history import load_symbol

SETS = {"H1": "holdout", "H3": "h3", "core": "core"}


def sample(u):
    raw = pd.read_parquet(OUT / f"v2_{u}_r150.parquet")
    x0 = raw[raw.first_of_day.astype(bool) & ~raw.entry_locked.astype(bool) & (raw.r_bps.abs() < 200)]
    x0 = x0[[is_member(s, d) for s, d in zip(x0.symbol, x0.day)]]
    seen = pd.read_parquet(OUT / f"v2_{u}.parquet", columns=["symbol", "day"]).drop_duplicates()
    overlap = x0.merge(seen, on=["symbol", "day"]).shape[0] / max(len(x0), 1)
    return x0, overlap


def tradethrough(low):
    """Descriptive: v2 fade where the target fills only if price trades 2 bps THROUGH it.
    Approximation: exit at the 15:15 open without the circuit-lock deferral."""
    out = pd.Series(np.nan, index=low.index)
    for sym, g in low.groupby("symbol"):
        p = prepare(_weekdays(load_symbol(sym))).set_index(["day", "mod"]).sort_index()
        for i, ev in g.iterrows():
            try:
                d = p.loc[ev.day]
            except KeyError:
                continue
            mods = d.index.to_numpy()
            k = np.searchsorted(mods, ev.onset_mod) + 2
            x = np.searchsorted(mods, EXIT_MOD)
            if k >= x or x >= len(mods):
                continue
            pos, ent = -np.sign(ev.r_bps), np.log(d.o.iloc[k])
            best = pos * (np.log((d.h if pos > 0 else d.l).iloc[k:x]) - ent)
            out[i] = ev.dist_bps if (1e4 * best >= ev.dist_bps + 2).any() else 1e4 * pos * (np.log(d.o.iloc[x]) - ent)
    return out


def counts():
    rk = ranks()
    for lab, u in SETS.items():
        x0, ov = sample(u)
        x0 = x0.assign(month=x0.day.str[:7]).merge(rk, on=["symbol", "month"], how="left")
        low = x0[x0.comp_rk <= 1 / 3]
        print(f"{lab}: {len(x0)} spikes / {x0.symbol.nunique()} stocks / {x0.day.nunique()} days; overlap with viewed >=200 days {ov:.0%}; "
              f"bottom tercile {len(low)} trades / {low.day.nunique()} days / {low.symbol.nunique()} stocks; "
              f"2024-26 {int((x0.day >= '2024').sum())}")


def main():
    nifty, rk = nifty_map(), ranks()
    parts = []
    for lab, u in SETS.items():
        x0, ov = sample(u)
        z = spikes(f"{u}_r150", nifty)
        z = z[z.r_bps.abs() < 200].merge(rk, on=["symbol", "month"], how="left")
        z["set"] = lab
        print(f"{lab}: {len(z)} spikes / {z.symbol.nunique()} stocks; dropped next-day exit {len(x0) - len(z)}; overlap {ov:.0%}; mean y_rel {z.y_rel.mean():.3f}")
        parts.append(z)
    allz = pd.concat(parts, ignore_index=True)
    p = allz[allz.set.isin(["H1", "H3"])]
    b, t, n, k = slope(p, "comp_rk")
    print(f"\nH-A composite slope (H1+H3) {b:.3f}, t {t:.2f}, one-sided p {stats.norm.sf(t):.4f} -> {'PASS' if t >= 2 else 'FAIL'}")
    b2, t2, *_ = slope(p, "comp_rk", extra_band=True)
    print(f"  + band<=0 dummy: {b2:.3f} (t {t2:.2f})")
    for lab, z in (("H1", p[p.set == "H1"]), ("H3", p[p.set == "H3"]), ("core (descr.)", allz[allz.set == "core"]),
                   ("2024-26", p[p.y >= 2024]), ("up", p[p.dir > 0]), ("down", p[p.dir < 0])):
        bb, tt, nn, kk = slope(z, "comp_rk")
        print(f"  {lab}: n {nn}, stocks {kk}, slope {bb:.3f}, t {tt:.2f}")
    terc = pd.cut(p.comp_rk, [0, 1 / 3, 2 / 3, 1])
    print("  terciles n", p.groupby(terc, observed=True).size().tolist(), "mean y_rel", p.groupby(terc, observed=True).y_rel.mean().round(3).tolist())
    for lab, z in (("H1+H3", p), ("H1", p[p.set == "H1"]), ("H3", p[p.set == "H3"]), ("core", allz[allz.set == "core"]),
                   ("H1+H3 2024-26", p[p.y >= 2024])):
        low = z[z.comp_rk <= 1 / 3].copy()
        low["mn"] = -low.y_bps
        print(f"  [{lab}] bottom tercile: {len(low)} trades, {low.symbol.nunique()} stocks")
        for name, col, cost in (("v2 fade @8", "pnl_kinf_teod", 8.0), ("v2 fade @12", "pnl_kinf_teod", 12.0), ("v2 fade @15", "pnl_kinf_teod", 15.0),
                                ("mkt-neutral @14", "mn", 14.0)):
            q = low.dropna(subset=[col])
            m, tt, nn, nd = daily_t(q, col, cost)
            line = f"  {lab} {name}: trades {nn}, days {nd}, net {m:.1f} bps/day, t {tt:.2f}"
            if lab == "H1+H3" and name == "v2 fade @12":
                d = (q[col] - cost).groupby(q.day).mean()
                ex20 = d[~d.index.str.startswith("2020")].mean()
                wk = pd.to_datetime(d.index).to_period("W")
                bw = d.groupby(wk).sum().idxmax()
                exbw = d[wk != bw].mean()
                ok = tt >= 2 and ex20 > 0 and exbw > 0
                line = "  H-B " + line.strip() + f"; ex-2020 {ex20:.1f}; ex-best-week ({bw}) {exbw:.1f} -> {'PASS' if ok else 'FAIL'}"
            print(line)
    low = p[p.comp_rk <= 1 / 3].copy()
    low["tt"] = tradethrough(low)
    m, tt, nn, nd = daily_t(low.dropna(subset=["tt"]), "tt", 12.0)
    print(f"  H1+H3 v2 fade, 2 bps trade-through target @12 (descr.): trades {nn}, net {m:.1f} bps/day, t {tt:.2f}")
    seen = pd.concat([pd.read_parquet(OUT / f"v2_{u}.parquet", columns=["symbol", "day"]) for u in ("holdout", "h3")]).drop_duplicates()
    no = low.merge(seen, on=["symbol", "day"], how="left", indicator=True)
    no = no[no._merge == "left_only"]
    m, tt, nn, nd = daily_t(no.dropna(subset=["pnl_kinf_teod"]), "pnl_kinf_teod", 12.0)
    print(f"  H1+H3 non-overlap days only (descr., future-conditioned): trades {nn}, net {m:.1f} bps/day, t {tt:.2f}")
    allz.to_parquet(OUT / "r150_test.parquet", index=False)


if __name__ == "__main__":
    counts() if sys.argv[1:] == ["counts"] else main()
