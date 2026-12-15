"""Experiment S (pre-registered in LEARNINGS.md, revised after Fable review 5): does stock character matter?

  python experiment_s.py
"""

import numpy as np
import pandas as pd
from scipy import stats

from load_history import load_symbol
from membership import is_member
from spikes_ohlcv import OUT
from tickfeat import DATA, DAYS

TRAITS = ["D", "beta", "liquidity", "tick_bps", "spikefreq", "ac5"]
rng = np.random.default_rng(7)


def nifty_map():
    nb = load_symbol("NIFTY_INDEX")
    nb = nb[pd.to_datetime(nb.day).dt.dayofweek < 5].drop_duplicates(["day", "mod"], keep="last")
    return nb.set_index(["day", "mod"]).c.map(np.log).to_dict()


def spikes(u, nifty):
    x = pd.read_parquet(OUT / f"v2_{u}.parquet")
    x = x[x.first_of_day.astype(bool) & ~x.entry_locked.astype(bool)].copy()
    x = x[[is_member(s, d) for s, d in zip(x.symbol, x.day)]]
    xm = x["xmod_c_kinf_teod_g0"]
    x = x[xm < 9999].copy()
    s = np.sign(x.r_bps)
    n0 = np.array([nifty.get((d, m + 1), np.nan) for d, m in zip(x.day, x.onset_mod)])
    n1 = np.array([nifty.get((d, int(e) - 1), np.nan) for d, e in zip(x.day, x["xmod_c_kinf_teod_g0"])])
    x["nifty_dir"] = 1e4 * s * (n1 - n0)
    x["y_bps"] = x["pnl_c_kinf_teod_g0"] - x.nifty_dir
    x["y_rel"] = x.y_bps / x.r_bps.abs()
    x["dir"] = s
    x["band_c"] = x.band.clip(-2, 3)
    x["size_c"] = x.size_D.clip(0, 5)
    x["y"] = x.day.str[:4].astype(int)
    x["month"] = x.day.str[:7]
    x["wk"] = pd.to_datetime(x.day).dt.to_period("W").astype(str)
    x["universe"] = u
    return x.dropna(subset=["y_rel", "band_c", "size_c"])


def trait_ranks():
    """Prior-month average of each trait, ranked (0..1) within that month's member universe."""
    u = pd.read_csv(DATA / DAYS[0] / "universe.csv")
    tick = dict(zip(u[u.role == "SPOT"].tradingsymbol, u[u.role == "SPOT"].tick_size))
    t = pd.concat([pd.read_parquet(OUT / f"traits_{k}.parquet") for k in ("core", "holdout")], ignore_index=True)
    t["tick_bps"] = 1e4 * t.symbol.map(tick).fillna(0.05) / t.price
    t["month"] = t.day.str[:7]
    m = t.groupby(["symbol", "month"])[TRAITS].mean().reset_index()
    m["member"] = [is_member(s, mo + "-15") for s, mo in zip(m.symbol, m.month)]
    m = m.sort_values(["symbol", "month"])
    m[TRAITS] = m.groupby("symbol")[TRAITS].shift(1)  # prior month's average
    m = m[m.member]
    for c in TRAITS:
        m[c + "_rk"] = m.groupby("month")[c].rank(pct=True)
    return m[["symbol", "month"] + [c + "_rk" for c in TRAITS]]


def design(x, extra=None):
    cols = [np.ones(len(x)), x.dir.to_numpy(), x.size_c.to_numpy(), x.band_c.to_numpy()]
    yrs = sorted(x.y.unique())[1:]
    cols += [(x.y == y).to_numpy().astype(float) for y in yrs]
    if extra is not None:
        cols = [extra] + cols
    return np.column_stack(cols)


def ols_2way(X, yv, g1, g2):
    XtX = np.linalg.pinv(X.T @ X)
    b = XtX @ X.T @ yv
    u = yv - X @ b

    def meat(g):
        s = pd.DataFrame(X * u[:, None]).groupby(np.asarray(g)).sum().to_numpy()
        return s.T @ s

    V = XtX @ (meat(g1) + meat(g2) - meat(pd.Series(g1).astype(str) + "|" + pd.Series(g2).astype(str))) @ XtX
    return b, np.sqrt(np.clip(np.diag(V), 0, None))


def resid(x):
    X = design(x)
    b = np.linalg.lstsq(X, x.y_rel.to_numpy(), rcond=None)[0]
    return x.y_rel.to_numpy() - X @ b


def tau_dl(r, sym, min_n=5):
    d = pd.DataFrame({"r": r, "s": sym}).groupby("s").r.agg(["mean", "std", "size"])
    d = d[d["size"] >= min_n]
    se2 = (d["std"] ** 2) / d["size"]
    w = 1 / se2
    mu = (w * d["mean"]).sum() / w.sum()
    Q = (w * (d["mean"] - mu) ** 2).sum()
    tau2 = max(0.0, (Q - (len(d) - 1)) / (w.sum() - (w ** 2).sum() / w.sum()))
    shr = mu + tau2 / (tau2 + se2) * (d["mean"] - mu)
    return np.sqrt(tau2), d, se2, shr


def s0(x, label):
    r = resid(x)
    tau, d, se2, shr = tau_dl(r, x.symbol.to_numpy())
    syms = d.index.to_numpy()
    boots = []
    by = {s: r[x.symbol.to_numpy() == s] for s in syms}
    for _ in range(500):
        pick = rng.choice(syms, len(syms))
        rr = np.concatenate([by[s] for s in pick])
        ss = np.concatenate([[f"{s}_{i}"] * len(by[s]) for i, s in enumerate(pick)])
        boots.append(tau_dl(rr, ss)[0])
    lo, hi = np.percentile(boots, [2.5, 97.5])
    med_r = x.r_bps.abs().median()
    print(f"[S0 {label}] stocks {len(d)}, spikes {len(x)}; between-stock SD tau = {tau:.3f} of the spike "
          f"(95% CI {lo:.3f}–{hi:.3f}) ≈ {tau * med_r:.0f} bps; typical per-stock SE {np.sqrt(se2.median()):.3f}; "
          f"shrunken estimates span {shr.min():.3f} to {shr.max():.3f} (raw means {d['mean'].min():.2f} to {d['mean'].max():.2f})")
    return tau


def s1(x, label):
    r = resid(x)
    odd = pd.to_numeric(x.day.str[5:7]) % 2 == 1
    a = pd.Series(r[odd.to_numpy()]).groupby(x.symbol.to_numpy()[odd.to_numpy()]).agg(["mean", "size"])
    b = pd.Series(r[~odd.to_numpy()]).groupby(x.symbol.to_numpy()[~odd.to_numpy()]).agg(["mean", "size"])
    j = a.join(b, lsuffix="_o", rsuffix="_e").dropna()
    j = j[(j.size_o >= 3) & (j.size_e >= 3)]
    rho = np.corrcoef(j.mean_o, j.mean_e)[0, 1]
    sb = 2 * rho / (1 + rho)
    print(f"[S1 {label}] stocks {len(j)}; odd/even-month correlation {rho:.3f}; Spearman–Brown reliability {sb:.3f} "
          f"-> {'UNINFORMATIVE (< 0.2)' if sb < 0.2 else 'informative'}")


def s2(core, h1):
    rk = [c + "_rk" for c in TRAITS]
    print("\n[S2] trait rank correlations (core spikes):")
    print(core[rk].corr().round(2).to_string())
    res = []
    for c in TRAITS:
        out = {}
        for lab, x in (("core", core), ("H1", h1)):
            z = x.dropna(subset=[c + "_rk"])
            X = design(z, z[c + "_rk"].to_numpy() - 0.5)
            b, se = ols_2way(X, z.y_rel.to_numpy(), z.symbol.to_numpy(), z.wk.to_numpy())
            out[lab] = (b[0], b[0] / se[0], len(z), z.symbol.nunique())
            terc = z.groupby(pd.cut(z[c + "_rk"], [0, 1 / 3, 2 / 3, 1]), observed=True).y_rel.mean().round(3).tolist()
            out[lab + "_terc"] = terc
        sgn = np.sign(out["core"][0])
        p1 = stats.norm.sf(sgn * out["H1"][1])  # one-sided in the discovery sign
        res.append({"trait": c, "core slope": round(out["core"][0], 3), "core t": round(out["core"][1], 2),
                    "H1 slope": round(out["H1"][0], 3), "H1 t": round(out["H1"][1], 2), "H1 p (1-sided)": p1,
                    "core terciles": out["core_terc"], "H1 terciles": out["H1_terc"]})
    r = pd.DataFrame(res).sort_values("H1 p (1-sided)").reset_index(drop=True)
    m = len(r)
    r["Holm threshold"] = [0.05 / (m - i) for i in range(m)]
    passed, ok = [], True
    for _, row in r.iterrows():
        ok = ok and row["H1 p (1-sided)"] <= row["Holm threshold"]
        passed.append(ok)
    r["PASS"] = passed
    print("\nslope = change in y_rel (share of the spike that continues beyond NIFTY) from the bottom- to the "
          "top-ranked stock; terciles = mean y_rel low/mid/high (display only)")
    pd.set_option("display.width", 250)
    print(r.to_string(index=False))
    for c in TRAITS:  # secondary: trait x direction
        z = core.dropna(subset=[c + "_rk"])
        X = design(z, (z[c + "_rk"].to_numpy() - 0.5) * z.dir.to_numpy())
        X = np.column_stack([z[c + "_rk"].to_numpy() - 0.5, X])
        b, se = ols_2way(X, z.y_rel.to_numpy(), z.symbol.to_numpy(), z.wk.to_numpy())
        print(f"  secondary {c} x direction (core): {b[1]:.3f} (t {b[1] / se[1]:.2f})")


def main():
    nifty = nifty_map()
    rk = trait_ranks()
    core = spikes("core", nifty).merge(rk, on=["symbol", "month"], how="left")
    h1 = spikes("holdout", nifty).merge(rk, on=["symbol", "month"], how="left")
    print(f"sample: core {len(core)} spikes / {core.symbol.nunique()} stocks; H1 {len(h1)} / {h1.symbol.nunique()}; "
          f"mean y_rel core {core.y_rel.mean():.3f}, H1 {h1.y_rel.mean():.3f}; y_rel SD {core.y_rel.std():.2f}")
    for lab, x in (("core", core), ("H1", h1), ("core+H1", pd.concat([core, h1]))):
        s0(x, lab)
    for lab, x in (("core", core), ("H1", h1), ("core+H1", pd.concat([core, h1]))):
        s1(x, lab)
    s2(core, h1)
    pd.concat([core, h1]).to_parquet(OUT / "experiment_s.parquet", index=False)


if __name__ == "__main__":
    main()
