"""Gate, rank and choose (DESIGN.md v2). Written before any strategy result was seen.

  python evaluate.py          development data to 2022 (metrics only, no gate decision)
  ONE_CRORE_FINAL=1 python evaluate.py   after the single final run
Spec kill tests that need more than a return series are read from out/kills.csv (trial, killed, reason).
"""
import itertools

import numpy as np
import pandas as pd
from scipy import stats

import common as C

FAMILY = {"S1": "allocation", "S2a": "etf_trend", "S2b": "etf_trend", "S3": "index_trend", "S4": "option", "S5": "calendar", "S6": "low_vol", "S7": "low_vol",
          "S8": "stock_mom", "S8u": "stock_mom", "S9": "stock_mom", "S9u": "stock_mom", "S11": "stock_mom", "S11u": "stock_mom", "S10": "neutral_mom",
          "S15": "neutral_mom", "S12": "event", "S14": "event", "S13": "low_beta_neutral"}
TWINS = [("S8", "S8u"), ("S9", "S9u"), ("S11", "S11u")]
DIR = C.OUT / ("nav_final" if C.FINAL else "nav_dev")


def load(t, mode="base"):
    p = DIR / f"{t}__{mode}.parquet"
    return pd.read_parquet(p) if p.exists() else None


def boot(m, n=5000, block=6, seed=11):
    """90% stationary-bootstrap ranges of annual Sharpe and of maximum drawdown, from monthly excess returns."""
    rng, x = np.random.default_rng(seed), m.to_numpy()
    k = len(x)
    idx = np.empty((n, k), int)
    idx[:, 0] = rng.integers(0, k, n)
    jump = rng.random((n, k)) < 1 / block
    fresh = rng.integers(0, k, (n, k))
    for j in range(1, k):
        idx[:, j] = np.where(jump[:, j], fresh[:, j], (idx[:, j - 1] + 1) % k)
    s = x[idx]
    w = np.cumprod(1 + s, axis=1)
    dd = (w / np.maximum(np.maximum.accumulate(w, axis=1), 1.0) - 1).min(1)          # on monthly excess returns
    return (*np.percentile(s.mean(1) / s.std(1, ddof=1) * 12 ** .5, [5, 95]), *np.percentile(dd, [5, 95]))


def deflated(m, n_trials, sr_sd):
    """Probability that the true Sharpe exceeds the best expected from n_trials worthless ones (Bailey and Lopez de Prado)."""
    sr, k, g = m.mean() / m.std(), len(m), 0.5772156649
    z = stats.norm.ppf
    sr0 = sr_sd * ((1 - g) * z(1 - 1 / n_trials) + g * z(1 - 1 / (n_trials * np.e)))
    den = np.sqrt(1 - stats.skew(m) * sr + (stats.kurtosis(m, fisher=False) - 1) / 4 * sr ** 2)
    return float(stats.norm.cdf((sr - sr0) * np.sqrt(k - 1) / den))


def main():
    rows, ex = [], {}
    base = {t: load(t) for t in FAMILY}
    base = {t: d for t, d in base.items() if d is not None}
    for p in sorted(DIR.glob("B_*__base.parquet")):
        base[p.name.split("__")[0]] = pd.read_parquet(p)
    kills = pd.read_csv(C.OUT / "kills.csv").set_index("trial") if (C.OUT / "kills.csv").exists() else pd.DataFrame(columns=["killed", "reason"])
    for t, d in base.items():
        r = {"trial": t, "family": FAMILY.get(t, "baseline")}
        for p in ("build", "check", *(("final", "rank") if C.FINAL else ()), "pre_final", "all"):
            m = C.metrics(d, p)
            r |= {f"{p}_{k}": m.get(k) for k in ("cagr", "excess", "vol", "sharpe", "t", "maxdd", "calmar")}
        ex[t] = C.monthly_excess(d["2011-01-01":])
        r["sh_lo"], r["sh_hi"], r["dd_bad"], r["dd_good"] = boot(ex[t])
        s2 = load(t, "slip2")
        if C.FINAL and t in FAMILY:
            rk = ex[t]["2019":]
            yr = rk.groupby(rk.index.year).sum()
            r["slip2_excess"] = C.metrics(s2, "rank")["excess"] if s2 is not None else np.nan
            r["ex_best_year"] = yr.sum() - yr.max()
            r["g_check"], r["g_final"] = r["check_excess"] > 0, r["final_excess"] > 0
            r["g_slip2"], r["g_exbest"] = r["slip2_excess"] > 0, r["ex_best_year"] > 0
            r["g_t"] = r["all_t"] >= 1.0
            r["g_kill"] = not bool(kills.killed.get(t, True))      # an unevaluated kill test does not pass
            r["pass"] = all(r[g] for g in ("g_check", "g_final", "g_slip2", "g_exbest", "g_t", "g_kill"))
        rows.append(r)
    R = pd.DataFrame(rows).set_index("trial")
    T = R[R.family != "baseline"]
    sd = (T.all_sharpe / 12 ** .5).std()
    R["dsr"] = [deflated(ex[t], len(FAMILY), sd) if t in FAMILY else np.nan for t in R.index]
    if "S4" in R.index:
        print("S4 deflated Sharpe counting 19 trials + 89 BANKNIFTY + 9 condor option trials:", round(deflated(ex["S4"], 19 + 89 + 9, sd), 3))
    if C.FINAL:
        R["below_S1"] = R.all_sharpe < R.at["S1", "all_sharpe"]
        R["all_trials_avg_rank"] = (T.rank_sharpe.rank(ascending=False) + T.rank_calmar.rank(ascending=False)) / 2
        T = R[R["pass"].eq(True)]                                    # rank only those that pass (DESIGN)
        for p in ("rank", "pre_final"):
            a = R.loc[T.index]
            R.loc[T.index, f"avg_{p}"] = (a[f"{p}_sharpe"].rank(ascending=False) + a[f"{p}_calmar"].rank(ascending=False)) / 2
            R.loc[T.index, f"pos_{p}"] = R.loc[T.index, f"avg_{p}"].rank(method="min")
        R["rank_gap_flag"] = (R.pos_rank - R.pos_pre_final).abs() > 3
        X = pd.DataFrame(ex)["2011":]
        order = R[R["pass"].eq(True)].sort_values(["avg_rank", "rank_sharpe"], ascending=[True, False]).index
        chosen, why = [], {}
        for t in order:
            bad = None
            for c in chosen:
                k = X[t].corr(X[c])
                if any({t, c} == set(w) for w in TWINS):
                    bad = f"twin of {c}"
                elif k > 0.7:
                    bad = f"correlation {k:.2f} with {c}"
                elif FAMILY[t] == FAMILY[c] and k >= 0.5:
                    bad = f"same family as {c}, correlation {k:.2f}"
                if bad:
                    break
            if bad:
                why[t] = bad
            else:
                chosen.append(t)
        print("PASS, in rank order:", list(order))
        print("CHOSEN:", chosen[:5], "| next:", chosen[5:], "| skipped:", why)
        X.corr().round(2).to_csv(C.OUT / "corr.csv")
        g = [c for c in R if c.startswith("g_")] + ["pass", "slip2_excess", "ex_best_year", "avg_rank", "pos_rank", "pos_pre_final", "rank_gap_flag", "below_S1", "all_trials_avg_rank"]
        print(R.loc[list(FAMILY), g].sort_values(["pass", "avg_rank"], ascending=[False, True]).round(3).to_string())
    R.to_csv(C.OUT / ("eval_final.csv" if C.FINAL else "eval_dev.csv"))
    for p in ("build", "check", *(("final", "rank") if C.FINAL else ()), "all"):
        c = [f"{p}_{k}" for k in ("cagr", "excess", "vol", "sharpe", "t", "maxdd", "calmar")]
        print(f"\n{p}\n" + R[c].rename(columns=lambda x: x[len(p) + 1:]).round(3).sort_values("sharpe", ascending=False).to_string())
    print("\n90% ranges for Sharpe and drawdown, and deflated Sharpe\n" + R[["sh_lo", "sh_hi", "dd_bad", "dd_good", "dsr"]].round(2).to_string())


if __name__ == "__main__":
    main()
