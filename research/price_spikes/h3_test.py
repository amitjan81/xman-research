"""Pre-registered H3 test (LEARNINGS.md): composite spikiness score vs post-spike retracement on H3,
plus descriptive trade tests and the tick_bps x direction side test on H1.

  python h3_test.py
"""

import numpy as np
import pandas as pd
from scipy import stats

from experiment_s import design, nifty_map, ols_2way, spikes
from membership import is_member
from spikes_ohlcv import OUT
from tickfeat import DATA, DAYS

TR = ["D", "beta", "spikefreq", "tick_bps"]


def ranks():
    u = pd.read_csv(DATA / DAYS[0] / "universe.csv")
    tick = dict(zip(u[u.role == "SPOT"].tradingsymbol, u[u.role == "SPOT"].tick_size))
    t = pd.concat([pd.read_parquet(OUT / f"traits_{k}.parquet") for k in ("core", "holdout", "h3")], ignore_index=True)
    t["tick_bps"] = 1e4 * t.symbol.map(tick).fillna(0.05) / t.price
    t["month"] = t.day.str[:7]
    m = t.groupby(["symbol", "month"])[TR].mean().reset_index().sort_values(["symbol", "month"])
    m["member"] = [is_member(s, mo + "-15") for s, mo in zip(m.symbol, m.month)]
    m[TR] = m.groupby("symbol")[TR].shift(1)
    m = m[m.member]
    for c in TR:
        m[c + "_rk"] = m.groupby("month")[c].rank(pct=True)
    m["comp_rk"] = m[["spikefreq_rk", "beta_rk", "D_rk"]].mean(axis=1)
    return m[["symbol", "month", "comp_rk"] + [c + "_rk" for c in TR]]


def slope(z, col, extra_band=False):
    z = z.dropna(subset=[col])
    X = design(z, z[col].to_numpy() - 0.5)
    if extra_band:
        X = np.column_stack([X, (z.band <= 0).to_numpy().astype(float)])
    b, se = ols_2way(X, z.y_rel.to_numpy(), z.symbol.to_numpy(), z.wk.to_numpy())
    return b[0], b[0] / se[0], len(z), z.symbol.nunique()


def daily_t(z, col, cost):
    d = (z[col] - cost).groupby(z.day).mean()
    w = pd.to_datetime(d.index).to_period("W")
    se = np.sqrt((((d - d.mean()).groupby(w).sum()) ** 2).sum()) / len(d)
    return d.mean(), d.mean() / se, len(z), len(d)


def main():
    nifty = nifty_map()
    rk = ranks()
    raw = pd.read_parquet(OUT / "v2_h3.parquet")
    x0 = raw[raw.first_of_day.astype(bool) & ~raw.entry_locked.astype(bool)]
    x0 = x0[[is_member(s, d) for s, d in zip(x0.symbol, x0.day)]]
    dropped = (x0["xmod_c_kinf_teod_g0"] >= 9999).sum()
    h3 = spikes("h3", nifty).merge(rk, on=["symbol", "month"], how="left")
    print(f"H3: {len(h3)} spikes / {h3.symbol.nunique()} stocks / {h3.day.nunique()} days; dropped for next-day exit: {dropped}; "
          f"mean y_rel {h3.y_rel.mean():.3f}")
    b, t, n, k = slope(h3, "comp_rk")
    print(f"\nPRIMARY composite slope {b:.3f}, t {t:.2f} (one-sided p {stats.norm.sf(t):.4f}) -> {'PASS' if t >= 2 else 'FAIL'}")
    b2, t2, *_ = slope(h3, "comp_rk", extra_band=True)
    print(f"  robustness (+ band<=0 dummy): slope {b2:.3f}, t {t2:.2f}")
    b3, t3, *_ = slope(h3, "spikefreq_rk")
    print(f"  secondary spikefreq slope {b3:.3f}, t {t3:.2f}")
    terc = pd.cut(h3.comp_rk, [0, 1 / 3, 2 / 3, 1])
    print("  composite terciles (display): n", h3.groupby(terc, observed=True).size().tolist(),
          "mean y_rel", h3.groupby(terc, observed=True).y_rel.mean().round(3).tolist())
    for lab, z in (("2018-23", h3[h3.y <= 2023]), ("2024-26", h3[h3.y >= 2024]), ("up", h3[h3.dir > 0]), ("down", h3[h3.dir < 0])):
        if len(z) > 50:
            bb, tt, nn, kk = slope(z, "comp_rk")
            print(f"  {lab}: n {nn}, slope {bb:.3f}, t {tt:.2f}")
    low = h3[h3.comp_rk <= 1 / 3].copy()
    low["mn_fade"] = -low.y_bps  # market-neutral fade, entry -> 15:15, no target
    low["v2_fade"] = low["pnl_kinf_teod"]
    for lab, col, cost in (("market-neutral fade @14", "mn_fade", 14.0), ("v2 fade @12", "v2_fade", 12.0)):
        z = low.dropna(subset=[col])
        m, tt, n, nd = daily_t(z, col, cost)
        print(f"  trade (descriptive) {lab}: trades {n}, days {nd}, daily-portfolio net {m:.1f} bps, t {tt:.2f}; per-trade SD {z[col].std():.0f}")
    # side test on H1: tick_bps x direction
    h1 = spikes("holdout", nifty).merge(rk, on=["symbol", "month"], how="left").dropna(subset=["tick_bps_rk"])
    X = design(h1, (h1.tick_bps_rk.to_numpy() - 0.5) * h1.dir.to_numpy())
    X = np.column_stack([h1.tick_bps_rk.to_numpy() - 0.5, X])
    bb, se = ols_2way(X, h1.y_rel.to_numpy(), h1.symbol.to_numpy(), h1.wk.to_numpy())
    print(f"\nSIDE TEST H1 tick_bps x direction: {bb[1]:.3f}, t {bb[1] / se[1]:.2f} -> {'PASS' if bb[1] / se[1] >= 2 else 'FAIL'}")
    h3.to_parquet(OUT / "h3_test.parquet", index=False)


if __name__ == "__main__":
    main()
