"""Statistics for the trend / crash-week defence test (reads out/trend_defense.csv).

  python trend_defense_report.py   -> printed tables + out/trend_defense_summary.csv
"""

import numpy as np
import pandas as pd
from scipy import stats

import ic_backtest as ic

HOLM = ["V1_side", "V2_spot", "V3_w500", "V5_skip", "V6_skew", "V7_preexp", "V8_tail"]
LOT = 75
EXPOSURE, ELM = 0.0401, 0.04                 # of notional (Kite basket margin snapshot)
SPAN_RATIO = {400: 1.071, 200: 1.159, 300: 1.105}   # measured SPAN / (width - credit), by wing width
BLOCK, NBOOT = 6, 10000
rng = np.random.default_rng(7)


def max_dd(x):
    c = np.cumsum(x)
    return float((c - np.maximum.accumulate(np.r_[0, c])[1:]).min())


def block_idx(n):
    k = int(np.ceil(n / BLOCK))
    starts = rng.integers(0, n, size=(NBOOT, k))
    return ((starts[:, :, None] + np.arange(BLOCK)) % n).reshape(NBOOT, -1)[:, :n]


def paired(d, idx):
    m = d.mean()
    t, p = stats.ttest_1samp(d, 0.0)
    bm = d[idx].mean(axis=1)
    pb = min(1.0, 2 * min((bm <= 0).mean(), (bm >= 0).mean()))
    return m, d.std(ddof=1), t, p, np.percentile(bm, [2.5, 97.5]), pb


def holm(p):
    order = np.argsort(p)
    adj, run = np.empty(len(p)), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(p) - r) * p[i]))
        adj[i] = run
    return adj


def margin_pts(df):
    w = df.width.fillna(400).astype(int)
    span = w.map(SPAN_RATIO).fillna(1.071) * (w - df.credit.fillna(0))
    m = EXPOSURE * df.spot + span + ELM * df.spot * df.held_exp.astype(bool) + df.tail_px.fillna(0)
    return m.where(df.exit != "skipped", 0.0)


def main():
    df = pd.read_csv(ic.OUT / "trend_defense.csv", parse_dates=["expiry", "entry_day"])
    df = df.sort_values(["expiry", "variant"])
    prim = df[df["sample"] == "primary"]
    base = prim[prim.fill == "base"]
    W = base.pivot(index="expiry", columns="variant", values="net")
    n = len(W)
    idx = block_idx(n)
    yrs = (W.index.max() - base.entry_day.min()).days / 365.25
    lab = base[base.variant == "V0"].set_index("expiry")
    rows = []
    for v in W.columns:
        x = W[v].to_numpy()
        sub = base[base.variant == v].set_index("expiry")
        r = {"variant": v, "n": n, "mean": x.mean(), "total": x.sum(), "win%": 100 * (x > 0).mean(),
             "worst": x.min(), "maxDD": max_dd(x), "fallback": int(sub.fallback.sum()),
             "skipped": int((sub.exit == "skipped").sum()), "stale_exits": int(sub.n_stale.fillna(0).sum())}
        if v != "V0":
            m, sd, t, p, ci, pb = paired(W[v].to_numpy() - W["V0"].to_numpy(), idx)
            r.update(d_mean=m, d_sd=sd, t=t, p=p, ci_lo=ci[0], ci_hi=ci[1], p_block=pb)
        for L in ("trend", "touch", "range"):
            r[f"{L}_tot"] = W[v][lab.week == L].sum()
        r["severe_tot"] = W[v][lab.severe].sum()
        y = W.index.year
        r["d_2020_22"] = (W[v] - W.V0)[y <= 2022].mean()
        r["d_2023_26"] = (W[v] - W.V0)[y >= 2023].mean()
        r["d_2026Q1"] = (W[v] - W.V0)[y == 2026].sum()
        for f in ("nextmin", "slip2"):
            Wf = prim[prim.fill == f].pivot(index="expiry", columns="variant", values="net")
            r[f"d_{f}"] = (Wf[v] - Wf.V0).mean()
            r[f"p_{f}"] = stats.ttest_1samp(Wf[v] - Wf.V0, 0).pvalue if v != "V0" else np.nan
        cov = df[(df["sample"] == "covid_delayed") & (df.fill == "base")]
        cw = cov.pivot(index="expiry", columns="variant", values="net")
        r["covid_tot"] = cw[v].sum() if len(cw) else np.nan
        r["d_with_covid"] = (pd.concat([W[v] - W.V0, cw[v] - cw.V0]).mean()) if len(cw) else np.nan
        # capital = peak margin + max drawdown (Rs per 75-lot)
        mp = margin_pts(sub.reindex(W.index))
        peak = float(mp.max()) * LOT
        dd = -r["maxDD"] * LOT
        cap = peak + dd
        ann = r["total"] * LOT / yrs
        bdd = np.array([-max_dd(x[i]) for i in idx[:2000]]) * LOT
        r.update(peak_margin=peak, capital=cap, ret_own=100 * ann / cap,
                 dd_pct=100 * dd / cap, dd_boot_med=np.median(bdd), dd_boot_95=np.percentile(bdd, 95),
                 ret_own_dd95=100 * ann / (peak + np.percentile(bdd, 95)))
        rows.append(r)
    s = pd.DataFrame(rows).set_index("variant")
    v0cap = s.at["V0", "capital"]
    s["ret_at_V0cap"] = 100 * s.total * LOT / yrs / v0cap
    hp = s.loc[HOLM, "p"].to_numpy()
    s.loc[HOLM, "p_holm"] = holm(hp)
    s.to_csv(ic.OUT / "trend_defense_summary.csv")
    pd.set_option("display.width", 250)
    print(f"{n} paired trades, {yrs:.2f} yrs; week labels:", lab.week.value_counts().to_dict(),
          "severe", int(lab.severe.sum()))
    print(s[["mean", "total", "win%", "worst", "maxDD", "d_mean", "d_sd", "t", "p", "p_holm", "ci_lo", "ci_hi",
             "p_block"]].round(2).to_string())
    print(s[["trend_tot", "touch_tot", "range_tot", "severe_tot", "d_2020_22", "d_2023_26", "d_2026Q1"]]
          .round(1).to_string())
    print(s[["d_nextmin", "p_nextmin", "d_slip2", "p_slip2", "covid_tot", "d_with_covid", "fallback", "skipped",
             "stale_exits"]].round(2).to_string())
    print(s[["peak_margin", "capital", "ret_own", "ret_at_V0cap", "dd_pct", "dd_boot_med", "dd_boot_95",
             "ret_own_dd95"]].round(1).to_string())


if __name__ == "__main__":
    main()
