"""Step 1 -- identify price spikes in the SPOT universe (criteria agreed 2026-12-14).

Spike at minute-bar t over window W in {1, 5} minutes:
  r_W(t)   = ln mid(t) - ln mid(t-W)                                  (mid = last valid quote in bar)
  sigma_W  = sigma_loc(t-W+1) * sqrt(sum_{i=t-W+1..t} f(i)^2)
             sigma_loc: trailing-60-bar bipower volatility of periodicity-adjusted 1m returns,
                        strictly before the window (Lee-Mykland 2008, robust to earlier jumps)
             f(i):      intraday periodicity factor per 5-minute bucket, pooled over all stocks
                        and days (Boudt-Croux-Laurent 2011 style, bipower-based)
  L_W      = r_W / sigma_W
  spike if |L_W| >= 4 and |r_W| >= 25 bps
  filters  spread at t and at t-W <= 3x stock-day median spread; >= 3 valid quotes in bars t and t-W;
           window starts >= 09:20 and ends <= 15:25 IST
  VWAP     window VWAP vs preceding equal-length window VWAP moves the same way, by >= 50% of |r_W|
Episodes: crossings of either window on the same stock < 10 minutes apart merge; onset = first.
Labels:   direction; idiosyncratic if |(r - beta*r_nifty)/sigma| >= 4 else market;
          sustained if >= 50% of the move is still there 10 bars after onset else transient.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).parent / "out"
DATA = Path("/home/qa/data")
NIFTY = 256265
K, FLOOR_BPS, SPREAD_MULT, MIN_QUOTES, VWAP_FRAC = 4.0, 25.0, 3.0, 3, 0.5
FIRST_START, LAST_END = 9 * 60 + 20, 15 * 60 + 25  # window start / end, minute of day
MERGE_GAP, SUSTAIN_H, BV_WIN, BV_MIN = 10, 10, 60, 20
MU1 = np.sqrt(2 / np.pi)  # E|Z|; bipower variance = mean(|r_i||r_{i-1}|) / MU1**2


def load_grid() -> pd.DataFrame:
    b = pd.read_parquet(OUT / "bars_1m.parquet")
    mods = np.arange(9 * 60 + 15, 15 * 60 + 30)
    idx = pd.MultiIndex.from_product([sorted(b.token.unique()), sorted(b.day.unique()), mods],
                                     names=["token", "day", "mod"])
    g = b.set_index(["token", "day", "mod"]).reindex(idx)
    g["n_quotes"] = g["n_quotes"].fillna(0)
    # carry state forward within a day only (no backfill: 2026-12-08 starts at 09:42)
    for c in ["mid", "spread_bps", "cum_vol", "cum_turn", "ltp"]:
        g[c] = g.groupby(level=["token", "day"])[c].ffill()
    return g.reset_index()


def main() -> None:
    g = load_grid()
    g["lm"] = np.log(g["mid"])
    grp = g.groupby(["token", "day"])
    g["r1"] = grp["lm"].diff()
    nifty = g[g.token == NIFTY].set_index(["day", "mod"])["ltp"]
    g = g[g.token != NIFTY].copy()
    g["rn1"] = np.log(nifty).groupby(level="day").diff().reindex(
        pd.MultiIndex.from_arrays([g.day, g["mod"]])).to_numpy()

    grp = g.groupby(["token", "day"])
    # stock-day scale (bipower), only to pool returns for the periodicity factor
    prod = (g["r1"].abs() * grp["r1"].shift().abs())
    g["s_sd"] = np.sqrt(prod.groupby([g.token, g.day]).transform("mean") / MU1**2)
    u = g["r1"] / g["s_sd"]
    g["bucket"] = (g["mod"] - (9 * 60 + 15)) // 5
    up = (u.abs() * u.groupby([g.token, g.day]).shift().abs())
    fb = np.sqrt(up.groupby(g["bucket"]).mean() / MU1**2)
    fb = fb / np.sqrt((fb**2).mean())
    g["f"] = g["bucket"].map(fb)

    # trailing bipower vol of adjusted returns, across days per stock, no overnight products
    g = g.sort_values(["token", "day", "mod"])
    ra = g["r1"] / g["f"]
    pa = ra.abs() * ra.groupby([g.token, g.day]).shift().abs()
    roll = pa.groupby(g.token).transform(
        lambda s: s.rolling(BV_WIN, min_periods=BV_MIN).mean().shift())
    g["sig_loc"] = np.sqrt(roll / MU1**2)
    # first ~20 bars of the first day have no history: fall back to that stock-day scale
    # (a labelling convenience, not a predictor -- noted in the README)
    g["sig_loc"] = g["sig_loc"].fillna(g["s_sd"])

    # market beta per stock from all 1m returns (labelling only)
    ok = g["r1"].notna() & g["rn1"].notna()
    cov = (g.loc[ok, "r1"] * g.loc[ok, "rn1"]).groupby(g.loc[ok, "token"]).mean()
    var = (g.loc[ok, "rn1"] ** 2).groupby(g.loc[ok, "token"]).mean()
    g["beta"] = g["token"].map(cov / var)

    g["med_spread"] = g.groupby(["token", "day"])["spread_bps"].transform("median")
    grp = g.groupby(["token", "day"])
    rows = []
    for W in (1, 5):
        lmW = grp["lm"].shift(W)
        r = g["lm"] - lmW
        f2 = (g["f"] ** 2).groupby([g.token, g.day]).transform(
            lambda s: s.rolling(W, min_periods=W).sum())
        sig = grp["sig_loc"].shift(W - 1) * np.sqrt(f2)
        sig = sig.where(sig > 0)  # zero local vol (no mid change for 60 bars) -> undefined, not inf
        L = r / sig
        rnW = (g["rn1"].groupby([g.token, g.day]).transform(lambda s: s.rolling(W, min_periods=W).sum()))
        Lidio = (r - g["beta"] * rnW) / sig
        cv, ct = g["cum_vol"], g["cum_turn"]
        cv1, ct1, cv2, ct2 = grp["cum_vol"].shift(W), grp["cum_turn"].shift(W), grp["cum_vol"].shift(2 * W), grp["cum_turn"].shift(2 * W)
        dv_now, dv_prev = cv - cv1, cv1 - cv2
        vw_now = (ct - ct1) / dv_now.where(dv_now > 0)
        vw_prev = (ct1 - ct2) / dv_prev.where(dv_prev > 0)
        vwap_move = np.log(vw_now / vw_prev)
        lm_fwd = grp["lm"].shift(-SUSTAIN_H)
        retained = (lm_fwd - lmW) / r
        sp_start = grp["spread_bps"].shift(W)
        # the start mid must be live too: a one-sided book (e.g. circuit freeze) leaves the last
        # two-sided mid stale for minutes, and the "return" then spans the whole freeze
        nq_start = grp["n_quotes"].shift(W)
        d = pd.DataFrame({
            "token": g.token, "day": g.day, "mod": g["mod"], "W": W, "r_bps": r * 1e4, "L": L,
            "L_idio": Lidio, "sigma_bps": sig * 1e4, "vwap_move_bps": vwap_move * 1e4,
            "retained": retained, "spread_bps": g["spread_bps"], "spread_start_bps": sp_start,
            "med_spread": g["med_spread"], "n_quotes": g["n_quotes"], "n_quotes_start": nq_start, "beta": g["beta"],
            "vol_window": dv_now, "vol_prev_window": dv_prev,
        })
        # funnel counters on the in-session window population
        sess = ((d["mod"] - W) >= FIRST_START) & (d["mod"] <= LAST_END - 1) & d["L"].notna()
        c_stat = sess & (d.L.abs() >= K)
        c_floor = c_stat & (d.r_bps.abs() >= FLOOR_BPS)
        c_clean = c_floor & (d.spread_bps <= SPREAD_MULT * d.med_spread) & \
            (d.spread_start_bps <= SPREAD_MULT * d.med_spread) & (d.n_quotes >= MIN_QUOTES) & \
            (d.n_quotes_start >= MIN_QUOTES)
        c_vwap = c_clean & (np.sign(d.vwap_move_bps) == np.sign(d.r_bps)) & \
            (d.vwap_move_bps.abs() >= VWAP_FRAC * d.r_bps.abs())
        print(f"W={W}m bars={sess.sum():,} |L|>=4: {c_stat.sum():,} (+floor) {c_floor.sum():,} "
              f"(+clean) {c_clean.sum():,} (+vwap) {c_vwap.sum():,}  "
              f"P(|L|>=4)={c_stat.sum() / sess.sum():.4%}")
        d["stage"] = np.select([c_vwap, c_clean, c_floor], ["confirmed", "no_vwap", "unclean"], "")
        rows.append(d[c_floor])
        if W == 1:
            sL = d.loc[sess, "L"].dropna()
            print(f"  calibration W=1: sd(L)={sL.std():.2f} median|L|={sL.abs().median():.2f} "
                  f"(N(0,1): 1.00 / 0.67)  P(|L|>=3)={(sL.abs() >= 3).mean():.3%}")
    cand = pd.concat(rows, ignore_index=True)
    cand.to_csv(OUT / "spike_candidates.csv", index=False)

    s = cand[cand.stage == "confirmed"].sort_values(["token", "day", "mod", "W"])
    # episodes: merge crossings < MERGE_GAP minutes apart per stock-day; keep first crossing
    new_ep = (s.groupby(["token", "day"])["mod"].diff().isna()) | (s.groupby(["token", "day"])["mod"].diff() >= MERGE_GAP)
    # diff is vs previous crossing (chain merge); onset is the first crossing of each chain
    s["episode"] = new_ep.cumsum()
    agg = s.groupby("episode").agg(
        token=("token", "first"), day=("day", "first"), onset_mod=("mod", "first"),
        W=("W", "first"), r_bps=("r_bps", "first"), L=("L", "first"), L_idio=("L_idio", "first"),
        vwap_move_bps=("vwap_move_bps", "first"), retained=("retained", "first"),
        n_crossings=("mod", "size"), last_mod=("mod", "last"), max_absL=("L", lambda x: x.abs().max()))
    u = pd.read_csv(DATA / "2026-12-07" / "universe.csv").set_index("instrument_token")["tradingsymbol"]
    agg.insert(0, "symbol", agg.token.map(u))
    agg["onset"] = agg.onset_mod.map(lambda m: f"{m // 60:02d}:{m % 60:02d}")
    agg["direction"] = np.where(agg.r_bps > 0, "up", "down")
    agg["scope"] = np.where(agg.L_idio.abs() >= K, "idiosyncratic", "market")
    agg["persistence"] = np.select([agg.retained >= 0.5, agg.retained < 0.5], ["sustained", "transient"], "n/a")
    agg.to_csv(OUT / "spikes.csv", index=False)
    summarize(agg, g)


def summarize(e: pd.DataFrame, g: pd.DataFrame) -> None:
    print(f"\nEPISODES {len(e)} across {e.symbol.nunique()} of {g.token.nunique()} stocks")
    print(e.groupby("day").size().to_string())
    for c in ["W", "direction", "scope", "persistence"]:
        print(e[c].value_counts().to_string())
    print("by hour:", e.onset_mod.floordiv(60).value_counts().sort_index().to_dict())
    print("|r| bps quantiles:", e.r_bps.abs().quantile([.1, .5, .9, .99]).round(0).to_dict())
    print("top stocks:", e.symbol.value_counts().head(12).to_dict())
    print("episodes per minute-of-day clusters (same day+minute, >=5 stocks):",
          (e.groupby(["day", "onset_mod"]).size() >= 5).sum())


if __name__ == "__main__":
    main()
