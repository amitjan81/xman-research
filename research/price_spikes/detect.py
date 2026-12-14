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
Episodes: all crossings past |L| and floor, same stock, same sign, < 10 minutes apart merge;
          onset = first crossing; kept if any crossing is confirmed (clean + VWAP).
Labels:   direction; idiosyncratic if |(r - beta*r_nifty)/sigma| >= 4 else market (agreed rule),
          plus scope_share = market if beta*r_nifty explains >= 50% of the move;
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
# A bar's mid is its last quote (~hh:mm:59), so a window whose start bar is 09:19 begins at
# ~09:20:00, and one whose end bar is 15:24 ends at ~15:25:00.
FIRST_START_BAR, LAST_END_BAR = 9 * 60 + 19, 15 * 60 + 24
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
    bpp = ra.abs() * ra.groupby([g.token, g.day]).shift().abs()
    roll = bpp.groupby(g.token).transform(
        lambda s: s.rolling(BV_WIN, min_periods=BV_MIN).mean().shift())
    g["sig_loc"] = np.sqrt(roll / MU1**2)
    # Bars of the first day before BV_MIN products exist have no history: fall back to that
    # stock-day's full-day scale (look-ahead, labelling only -- see README). s_sd is a raw-return
    # scale; it stands in for the adjusted one because f is normalised to RMS 1. The fill is
    # confined to the first day's opening hour so it can never silently cover a later gap.
    first_day = sorted(g.day.unique())[0]
    opening = (g.day == first_day) & (g["mod"] < 9 * 60 + 15 + BV_WIN + 1)
    g.loc[opening, "sig_loc"] = g.loc[opening, "sig_loc"].fillna(g.loc[opening, "s_sd"])
    gap = g["sig_loc"].isna() & g["r1"].notna() & (g["mod"] - 1 >= FIRST_START_BAR)
    print(f"bars with undefined local vol outside the opening fill: {gap.sum()}")

    # Market beta per stock (labelling only) on non-overlapping 5-minute returns: 1-minute
    # stock mids vs index LTPs are asynchronous and attenuate beta (Epps effect).
    on5 = ((g["mod"] - (9 * 60 + 15)) % 5 == 0)
    g5 = g[on5].copy()
    g5["r5"] = g5.groupby(["token", "day"])["lm"].diff()
    n5 = np.log(nifty[nifty.index.get_level_values("mod") % 5 == (9 * 60 + 15) % 5])
    g5["rn5"] = n5.groupby(level="day").diff().reindex(
        pd.MultiIndex.from_arrays([g5.day, g5["mod"]])).to_numpy()
    g5 = g5.dropna(subset=["r5", "rn5"])
    beta = g5.groupby("token")[["r5", "rn5"]].apply(lambda x: np.cov(x.r5, x.rn5)[0, 1] / x.rn5.var())
    g["beta"] = g["token"].map(beta)
    print(f"beta (5m) median {beta.median():.2f} range {beta.min():.2f}..{beta.max():.2f}")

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
        mkt_share = g["beta"] * rnW / r  # signed share of the move explained by beta * NIFTY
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
            "L_idio": Lidio, "market_share": mkt_share, "sigma_bps": sig * 1e4, "vwap_move_bps": vwap_move * 1e4,
            "retained": retained, "spread_bps": g["spread_bps"], "spread_start_bps": sp_start,
            "med_spread": g["med_spread"], "n_quotes": g["n_quotes"], "n_quotes_start": nq_start, "beta": g["beta"],
            "vol_window": dv_now, "vol_prev_window": dv_prev,
        })
        # funnel counters on the in-session window population
        sess = ((d["mod"] - W) >= FIRST_START_BAR) & (d["mod"] <= LAST_END_BAR) & d["L"].notna()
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

    # Episodes are built from every crossing past |L| and the floor -- not only confirmed ones --
    # so the onset is the first crossing even when that crossing failed the clean/VWAP filter.
    # A new episode starts on a gap >= MERGE_GAP bars or a change of sign (a spike and its
    # reversal are two episodes). Same-minute W=1 and W=5 crossings sort W=1 first.
    s = cand.sort_values(["token", "day", "mod", "W"]).copy()
    s["sign"] = np.sign(s.r_bps)
    key = s.groupby(["token", "day"])
    gap = key["mod"].diff()
    s["episode"] = (gap.isna() | (gap >= MERGE_GAP) | (s["sign"] != key["sign"].shift())).cumsum()
    s["is_conf"] = s.stage == "confirmed"
    s["absL"] = s.L.abs()
    ep = s.groupby("episode")
    agg = ep.agg(
        token=("token", "first"), day=("day", "first"), onset_mod=("mod", "first"),
        W=("W", "first"), r_bps=("r_bps", "first"), L=("L", "first"), L_idio=("L_idio", "first"),
        market_share=("market_share", "first"), retained=("retained", "first"),
        first_stage=("stage", "first"), n_crossings=("mod", "size"), last_mod=("mod", "last"),
        max_absL=("absL", "max"), confirmed=("is_conf", "any"))
    conf = s[s.is_conf].groupby("episode").agg(
        first_confirmed_mod=("mod", "first"), vwap_move_bps=("vwap_move_bps", "first"))
    agg = agg.join(conf)
    agg = agg[agg.confirmed].drop(columns="confirmed")
    # onset_mod is the end bar of the first crossing window: the move started after the close of
    # bar start_mod and is observable at the end of bar onset_mod (known_mod = onset_mod + 1, at
    # hh:mm:00). Step-2 predictors may use data only up to the end of bar start_mod.
    agg.insert(4, "start_mod", agg.onset_mod - agg.W)
    agg.insert(5, "known_mod", agg.onset_mod + 1)
    u = pd.read_csv(DATA / "2026-12-07" / "universe.csv").set_index("instrument_token")["tradingsymbol"]
    agg.insert(0, "symbol", agg.token.map(u))
    hhmm = lambda m: f"{m // 60:02d}:{m % 60:02d}"  # noqa: E731
    agg["move_start"] = (agg.start_mod + 1).map(hhmm)  # first minute of the move
    agg["onset"] = agg.onset_mod.map(hhmm)
    agg["direction"] = np.where(agg.r_bps > 0, "up", "down")
    agg["scope"] = np.where(agg.L_idio.abs() >= K, "idiosyncratic", "market")  # agreed rule
    agg["scope_share"] = np.where(agg.market_share >= 0.5, "market", "idiosyncratic")
    agg["persistence"] = np.select([agg.retained >= 0.5, agg.retained < 0.5], ["sustained", "transient"], "n/a")
    # reversal: the previous confirmed episode on this stock-day was the other way, < MERGE_GAP ago
    agg = agg.sort_values(["token", "day", "onset_mod"])
    prev = agg.groupby(["token", "day"])
    agg["reverses_prev"] = (agg.onset_mod - prev["last_mod"].shift() < MERGE_GAP) & \
        (agg.direction != prev["direction"].shift())
    # cross-sectional cluster: other stocks with a confirmed onset within +-1 minute
    cnt = agg.groupby(["day", "onset_mod"]).size()
    agg["n_cluster"] = [sum(cnt.get((d, m + k), 0) for k in (-1, 0, 1)) - 1
                        for d, m in zip(agg.day, agg.onset_mod)]
    agg.to_csv(OUT / "spikes.csv", index=False)
    summarize(agg, g)


def summarize(e: pd.DataFrame, g: pd.DataFrame) -> None:
    print(f"\nEPISODES {len(e)} across {e.symbol.nunique()} of {g.token.nunique()} stocks")
    print(e.groupby("day").size().to_string())
    for c in ["W", "direction", "scope", "scope_share", "persistence", "first_stage", "reverses_prev"]:
        print(e[c].value_counts().to_string())
    print("by hour:", e.onset_mod.floordiv(60).value_counts().sort_index().to_dict())
    print("|r| bps quantiles:", e.r_bps.abs().quantile([.1, .5, .9, .99]).round(0).to_dict())
    print("top stocks:", e.symbol.value_counts().head(12).to_dict())
    print("episodes in a cluster (>=10 other stocks within +-1 min; baseline median 4):", (e.n_cluster >= 10).sum())
    print("onset later than first crossing (first crossing unconfirmed):",
          (e.first_confirmed_mod > e.onset_mod).sum())


if __name__ == "__main__":
    main()
