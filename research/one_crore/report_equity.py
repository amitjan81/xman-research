"""Tables for the equity and ETF trials from the saved runs: metrics, neighbours, kill tests, S12 event study, worst spells."""
import sys

import numpy as np
import pandas as pd

import common as C
import engine as G
import run_equity as R

P = C.OUT / ("nav_final" if C.FINAL else "nav_dev")
pd.set_option("display.width", 250)
T = ["S1", "S2a", "S2b", "S6", "S8", "S8u", "S9", "S9u", "S11", "S11u", "S12"]
B = ["B_ERC", "B_5ETF", "B_EW200", "B_EW200TF", "B_S6TF"]
KILL = "rank" if C.FINAL else "check"                     # kill tests are defined on 2019-2026; until the final run only 2019-2022 exists


def nav(t, mode="base"):
    return pd.read_parquet(P / f"{t}__{mode}.parquet")


def row(t, per, mode="base"):
    d = nav(t, mode)
    m = C.metrics(d, per)
    a, b = C.PERIODS[per]
    x = d[a:b]
    m["expo"], m["turn"] = x.exposure.mean(), x.turnover.sum() / ((x.index[-1] - x.index[0]).days / 365.25)
    m["slip2"] = C.metrics(nav(t, "slip2"), per)["excess"]
    return m


def tables():
    for per in ["build", "check"] + (["final", "rank", "all"] if C.FINAL else ["pre_final"]):
        x = pd.DataFrame({t: row(t, per) for t in T + B}).T
        pc = ["cagr", "excess", "vol", "maxdd", "expo", "slip2"]
        x[pc] *= 100
        print(f"\n{per} {C.PERIODS[per]}; cash {x.cash.iloc[0] * 100:.2f}")
        print(x[["cagr", "excess", "vol", "sharpe", "t", "maxdd", "calmar", "expo", "turn", "slip2"]].astype(float).round(2).to_string())


def modes():
    per = "all" if C.FINAL else "pre_final"
    out = {}
    for f in sorted(P.glob("*__*.parquet")):
        t, m = f.stem.split("__")
        if t in T + B:
            a, b = C.metrics(nav(t, m), per), C.metrics(nav(t, m), KILL)
            out[t, m] = [a["excess"] * 100, a["sharpe"], a["maxdd"] * 100, b["excess"] * 100, b["sharpe"]]
    x = pd.DataFrame(out, index=["excess", "sharpe", "maxdd", f"excess {KILL}", f"sharpe {KILL}"]).T
    print("\nmodes and neighbours\n" + x.round(2).to_string())


def kills():
    """-> rows (trial, killed, reason). Twins use their sibling's test against the unfiltered comparator (pre-final ruling 5b)."""
    s = lambda t, m="base", p=KILL: C.metrics(nav(t, m), p)
    out = []

    def say(n, bad, txt):
        out.append((n, bool(bad), txt))
        print(f"{n:5s} {'TRIGGERED' if bad else 'clear':9s} {txt}")
    print(f"\nkill tests on {KILL}")
    a = s("S1")
    dd = C.metrics(nav("S1"), "all")["maxdd"]
    say("S1", dd < -0.20 or a["excess"] < 0, f"drawdown {dd:.1%} all years (limit 20%), excess {a['excess']:.1%}")
    a, e = s("S2a"), s("B_ERC")
    loo = {k: s("S2a", f"loo_{k}") for k in ("NIFTYBEES", "GOLDBEES", "MON100", "LTGILTBEES")}
    say("S2a", a["sharpe"] < 0.3 or a["sharpe"] <= e["sharpe"] or any(v["sharpe"] < 0.3 or v["excess"] <= 0 for v in loo.values()),
        f"Sharpe {a['sharpe']:.2f} vs B_ERC {e['sharpe']:.2f}; without: " + ", ".join(f"{k} {v['sharpe']:.2f}/{v['excess']:+.1%}" for k, v in loo.items()))
    a, e, h = s("S2b"), s("B_5ETF"), s("S1")
    say("S2b", a["maxdd"] <= e["maxdd"] or a["sharpe"] < h["sharpe"], f"drawdown {a['maxdd']:.1%} vs fixed {e['maxdd']:.1%}; Sharpe {a['sharpe']:.2f} vs S1 {h['sharpe']:.2f}")
    for t, k, w in (("S6", "sharpe", "B_EW200"), ("S8", "sharpe", "B_S6TF"), ("S8u", "sharpe", "S6"), ("S9", "cagr", "B_EW200TF"), ("S9u", "cagr", "B_EW200")):
        a, e = s(t)[k], s(w)[k]
        say(t, a <= e, f"{k} {a:.3f} vs {w} {e:.3f}")
    for t, w in (("S11", "S9"), ("S11u", "S9u")):
        a, a2, e = s(t), s(t, "slip2"), s(w)
        x, y = (C.monthly_excess(nav(q)[C.PERIODS[KILL][0]:C.PERIODS[KILL][1]]) for q in (t, w))
        c = x.corr(y)
        say(t, a2["excess"] <= 0 or (c > 0.9 and a["sharpe"] <= e["sharpe"]),
            f"excess with double slippage {a2['excess']:.1%}; correlation with {w} {c:.2f}, Sharpe {a['sharpe']:.2f} vs {e['sharpe']:.2f}")
    return out


def events(m, a="2011-01-01", b="2018-12-31", hold=60):
    """S12 kill: 60-session return from t+1 VWAP after each event, net of costs, against same-day non-event names within 25 size ranks."""
    ev = R.jump_drift(m)[0].events
    F, out = m.F, []
    lo, hi = m.days.get_indexer([m.days[m.days >= a][0]])[0], len(m.days) - hold - 2
    tr = np.nancumsum(np.log1p(np.nan_to_num(m.ret)), axis=0)           # total return by close
    recent = pd.DataFrame(ev.astype(float)).rolling(hold, min_periods=1).sum().to_numpy() > 0
    for i in range(lo, hi):
        if m.days[i] > pd.Timestamp(b):
            break
        for j in np.flatnonzero(ev[i] & m.traded[i + 1] & ~m.lock[i + 1]):
            near = m.elig[i] & ~recent[i] & (np.abs(m.rank[i] - m.rank[i, j]) <= 25)
            into = lambda q: m.c[i + 1, q] / m.px[i + 1, q]               # from the fill to that day's close
            r = np.exp(tr[i + 1 + hold] - tr[i + 1])
            cost = lambda q: float(C.stock_cost(1.0, True, m.rank[i, q]) + C.stock_cost(1.0, False, m.rank[i, q]))
            x = near & m.traded[i + 1]
            rk = np.where(m.rank[i, x] <= 100, 1, 0)
            out.append((m.days[i], r[j] * into(j) - 1 - cost(j), np.nanmean(r[x] * into(x)) - 1, cost(j), rk.mean()))
    d = pd.DataFrame(out, columns=["date", "event", "match", "cost", "x"])
    g = (d.event - d.match).groupby(d.date.dt.to_period("M")).mean()        # months as the unit: events overlap
    print(f"\nS12 event study {a[:4]}-{b[:4]}: {len(d)} events, net {d.event.mean():.2%}, matched {d.match.mean():.2%}, gap {(d.event - d.match).mean():+.2%} "
          f"(monthly t {g.mean() / g.std() * len(g) ** .5:.2f}); median gap {(d.event - d.match).median():+.2%}; matched also paying costs: {(d.event - d.match + d.cost).mean():+.2%}")
    return d.event.mean() - d.match.mean()


def losses(only=None):
    n = C.nifty().tri
    for t in only or T:
        d = nav(t)
        w = (1 + d.ret).cumprod()
        dd = w / w.cummax() - 1
        lo = dd.idxmin()
        hi = w[:lo].idxmax()
        back = w[lo:][w[lo:] >= w[hi]]
        y = ((1 + d.ret).groupby(d.index.year).prod() - (1 + d.cash).groupby(d.index.year).prod()) * 100
        me = C.monthly_excess(d).sort_values()[:5]
        nm = n.reindex(d.index, method="ffill").pct_change().add(1).groupby(d.index.to_period("M")).prod() - 1
        print(f"\n{t}: worst fall {dd.min():.1%} {hi.date()} to {lo.date()}, regained {back.index[0].date() if len(back) else 'not yet'}; NIFTY TRI over it {n[lo] / n[hi] - 1:.1%}")
        print("  excess by year:", y.round(1).to_dict())
        print("  worst months:", ", ".join(f"{p} {v:.1%} (NIFTY {nm[p]:.1%}, invested {d.exposure[str(p)].mean():.0%})" for p, v in me.items()))


if __name__ == "__main__":
    tables()
    kills()
    if "short" not in sys.argv:
        modes()
        losses()
        events(G.Market(C.load_eq()))
