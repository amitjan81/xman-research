"""Step 1 (v2) -- identify high-confidence price spikes in a liquid-stock universe.

Universe (owner-agreed 2026-12-14): SPOT stocks ranked by median daily traded value over the
full-session days (2026-12-08 excluded: no open); keep the top 100 that also have >= Rs 50 cr
traded on every one of those days, tick <= 2 bps of price, median spread <= 5 bps.

Spike at minute-bar t over window W in {1, 5}:
  r_W      = ln mid(t) - ln mid(t-W)                     (mid = last valid quote in bar)
  sigma_W  = sigma_loc(t-W+1) * sqrt(sum_{t-W+1..t} f^2)   (trailing-60-bar bipower vol of
             periodicity-adjusted 1m returns, strictly pre-window; f per 5-min bucket)
  L_W      = r_W / sigma_W
Crossing:  |L| >= K (=5; Lee-Mykland 1% family-wise critical is ~4.35 in these units) and
           |r| >= max(25 bps, 10 x stock-day median spread, 5 ticks)
Checks (all must pass for a confirmed crossing):
  quotes    >= 3 valid quotes in start and end bars
  book      spread start <= 3x, end <= 2x stock-day median; end 5-level depth >= 25% of median
  path      W=5 only: |r| / sum |r_1m| over the window >= 0.6 (a directed move, not a wander)
  vwap      window VWAP vs preceding window VWAP: same sign, >= 50% of |r|
  ltp       last-traded-price move over the window: same sign, >= 50% of |r|
  volume    window volume >= 2x normal (leave-one-day-out median for the stock, 15-min bucket)
  future    near-month future mid over the same window: same sign, >= 50% of |r|
Episodes: all crossings, same stock, same sign, < 10 bars apart; onset = first crossing;
          kept if any crossing is confirmed.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).parent / "out"
DATA = Path("/home/qa/data")
NIFTY = 256265
K = 5.0
FLOOR_BPS, FLOOR_SPREADS, FLOOR_TICKS = 25.0, 10.0, 5.0
START_SPREAD_MULT, END_SPREAD_MULT, DEPTH_FRAC, MIN_QUOTES = 3.0, 2.0, 0.25, 3
PATH_EFF, CONFIRM_FRAC, VOL_MULT = 0.6, 0.5, 2.0
TOP_N, MIN_DAY_CR, MAX_TICK_BPS, MAX_SPREAD_BPS = 100, 50.0, 2.0, 5.0
# A bar's mid is its last quote (~hh:mm:59): start bar 09:19 -> window from ~09:20:00,
# end bar 15:24 -> window to ~15:25:00.
FIRST_START_BAR, LAST_END_BAR = 9 * 60 + 19, 15 * 60 + 24
MERGE_GAP, SUSTAIN_H, BV_WIN, BV_MIN = 10, 10, 60, 20
MU1 = np.sqrt(2 / np.pi)  # E|Z|; bipower variance = mean(|r_i||r_{i-1}|) / MU1**2
OPEN = 9 * 60 + 15


def lm_critical(n: int, alpha: float = 0.01) -> float:
    """Lee-Mykland (2008) family-wise critical |L| for n bars, in this file's units.

    LM standardise by sqrt(mean |r_i||r_{i-1}|) without the 1/MU1 factor, so their statistic is
    ours / MU1; their threshold beta*S_n + C_n is multiplied back by MU1 here.
    """
    a = np.sqrt(2 * np.log(n))
    c_n = a / MU1 - (np.log(np.pi) + np.log(np.log(n))) / (2 * MU1 * a)
    s_n = 1 / (MU1 * a)
    beta = -np.log(-np.log(1 - alpha))
    return MU1 * (beta * s_n + c_n)


def select_universe(b: pd.DataFrame, u: pd.DataFrame) -> pd.DataFrame:
    spot = u[u.role == "SPOT"].set_index("instrument_token")
    x = b[b.token.isin(spot.index) & (b.day != "2026-12-08")]
    d = x.groupby(["token", "day"]).agg(turn=("cum_turn", "last"), px=("ltp", "last"),
                                         spr=("spread_bps", "median"))
    s = d.groupby("token").agg(adv_cr=("turn", lambda v: np.median(v) / 1e7),
                               min_day_cr=("turn", lambda v: v.min() / 1e7),
                               px=("px", "median"), spread_bps=("spr", "median"))
    s["symbol"] = spot.tradingsymbol
    s["tick_bps"] = spot.tick_size / s.px * 1e4
    s["rank"] = s.adv_cr.rank(ascending=False).astype(int)
    s["keep"] = (s["rank"] <= TOP_N) & (s.min_day_cr >= MIN_DAY_CR) & \
        (s.tick_bps <= MAX_TICK_BPS) & (s.spread_bps <= MAX_SPREAD_BPS)
    s = s.sort_values("rank")
    s.to_csv(OUT / "universe.csv")
    dropped = s[(s["rank"] <= TOP_N) & ~s.keep]
    print(f"universe: {s.keep.sum()} stocks (top {TOP_N} by median daily value, cut-off "
          f"Rs {s.loc[s['rank'] == TOP_N, 'adv_cr'].iloc[0]:.0f} cr); dropped from top {TOP_N}: "
          f"{dropped[['symbol', 'adv_cr', 'min_day_cr', 'tick_bps', 'spread_bps']].round(1).to_dict('records')}")
    return s[s.keep]


def grid(b: pd.DataFrame, tokens) -> pd.DataFrame:
    b = b[b.token.isin(tokens)]
    mods = np.arange(OPEN, 15 * 60 + 30)
    idx = pd.MultiIndex.from_product([sorted(b.token.unique()), sorted(b.day.unique()), mods],
                                     names=["token", "day", "mod"])
    g = b.set_index(["token", "day", "mod"]).reindex(idx)
    g["n_quotes"] = g["n_quotes"].fillna(0)
    # carry state forward within a day only (no backfill: 2026-12-08 starts at 09:42)
    for c in ["mid", "spread_bps", "cum_vol", "cum_turn", "ltp", "depth5"]:
        g[c] = g.groupby(level=["token", "day"])[c].ffill()
    return g.reset_index()


def rolling_sum(s: pd.Series, keys, w: int) -> pd.Series:
    return s.groupby(keys).transform(lambda x: x.rolling(w, min_periods=w).sum())


def build_panel() -> tuple[pd.DataFrame, pd.Series]:
    """Universe stock-minute grid with returns, sigma, beta, futures mid (shared with model.py)."""
    b = pd.read_parquet(OUT / "bars_1m.parquet")
    u = pd.read_csv(DATA / "2026-12-07" / "universe.csv")
    uni = select_universe(b, u)
    sym = u.set_index("instrument_token")["tradingsymbol"]
    tick = u.set_index("instrument_token")["tick_size"]
    fut = u[u.role == "FUT1"].set_index("underlying")["instrument_token"]
    spot_to_fut = uni.symbol.map(fut)  # index: spot token
    assert spot_to_fut.notna().all(), "every universe stock must have a near-month future"

    g = grid(b, list(uni.index) + [NIFTY])
    fg = grid(b, list(spot_to_fut))
    g["lm"] = np.log(g["mid"])
    g["r1"] = g.groupby(["token", "day"])["lm"].diff()
    nifty = g[g.token == NIFTY].set_index(["day", "mod"])["ltp"]
    g = g[g.token != NIFTY].copy()
    g = g.sort_values(["token", "day", "mod"]).reset_index(drop=True)
    key = [g.token, g.day]
    g["rn1"] = np.log(nifty).groupby(level="day").diff().reindex(
        pd.MultiIndex.from_arrays([g.day, g["mod"]])).to_numpy()

    # periodicity factor f per 5-minute bucket (pooled; labelling-only look-ahead)
    prod = g["r1"].abs() * g.groupby(["token", "day"])["r1"].shift().abs()
    g["s_sd"] = np.sqrt(prod.groupby(key).transform("mean") / MU1**2)
    z = g["r1"] / g["s_sd"]
    g["bucket"] = (g["mod"] - OPEN) // 5
    zp = z.abs() * z.groupby(key).shift().abs()
    fb = np.sqrt(zp.groupby(g["bucket"]).mean() / MU1**2)
    g["f"] = g["bucket"].map(fb / np.sqrt((fb**2).mean()))

    # trailing bipower vol of adjusted returns, across days per stock, no overnight products
    ra = g["r1"] / g["f"]
    bpp = ra.abs() * ra.groupby(key).shift().abs()
    roll = bpp.groupby(g.token).transform(lambda s: s.rolling(BV_WIN, min_periods=BV_MIN).mean().shift())
    g["sig_loc"] = np.sqrt(roll / MU1**2)
    first_day = sorted(g.day.unique())[0]
    opening = (g.day == first_day) & (g["mod"] < OPEN + BV_WIN + 1)
    g.loc[opening, "sig_loc"] = g.loc[opening, "sig_loc"].fillna(g.loc[opening, "s_sd"])
    gap = g["sig_loc"].isna() & g["r1"].notna() & (g["mod"] - 1 >= FIRST_START_BAR)
    print(f"bars with undefined local vol outside the opening fill: {gap.sum()}")

    # beta on non-overlapping 5-minute returns (labelling only)
    g5 = g[(g["mod"] - OPEN) % 5 == 0].copy()
    g5["r5"] = g5.groupby(["token", "day"])["lm"].diff()
    n5 = np.log(nifty[(nifty.index.get_level_values("mod") - OPEN) % 5 == 0])
    g5["rn5"] = n5.groupby(level="day").diff().reindex(
        pd.MultiIndex.from_arrays([g5.day, g5["mod"]])).to_numpy()
    g5 = g5.dropna(subset=["r5", "rn5"])
    beta = g5.groupby("token")[["r5", "rn5"]].apply(lambda x: np.cov(x.r5, x.rn5)[0, 1] / x.rn5.var())
    g["beta"] = g["token"].map(beta)

    # stock-day medians (look-ahead, labelling only)
    g["med_spread"] = g.groupby(["token", "day"])["spread_bps"].transform("median")
    g["med_depth"] = g.groupby(["token", "day"])["depth5"].transform("median")
    g["tick_bps"] = g.token.map(tick) / g["mid"] * 1e4
    # normal 1-minute volume: leave-one-day-out median of per-day medians, per stock x 15-min bucket
    g["v1"] = g.groupby(["token", "day"])["cum_vol"].diff()
    g["b15"] = (g["mod"] - OPEN) // 15
    dm = g.groupby(["token", "b15", "day"])["v1"].median().rename("dm").reset_index()
    loo = []
    for day in sorted(g.day.unique()):
        o = dm[dm.day != day].groupby(["token", "b15"])["dm"].median().rename("vnorm").reset_index()
        o["day"] = day
        loo.append(o)
    g = g.merge(pd.concat(loo), on=["token", "day", "b15"], how="left")
    g = g.sort_values(["token", "day", "mod"]).reset_index(drop=True)
    key = [g.token, g.day]

    # futures mid aligned to the spot rows
    fg["spot"] = fg.token.map(pd.Series(spot_to_fut.index, index=spot_to_fut.values))
    fmid = fg.set_index(["spot", "day", "mod"])[["mid", "n_quotes"]]
    al = fmid.reindex(pd.MultiIndex.from_arrays([g.token, g.day, g["mod"]]))
    g["flm"] = np.log(al["mid"].to_numpy())
    g["fnq"] = al["n_quotes"].to_numpy()

    return g, sym


def main() -> None:
    g, sym = build_panel()
    key = [g.token, g.day]
    grp = g.groupby(["token", "day"])
    rows = []
    for W in (1, 5):
        lmW = grp["lm"].shift(W)
        r = g["lm"] - lmW
        sig = grp["sig_loc"].shift(W - 1) * np.sqrt(rolling_sum(g["f"] ** 2, key, W))
        sig = sig.where(sig > 0)
        L = r / sig
        rnW = rolling_sum(g["rn1"], key, W)
        cv1, ct1 = grp["cum_vol"].shift(W), grp["cum_turn"].shift(W)
        cv2, ct2 = grp["cum_vol"].shift(2 * W), grp["cum_turn"].shift(2 * W)
        dv_now, dv_prev = g["cum_vol"] - cv1, cv1 - cv2
        vwap_move = np.log(((g["cum_turn"] - ct1) / dv_now.where(dv_now > 0)) /
                           ((ct1 - ct2) / dv_prev.where(dv_prev > 0)))
        ltp_move = np.log(g["ltp"] / grp["ltp"].shift(W))
        fut_move = g["flm"] - grp["flm"].shift(W)
        path = r.abs() / rolling_sum(g["r1"].abs(), key, W)
        vol_norm = rolling_sum(g["vnorm"], key, W)
        d = pd.DataFrame({
            "token": g.token, "day": g.day, "mod": g["mod"], "W": W, "r_bps": r * 1e4, "L": L,
            "L_idio": (r - g["beta"] * rnW) / sig, "market_share": g["beta"] * rnW / r,
            "sigma_bps": sig * 1e4, "vwap_move_bps": vwap_move * 1e4, "ltp_move_bps": ltp_move * 1e4,
            "fut_move_bps": fut_move * 1e4, "path_eff": path, "vol_ratio": dv_now / vol_norm,
            "retained": (grp["lm"].shift(-SUSTAIN_H) - lmW) / r,
            "spread_bps": g["spread_bps"], "spread_start_bps": grp["spread_bps"].shift(W),
            "med_spread": g["med_spread"], "depth_ratio": g["depth5"] / g["med_depth"],
            "n_quotes": g["n_quotes"], "n_quotes_start": grp["n_quotes"].shift(W),
            "fnq": g["fnq"], "fnq_start": grp["fnq"].shift(W), "tick_bps": g["tick_bps"],
            "vol_window": dv_now,
        })
        d["floor_bps"] = np.maximum.reduce([np.full(len(d), FLOOR_BPS), FLOOR_SPREADS * d.med_spread,
                                            FLOOR_TICKS * d.tick_bps])
        sess = ((d["mod"] - W) >= FIRST_START_BAR) & (d["mod"] <= LAST_END_BAR) & d.L.notna()
        same = lambda m: (np.sign(m) == np.sign(d.r_bps)) & (m.abs() >= CONFIRM_FRAC * d.r_bps.abs())  # noqa: E731
        checks = {
            "quotes": (d.n_quotes >= MIN_QUOTES) & (d.n_quotes_start >= MIN_QUOTES),
            "book": (d.spread_start_bps <= START_SPREAD_MULT * d.med_spread) &
                    (d.spread_bps <= END_SPREAD_MULT * d.med_spread) & (d.depth_ratio >= DEPTH_FRAC),
            "path": (d.path_eff >= PATH_EFF) if W == 5 else pd.Series(True, index=d.index),
            "vwap": same(d.vwap_move_bps),
            "ltp": same(d.ltp_move_bps),
            "volume": d.vol_ratio >= VOL_MULT,
            "future": (d.fnq >= 1) & (d.fnq_start >= 1) & same(d.fut_move_bps),
        }
        stat = sess & (d.L.abs() >= K)
        cross = stat & (d.r_bps.abs() >= d.floor_bps)
        line, m = [f"W={W}m bars={sess.sum():,} |L|>={K:g}: {stat.sum():,}", f"floor {cross.sum():,}"], cross
        for name, c in checks.items():
            m = m & c
            line.append(f"{name} {m.sum():,}")
        print(" -> ".join(line))
        print("   pass rate of each check alone, among crossings: " + ", ".join(
            f"{n} {(c & cross).sum() / cross.sum():.0%}" for n, c in checks.items()))
        d["confirmed"] = m
        d["failed"] = ""
        for name, c in checks.items():
            d.loc[cross & ~c, "failed"] += name + " "
        rows.append(d[cross])
        if W == 1:
            sL = d.loc[sess, "L"].dropna()
            print(f"   calibration W=1: sd(L)={sL.std():.2f}  P(|L|>=4)={(sL.abs() >= 4).mean():.3%}  "
                  f"P(|L|>=5)={(sL.abs() >= 5).mean():.3%}  LM 1% critical(n=366)={lm_critical(366):.2f}")
    cand = pd.concat(rows, ignore_index=True)
    cand.to_csv(OUT / "spike_candidates.csv", index=False)
    build_episodes(cand, sym)


def build_episodes(cand: pd.DataFrame, sym: pd.Series) -> None:
    s = cand.sort_values(["token", "day", "mod", "W"]).copy()
    s["sign"] = np.sign(s.r_bps)
    key = s.groupby(["token", "day"])
    gap = key["mod"].diff()
    s["episode"] = (gap.isna() | (gap >= MERGE_GAP) | (s["sign"] != key["sign"].shift())).cumsum()
    s["absL"] = s.L.abs()
    agg = s.groupby("episode").agg(
        token=("token", "first"), day=("day", "first"), onset_mod=("mod", "first"),
        W=("W", "first"), r_bps=("r_bps", "first"), L=("L", "first"), L_idio=("L_idio", "first"),
        market_share=("market_share", "first"), retained=("retained", "first"),
        n_crossings=("mod", "size"), last_mod=("mod", "last"), max_absL=("absL", "max"),
        confirmed=("confirmed", "any"), first_failed=("failed", "first"))
    c = s[s.confirmed].groupby("episode").agg(
        first_confirmed_mod=("mod", "first"), conf_W=("W", "first"), conf_r_bps=("r_bps", "first"),
        vwap_move_bps=("vwap_move_bps", "first"), ltp_move_bps=("ltp_move_bps", "first"),
        fut_move_bps=("fut_move_bps", "first"), vol_ratio=("vol_ratio", "first"),
        path_eff=("path_eff", "first"), depth_ratio=("depth_ratio", "first"))
    allep = agg.join(c)
    print(f"\nepisodes from crossings: {len(allep)}; confirmed {allep.confirmed.sum()}; "
          f"rejected {(~allep.confirmed).sum()}")
    agg = allep[allep.confirmed].drop(columns="confirmed").copy()
    # Timing for step 2: the move starts after the close of bar start_mod and is observable at
    # known_mod (hh:mm:00). Predictors may use data only up to the end of bar start_mod.
    agg.insert(4, "start_mod", agg.onset_mod - agg.W)
    agg.insert(5, "known_mod", agg.onset_mod + 1)
    agg.insert(0, "symbol", agg.token.map(sym))
    hhmm = lambda m: f"{m // 60:02d}:{m % 60:02d}"  # noqa: E731
    agg["move_start"] = (agg.start_mod + 1).map(hhmm)
    agg["onset"] = agg.onset_mod.map(hhmm)
    agg["direction"] = np.where(agg.r_bps > 0, "up", "down")
    agg["scope"] = np.where(agg.L_idio.abs() >= K, "idiosyncratic", "market")
    agg["scope_share"] = np.where(agg.market_share >= 0.5, "market", "idiosyncratic")
    agg["persistence"] = np.select([agg.retained >= 0.5, agg.retained < 0.5], ["sustained", "transient"], "n/a")
    agg = agg.sort_values(["token", "day", "onset_mod"])
    prev = agg.groupby(["token", "day"])
    agg["reverses_prev"] = (agg.onset_mod - prev["last_mod"].shift() < MERGE_GAP) & \
        (agg.direction != prev["direction"].shift())
    cnt = agg.groupby(["day", "onset_mod"]).size()
    agg["n_cluster"] = [sum(cnt.get((d, m + k), 0) for k in (-1, 0, 1)) - 1
                        for d, m in zip(agg.day, agg.onset_mod)]
    agg.to_csv(OUT / "spikes.csv", index=False)

    e = agg
    print(f"CONFIRMED EPISODES {len(e)} across {e.symbol.nunique()} stocks")
    print("per day:", e.groupby("day").size().to_dict())
    for col in ["W", "direction", "scope", "scope_share", "persistence", "reverses_prev"]:
        print(f"{col}:", e[col].value_counts().to_dict())
    print("by hour:", e.onset_mod.floordiv(60).value_counts().sort_index().to_dict())
    print("|r| bps quantiles:", e.r_bps.abs().quantile([.1, .5, .9, .99]).round(0).to_dict())
    print("|L| quantiles:", e.L.abs().quantile([.1, .5, .9]).round(1).to_dict())
    print("per stock: median", e.groupby("symbol").size().median(), " top:",
          e.symbol.value_counts().head(8).to_dict())
    print("clusters (>=5 others within +-1 min):", (e.n_cluster >= 5).sum())


if __name__ == "__main__":
    main()
