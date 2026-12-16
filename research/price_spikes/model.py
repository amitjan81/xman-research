"""Step 2 -- what predicts a spike (model 1) and whether a visible spike continues or reverts (model 2).

Model 1: one row per stock-minute t (end of bar t); y = 1 if a confirmed spike's move starts
within the next 5 minutes (start_mod in [t, t+4]). Rows inside a spike in progress are dropped.
Every feature uses data up to the end of bar t only; volume baselines use earlier days only, so
2026-12-07 is warm-up and rows run 2026-12-08..11.

Model 2: one row per confirmed spike with outcome continuing (1) or reverting (0); features use
data up to the end of the decision bar D = max(onset_mod, first_confirmed_mod), signed in the
spike's direction.

Both: L2 logistic regression (scipy L-BFGS) with leave-one-day-out cross-validation; univariate
AUCs; out-of-fold AUC, average precision and lift.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import rankdata

from detect import build_panel

OUT = Path(__file__).parent / "out"
HORIZON, TRAIL = 5, 30
T_FIRST, T_LAST = 9 * 60 + 19, 15 * 60 + 20
RNG = np.random.default_rng(0)


# ---------------------------------------------------------------- utilities
def auc(y: np.ndarray, s: np.ndarray) -> float:
    m = ~np.isnan(s)
    y, s = y[m], s[m]
    n1 = y.sum()
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    return (rankdata(s)[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def avg_precision(y: np.ndarray, s: np.ndarray) -> float:
    o = np.argsort(-s)
    y = y[o]
    hits = np.cumsum(y)
    return (hits[y == 1] / (np.flatnonzero(y) + 1)).mean()


def lift(y: np.ndarray, s: np.ndarray, frac: float) -> float:
    k = max(1, int(len(s) * frac))
    return y[np.argsort(-s)[:k]].mean() / y.mean()


def fit_logit(X: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    Xb = np.c_[np.ones(len(X)), X]

    def f(w):
        z = Xb @ w
        p = 1 / (1 + np.exp(-z))
        nll = np.logaddexp(0, z).sum() - y @ z
        g = Xb.T @ (p - y)
        reg = lam * w[1:]
        return nll + 0.5 * lam * (w[1:] ** 2).sum(), g + np.r_[0, reg]

    return minimize(f, np.zeros(Xb.shape[1]), jac=True, method="L-BFGS-B").x


def cv_logit(df: pd.DataFrame, feats: list[str], lam: float) -> np.ndarray:
    """Leave-one-day-out out-of-fold scores; standardisation fitted on the training days."""
    oof = np.full(len(df), np.nan)
    for day in sorted(df.day.unique()):
        tr, te = df.day != day, df.day == day
        mu, sd = df.loc[tr, feats].mean(), df.loc[tr, feats].std().replace(0, 1)
        w = fit_logit(((df.loc[tr, feats] - mu) / sd).to_numpy(), df.loc[tr, "y"].to_numpy(), lam)
        oof[te.to_numpy()] = np.c_[np.ones(te.sum()), ((df.loc[te, feats] - mu) / sd).to_numpy()] @ w
    return oof


def coefs(df: pd.DataFrame, feats: list[str], lam: float) -> pd.DataFrame:
    """Full-sample standardised coefficients + sign agreement across the leave-one-day-out fits."""
    Z = (df[feats] - df[feats].mean()) / df[feats].std().replace(0, 1)
    w = fit_logit(Z.to_numpy(), df.y.to_numpy(), lam)[1:]
    signs = []
    for day in sorted(df.day.unique()):
        tr = df.day != day
        Zt = (df.loc[tr, feats] - df.loc[tr, feats].mean()) / df.loc[tr, feats].std().replace(0, 1)
        signs.append(np.sign(fit_logit(Zt.to_numpy(), df.loc[tr, "y"].to_numpy(), lam)[1:]))
    agree = (np.array(signs) == np.sign(w)).mean(axis=0)
    return pd.DataFrame({"coef": w, "fold_sign_agree": agree}, index=feats).sort_values("coef", key=abs, ascending=False)


def univariate(df: pd.DataFrame, feats: list[str], boot: int = 0) -> pd.DataFrame:
    y = df.y.to_numpy()
    rows = {}
    for c in feats:
        s = df[c].to_numpy(dtype=float)
        a = auc(y, s)
        r = {"auc": a}
        if boot:
            bs = [auc(y[i], s[i]) for i in (RNG.integers(0, len(y), len(y)) for _ in range(boot))]
            r["ci_lo"], r["ci_hi"] = np.nanpercentile(bs, [2.5, 97.5])
        r["per_day_min"] = min(auc(y[(df.day == d).to_numpy()], s[(df.day == d).to_numpy()]) if a >= .5 else
                               1 - auc(y[(df.day == d).to_numpy()], s[(df.day == d).to_numpy()])
                               for d in df.day.unique())
        rows[c] = r
    t = pd.DataFrame(rows).T
    t["strength"] = (t.auc - 0.5).abs()
    return t.sort_values("strength", ascending=False).drop(columns="strength")


# ---------------------------------------------------------------- features
def panel_features() -> tuple[pd.DataFrame, pd.DataFrame]:
    g, sym = build_panel()
    g = g.drop(columns=["vnorm", "med_spread", "med_depth"])  # look-ahead labels, never features
    u = pd.read_csv("/home/qa/data/2026-12-07/universe.csv")
    fut_tok = u[u.role == "FUT1"].set_index("underlying")["instrument_token"]
    tf = pd.read_parquet(OUT / "tickfeat_1m.parquet")
    spot_tf = tf.rename(columns=lambda c: c if c in ("token", "day", "mod") else "s_" + c)
    g = g.merge(spot_tf, on=["token", "day", "mod"], how="left")
    ftf = tf.rename(columns=lambda c: c if c in ("token", "day", "mod") else "f_" + c)
    fut_to_spot = {int(fut_tok[sym[t]]): int(t) for t in g.token.unique()}
    ftf["token"] = ftf.token.map(fut_to_spot)
    ftf = ftf.dropna(subset=["token"]).astype({"token": "int64"})
    g = g.merge(ftf, on=["token", "day", "mod"], how="left")
    g = g.sort_values(["token", "day", "mod"]).reset_index(drop=True)
    for c in ["s_ofi", "f_ofi", "s_n_ticks"]:
        g[c] = g[c].fillna(0)

    key = [g.token, g.day]
    grp = g.groupby(["token", "day"])
    roll = lambda s, w: s.groupby(key).transform(lambda x: x.rolling(w, min_periods=w).sum())  # noqa: E731
    trail = lambda s, w: s.groupby(key).transform(lambda x: x.shift(1).rolling(w, min_periods=w // 2).mean())  # noqa: E731
    sig = g.sig_loc  # 1-minute sigma from returns up to bar t-1 (adjusted scale)

    # volume vs earlier days at the same 15-minute bucket (causal)
    dm = g.groupby(["token", "b15", "day"])["v1"].median().rename("dm").reset_index()
    base = []
    days = sorted(g.day.unique())
    for i, d in enumerate(days[1:], 1):
        o = dm[dm.day.isin(days[:i])].groupby(["token", "b15"])["dm"].median().rename("vbase").reset_index()
        o["day"] = d
        base.append(o)
    g = g.merge(pd.concat(base), on=["token", "day", "b15"], how="left").sort_values(["token", "day", "mod"]).reset_index(drop=True)
    key = [g.token, g.day]
    grp = g.groupby(["token", "day"])
    sig = g.sig_loc
    v3 = roll(g.v1, 3)
    g["vol_z1"] = np.log1p(g.v1) - np.log1p(g.vbase)
    g["vol_z3"] = np.log1p(v3 / 3) - np.log1p(g.vbase)
    g["vol_acc"] = np.log1p(v3 / 3) - np.log1p(trail(g.v1, TRAIL).groupby(key).shift(2))
    depth = trail(g.s_l1depth, TRAIL)
    for k in (1, 3, 5):
        g[f"ofi{k}"] = roll(g.s_ofi, k) / depth
    g["fofi3"] = roll(g.f_ofi, 3) / trail(g.f_l1depth, TRAIL)
    g["imb5"] = g.s_imb5
    g["depth_chg"] = np.log(g.depth5 / trail(g.depth5, TRAIL))
    g["spread_ratio"] = np.log(g.spread_bps / g.spread_bps.groupby(key).transform(
        lambda x: x.shift(1).rolling(TRAIL, min_periods=10).median()))
    g["tick_rate"] = np.log1p(g.s_n_ticks) - np.log1p(trail(g.s_n_ticks, TRAIL))
    prior_sig = g.groupby(["token", "day"])["sig_loc"].median().rename("dsig").reset_index()
    prior_sig["psig"] = prior_sig.groupby("token")["dsig"].transform(lambda x: x.expanding().median().shift())
    g = g.merge(prior_sig[["token", "day", "psig"]], on=["token", "day"], how="left").sort_values(["token", "day", "mod"]).reset_index(drop=True)
    key = [g.token, g.day]
    grp = g.groupby(["token", "day"])
    sig = g.sig_loc
    g["vol_regime"] = np.log(g.sig_loc / g.psig)
    g["quiet"] = np.sqrt(roll(g.r1**2, 10) / 10) / sig
    for k in (5, 15, 30):
        g[f"ret{k}"] = (g.lm - grp.lm.shift(k)) / (sig * np.sqrt(k))
    first_vol = grp.cum_vol.transform("first")
    vwap = g.cum_turn / (g.cum_vol - first_vol).where(g.cum_vol > first_vol)
    g["vwap_dist"] = (g.lm - np.log(vwap)) / (sig * np.sqrt(TRAIL))
    hi = grp.lm.transform(lambda x: x.cummax().shift())
    lo = grp.lm.transform(lambda x: x.cummin().shift())
    g["to_high"] = (hi - g.lm) / sig
    g["to_low"] = (g.lm - lo) / sig
    for k in (1, 3):
        g[f"fut_lead{k}"] = ((g.flm - grp.flm.shift(k)) - (g.lm - grp.lm.shift(k))) / (sig * np.sqrt(k))
    basis = g.flm - g.lm
    bmu = basis.groupby(key).transform(lambda x: x.shift(1).rolling(60, min_periods=20).mean())
    bsd = basis.groupby(key).transform(lambda x: x.shift(1).rolling(60, min_periods=20).std())
    g["basis_z"] = (basis - bmu) / bsd
    rn = g.rn1
    g["nifty_ret5"] = roll(rn, 5) * 1e4
    g["nifty_rv15"] = np.sqrt(roll(rn**2, 15)) * 1e4
    g["tod"] = (g["mod"] - 9 * 60 - 15) / 375
    g["tod2"] = g.tod**2
    return g, sym


def model1(g: pd.DataFrame, e: pd.DataFrame) -> None:
    g = g.copy()
    g["y"] = 0
    g["in_spike"] = False
    lookup = g.set_index(["token", "day", "mod"]).index
    for _, ev in e.iterrows():
        idx = pd.MultiIndex.from_arrays([[ev.token] * HORIZON, [ev.day] * HORIZON,
                                         range(ev.start_mod - HORIZON + 1, ev.start_mod + 1)])
        g.loc[lookup.isin(idx), "y"] = 1
        busy = pd.MultiIndex.from_arrays([[ev.token] * (ev.last_mod - ev.start_mod),
                                          [ev.day] * (ev.last_mod - ev.start_mod),
                                          range(ev.start_mod + 1, ev.last_mod + 1)])
        g.loc[lookup.isin(busy), "in_spike"] = True
    # minutes since the last spike start on this stock-day (capped)
    starts = e.groupby(["token", "day"])["start_mod"].apply(sorted).to_dict()
    g["since_spike"] = [min(120, min((m - s for s in starts.get((t, d), []) if s < m), default=120))
                        for t, d, m in zip(g.token, g.day, g["mod"])]
    signed = ["ofi1", "ofi3", "ofi5", "fofi3", "imb5", "ret5", "ret15", "ret30", "vwap_dist",
              "fut_lead1", "fut_lead3", "basis_z", "nifty_ret5"]
    for c in signed:
        g[c] = g[c].abs()
    feats = ["vol_z1", "vol_z3", "vol_acc", "ofi1", "ofi3", "ofi5", "fofi3", "imb5", "depth_chg",
             "spread_ratio", "tick_rate", "vol_regime", "quiet", "ret5", "ret15", "ret30", "vwap_dist",
             "to_high", "to_low", "fut_lead1", "fut_lead3", "basis_z", "nifty_ret5", "nifty_rv15",
             "since_spike", "tod", "tod2"]
    d = g[(g["mod"] >= T_FIRST) & (g["mod"] <= T_LAST) & ~g.in_spike & (g.day != "2026-12-07")]
    d = d.replace([np.inf, -np.inf], np.nan)
    n0 = len(d)
    d = d.dropna(subset=feats).reset_index(drop=True)
    for c in feats:  # winsorise heavy tails at 0.5% / 99.5%
        lo, hi = d[c].quantile([.005, .995])
        d[c] = d[c].clip(lo, hi)
    print(f"\n=== MODEL 1: spike starts within {HORIZON} min ===")
    print(f"rows {len(d):,} (dropped {n0 - len(d):,} with missing history); positives {d.y.sum():,} "
          f"({d.y.mean():.3%}); spikes covered {d.y.sum() / HORIZON:.0f} of {len(e)}")
    print("\nunivariate AUC (|feature| for signed ones), pooled; per_day_min = weakest day:")
    print(univariate(d, feats).round(3).to_string())
    base_feats = ["tod", "tod2", "vol_regime"]
    y = d.y.to_numpy()
    for name, fs in (("baseline: time of day + vol regime", base_feats), ("full", feats)):
        s = cv_logit(d, fs, lam=10.0)
        per_day = {day: round(auc(y[(d.day == day).to_numpy()], s[(d.day == day).to_numpy()]), 3) for day in sorted(d.day.unique())}
        print(f"\n{name}: OOF AUC {auc(y, s):.3f}  AP {avg_precision(y, s):.4f} (base {y.mean():.4f})  "
              f"lift@1% {lift(y, s, .01):.1f}x  lift@5% {lift(y, s, .05):.1f}x  per-day AUC {per_day}")
    print("\nfull-model standardised coefficients:")
    print(coefs(d, feats, 10.0).round(3).to_string())
    d[["token", "day", "mod", "y"] + feats].to_parquet(OUT / "model1_rows.parquet", index=False)


def model2(g: pd.DataFrame, e: pd.DataFrame) -> None:
    sc = pd.read_csv(OUT / "spikes_scored.csv")
    sc = sc[sc.outcome.isin(["continuing", "reverting"])].copy()
    gi = g.set_index(["token", "day", "mod"])
    rows = []
    for _, ev in sc.iterrows():
        s = np.sign(ev.r_bps)
        D = int(max(ev.onset_mod, ev.first_confirmed_mod))
        at = lambda m, c: gi[c].get((ev.token, ev.day, m), np.nan)  # noqa: E731
        sig = at(ev.start_mod + 1, "sig_loc")
        win = range(ev.start_mod + 1, D + 1)
        v_win = sum(at(m, "v1") for m in win)
        v_pre = np.nanmean([at(m, "v1") for m in range(ev.start_mod - TRAIL + 1, ev.start_mod + 1)])
        ofi_win = sum(np.nan_to_num(at(m, "s_ofi")) for m in win)
        rows.append({
            "y": int(ev.outcome == "continuing"), "day": ev.day, "symbol": ev.symbol,
            "W5": int(ev.W == 5), "absL": abs(ev.L), "tradable": ev.tradable, "prominence": ev.prominence,
            "vol_ratio": np.log1p(v_win / len(win)) - np.log1p(v_pre),
            "vwap_ratio": ev.vwap_move_bps / ev.r_bps, "fut_ratio": ev.fut_move_bps / ev.r_bps,
            "ofi_dir": s * ofi_win / at(ev.start_mod, "s_l1depth") if at(ev.start_mod, "s_l1depth") else np.nan,
            "imb_dir": s * at(D, "s_imb5"), "depth_chg": at(D, "depth_chg"),
            "trend_pre": s * at(ev.start_mod, "ret30"), "vwap_dist_dir": s * at(D, "vwap_dist"),
            "new_extreme": -(at(D, "to_high")) if s > 0 else -(at(D, "to_low")),
            "fut_lead_pre": s * at(ev.start_mod, "fut_lead3"), "basis_dir": s * at(D, "basis_z"),
            "market_share": ev.market_share, "tod": at(D, "tod"),
        })
    d = pd.DataFrame(rows).replace([np.inf, -np.inf], np.nan)
    feats = [c for c in d.columns if c not in ("y", "day", "symbol")]
    n0 = len(d)
    d = d.dropna(subset=feats).reset_index(drop=True)
    for c in feats:
        lo, hi = d[c].quantile([.02, .98])
        d[c] = d[c].clip(lo, hi)
    print(f"\n=== MODEL 2: visible spike continues (1) vs reverts (0) ===")
    print(f"spikes {len(d)} (dropped {n0 - len(d)} missing); continuing {d.y.mean():.0%}")
    print("\nunivariate AUC with 95% bootstrap CI (signed: >0.5 = higher value -> continues):")
    print(univariate(d, feats, boot=1000).round(3).to_string())
    y = d.y.to_numpy()
    for lam in (5.0, 20.0):
        s = cv_logit(d, feats, lam=lam)
        print(f"\nfull logistic (lambda {lam:g}): OOF AUC {auc(y, s):.3f}  accuracy at base-rate cut "
              f"{((s > np.quantile(s, 1 - y.mean())) == y).mean():.2f} (always-continue {y.mean():.2f})")
    print("\nstandardised coefficients (lambda 20):")
    print(coefs(d, feats, 20.0).round(3).to_string())
    d.to_csv(OUT / "model2_rows.csv", index=False)


def main() -> None:
    g, _ = panel_features()
    e = pd.read_csv(OUT / "spikes.csv")
    model1(g, e)
    model2(g, e)


if __name__ == "__main__":
    main()
