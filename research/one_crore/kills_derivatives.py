"""Kill tests of the derivatives trials, each from its own spec (ideas files, ruling M9). Writes out/kills_derivatives.csv.

Status on development data is provisional: the ruled period is 2019-2026, so this runs again after the final run.
"""
import numpy as np
import pandas as pd

import common as C
from report_derivatives import nav

PERIOD = "rank" if C.FINAL else "check"
IND = C.OUT / "industry_map_2026-12.csv"                                     # NSE total-market list, December 2026
m = lambda t, p, mode="base": C.metrics(nav(t, mode), p)
tr = lambda t: pd.read_parquet(C.OUT / f"trades_{t}.parquet")
rows = []


def add(trial, test, killed, detail):
    rows.append((trial, test, bool(killed), detail))


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * len(x) ** 0.5


def cut(x, p, col="exit_date"):
    a, b = C.PERIODS[p]
    return x[(x[col] >= a) & (x[col] <= b)]


def per_trade(t):
    """Net of a stock-future trade over all its rolls, % of its entry notional."""
    x = t[t.kind == "STK"].sort_values("entry_date")
    g = x.groupby("trade_id")
    y = g.agg(id=("id", "first"), symbol=("symbol", "last"), side=("side", "first"), entry_date=("entry_date", "first"), exit_date=("exit_date", "last"),
              net=("net", "sum"), last=("exit_reason", "last"))
    f = g.first()
    y["pct"] = 100 * y.net / (f.entry_price * f.units * f.price_factor)      # units are after any split, the entry price before it
    return y[y["last"] != "open at end"]


def s3():
    a, b = m("S3", PERIOD), m("B_NIFTYconst", PERIOD)
    add("S3", "beats constant NIFTY on Sharpe and drawdown", not (a["sharpe"] > b["sharpe"] and a["maxdd"] > b["maxdd"]),
        f"Sharpe {a['sharpe']:.2f} v {b['sharpe']:.2f}, drawdown {100 * a['maxdd']:.1f} v {100 * b['maxdd']:.1f}")


def s4():
    a, b = m("S4", PERIOD), m("B_DELTA", PERIOD)
    add("S4", "beats delta-matched futures (excess and Sharpe)", not (a["excess"] > b["excess"] and a["sharpe"] > b["sharpe"]),
        f"excess {100 * a['excess']:.2f} v {100 * b['excess']:.2f}, Sharpe {a['sharpe']:.2f} v {b['sharpe']:.2f}")
    x = m("S4", PERIOD, "slip2")["excess"]
    add("S4", "profit survives double slippage", x <= 0, f"excess {100 * x:.2f}")
    t = tr("S4")
    g = t[t.exit_reason != "open at end"].groupby("trade_id").agg(net=("net", "sum"), eq=("equity", "last"), exit_date=("exit_date", "last"), hi=("vix_high", "first"))
    g["r"] = 100 * g.net / g["eq"]
    for p in dict.fromkeys(("build", PERIOD, "pre_final")):
        q = cut(g, p)
        tot, hi = q.r.sum(), q[q.hi].r.sum()
        txt = f"{p}: high-VIX cycles {hi:+.1f} of {tot:+.1f} points ({q.hi.sum()} of {len(q)} cycles)"
        if p == PERIOD:
            add("S4", "not all profit after VIX spikes", tot <= 0 or hi > tot, txt)
        else:
            add("S4", "(shown) VIX split", False, txt)


def s5():
    n = C.nifty().px
    r = n.pct_change()[C.calendar()][C.START:]
    k = pd.Series(1, r.index).groupby(r.index.to_period("M"))
    no, left = k.cumsum(), k.transform("size") - k.cumsum()
    w = (no <= 3) | (left == 0)                                              # returns earned from the second-last close to the third close
    bad = []
    for p in ("build", "check") + (("final",) if C.FINAL else ()):
        a, b = C.PERIODS[p]
        x, y = r[a:b][w[a:b]], r[a:b][~w[a:b]]
        t = (x.mean() - y.mean()) / np.sqrt(x.var() / len(x) + y.var() / len(y))
        fail = t < 1.5 if p == "build" else x.mean() <= y.mean()
        bad.append(fail)
        add("S5", f"window beats other days, {p}" + (" (t >= 1.5)" if p == "build" else " (positive)"), fail,
            f"{1e4 * x.mean():.1f} v {1e4 * y.mean():.1f} bps a day, t of difference {t:.2f}")


def s7():
    p = "pre_final" if not C.FINAL else "all"
    a, b, u = (nav("S7", k) for k in ("base", "n_nohedge100", "n_nohedge"))
    for q in dict.fromkeys((PERIOD, p)):
        x, y = C.metrics(a, q)["maxdd"], C.metrics(b, q)["maxdd"]
        t = (f"S7 {100 * x:.1f} v unhedged 100% invested {100 * y:.1f}, unhedged at 80% {100 * C.metrics(u, q)['maxdd']:.1f}")
        add("S7", f"drawdown a third below E3, {q}", x < y * 2 / 3, t)
    x, y = C.metrics(a, "pre_final")["cagr"], C.metrics(u, "pre_final")["cagr"]
    add("S7", "hedge costs at most 3 points a year to 2022", y - x > 0.03, f"{100 * (y - x):.2f} points a year")


def s10():
    for p in ("check",) + (("final",) if C.FINAL else ()):
        x = m("S10", p)["excess"]
        add("S10", f"excess positive, {p}", x <= 0, f"{100 * x:.2f}")
    b = nav("B_S10mid")
    a = nav("S10")[b.index[0]:]
    g = lambda d: 100 * ((1 + d.ret).prod() / (1 + d.cash).prod() - 1)
    add("S10", "survives a MIDCPNIFTY hedge" if C.FINAL else "(shown) MIDCPNIFTY hedge, not testable yet", C.FINAL and g(b) <= 0, f"since {b.index[0]:%Y-%m}: {g(b):.1f}% with MIDCPNIFTY, {g(a):.1f}% with NIFTY, total excess (contract barely traded before 2023)")
    x = C.index_close(["NIFTY MIDCAP 50"])
    r = nav("S10")
    f = tr("S10")
    f = f[f.kind == "IDX"]
    stock = C.monthly_excess(r)                                              # does a mid-cap factor explain the hedged book?
    mid = (x.close * np.exp((x.div_yield.fillna(0) / 100 / 252).cumsum())).reindex(r.index, method="ffill").pct_change().fillna(0)
    nif = C.nifty().tri.reindex(r.index, method="ffill").pct_change().fillna(0)
    M = lambda q: C.monthly_excess(pd.DataFrame({"ret": q, "cash": r.cash}))
    z = pd.DataFrame({"y": stock, "mid": M(mid), "nif": M(nif)})["2012-03":]
    A = np.c_[np.ones(len(z)), z.mid - z.nif, z.nif]
    co, res, *_ = np.linalg.lstsq(A, z.y, rcond=None)
    se = np.sqrt(res[0] / (len(z) - 3) * np.linalg.inv(A.T @ A).diagonal())
    add("S10", "(shown) size bet: regression on Midcap 50 less NIFTY, and NIFTY", False,
        f"alpha {1200 * co[0]:.2f}% a year (t {co[0] / se[0]:.2f}), size loading {co[1]:.2f} (t {co[1] / se[1]:.1f}), NIFTY {co[2]:.2f} (t {co[2] / se[2]:.1f}), 2012-03 on")


def s13():
    x = m("S13", PERIOD, "slip2")["excess"]
    add("S13", "positive at double slippage", x <= 0, f"excess {100 * x:.2f}")
    t = tr("S13")
    ind = pd.read_csv(IND)
    ind["id"] = ind["ISIN Code"].str[:9]
    t["ind"] = t.id.map(ind.drop_duplicates("id").set_index("id").Industry).fillna("unmapped")
    t["r"] = 100 * t.net / t.equity
    for p in dict.fromkeys((PERIOD, "pre_final")):
        q = cut(t[t.kind == "STK"], p)
        g = q.groupby("ind").r.sum().sort_values(ascending=False)
        tot = cut(t, p).r.sum()
        add("S13", f"no industry above 60% of profit, {p}", tot <= 0 or g.drop("unmapped", errors="ignore").iloc[0] > 0.6 * tot,
            f"total {tot:+.1f} points; top {g.index[0]} {g.iloc[0]:+.1f}, {g.index[1]} {g.iloc[1]:+.1f}, worst {g.index[-1]} {g.iloc[-1]:+.1f}, unmapped {g.get('unmapped', 0):+.1f}")
        d = nav("S13")[C.PERIODS[p][0]: C.PERIODS[p][1]]
        n = C.nifty().tri.pct_change().reindex(d.index)
        b = np.polyfit(n, d.ret - d.cash, 1)[0]
        add("S13", f"realised beta within 0.15, {p}", abs(b) > 0.15, f"beta {b:.3f}")


def s14():
    y = per_trade(tr("S14"))
    q = cut(y, "build")
    add("S14", "net per trade t >= 1.5 in build", tstat(q.pct) < 1.5, f"{len(q)} trades, mean {q.pct.mean():.2f}% of notional, t {tstat(q.pct):.2f}")
    for p in dict.fromkeys(("build", PERIOD, "pre_final")):
        q = cut(y, p)
        a, b = q[q.side > 0].pct, q[q.side < 0].pct
        alone = a.mean() <= 0 or b.mean() <= 0
        add("S14", f"both sides pay, {p}", alone, f"longs {a.mean():.2f}% (n {len(a)}, t {tstat(a):.2f}), shorts {b.mean():.2f}% (n {len(b)}, t {tstat(b):.2f})")


def s15():
    a, b = m("S15", PERIOD), m("S10", PERIOD)
    add("S15", "beats S10", not (a["sharpe"] > b["sharpe"]), f"Sharpe {a['sharpe']:.2f} v {b['sharpe']:.2f}, excess {100 * a['excess']:.2f} v {100 * b['excess']:.2f}")
    y = per_trade(tr("S15"))
    t = tr("S15")
    t["r"] = 100 * t.net / t.equity
    for p in dict.fromkeys((PERIOD, "pre_final")):
        q = cut(t[t.kind == "STK"], p)
        add("S15", f"(shown) legs, {p}", False, f"longs {q[q.side > 0].r.sum():+.1f} points, shorts {q[q.side < 0].r.sum():+.1f}, NIFTY offset {cut(t[t.kind == 'IDX'], p).r.sum():+.1f}")


if __name__ == "__main__":
    for f in (s3, s4, s5, s7, s10, s13, s14, s15):
        f()
    x = pd.DataFrame(rows, columns=["trial", "test", "killed", "detail"])
    x["counts"] = ~x.test.str.startswith("(") & ~x.test.str.endswith("pre_final")      # rows shown for context never kill
    x.to_csv(C.OUT / "kills_derivatives.csv", index=False)
    for r in x.itertuples():
        print(f"{r.trial:4} {'   -' if not r.counts else 'KILL' if r.killed else '  ok'}  {r.test}: {r.detail}")
