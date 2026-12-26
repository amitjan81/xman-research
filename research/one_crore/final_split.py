"""Follow-up for the risk manager: S11u with the Diwali 2024 rebalance moved, the final rupee split, and day-one amounts.
Reads the frozen run; S11u is rerun in memory only. Three steps (CACHE = any scratch file), all with ONE_CRORE_FINAL=1:
  python final_split.py rerun CACHE ; python final_split.py search CACHE ; python final_split.py report CACHE "round 20/15/30/25/10"
  -> out/risk_split_search.csv, out/risk_final_split.csv, out/day_one.csv"""
import multiprocessing as mp
import pickle
import sys

import numpy as np
import pandas as pd

import common as C
import engine as G
import risk as R
import run_equity as Q

BAD, SIX, OCT = pd.Timestamp("2024-11-01"), "2021-01-01", "2024-10-01"


def simulate_stock(m, cr, name, hold_back=None):
    """The frozen rule. hold_back: orders due on that session wait one session (sizes and names unchanged)."""
    _, kw, _ = Q.specs()[name]
    dec, K = Q.ranked(m, **kw)
    seen, kept = {}, {}

    def decide(i, s):
        dec(i, s)
        seen["s"] = s
        if hold_back is not None and i + 1 < len(m.days) and m.days[i + 1] == hold_back:
            kept["o"] = s.sell.copy(), s.buy.copy()
            touched = (s.sell > 0) | (s.buy > 0)
            assert (m.f[i + 1: i + 3][:, touched.any(0)] == 1).all()              # no split between order and trade
            s.sell[:], s.buy[:] = 0, 0
        elif "o" in kept:
            s.sell[:], s.buy[:] = kept.pop("o")
    d, tr = G.simulate(m, decide, cr, Q.start(m), K, delay=1, cap=0.01)
    d = d[C.START:]
    d["cash"] = C.cash_returns(d.index)
    return d, tr, seen["s"].mem["picks"], seen["s"]


def rerun(cache):
    m = G.Market(C.load_eq())
    cr = C.cash_returns(m.days).to_numpy()
    out = {"base": simulate_stock(m, cr, "S11u")[:3], "star": simulate_stock(m, cr, "S11u", BAD)[:3], "S8": simulate_stock(m, cr, "S8")[:3]}
    i = len(m.days) - 1
    none = np.zeros(len(m.ids), bool)
    out["days"], out["ids"], out["sym"], out["close"] = m.days, m.ids, m.sym, m.c[i]
    out["tf"] = pd.Series(m.tf, m.days)
    out["me"] = m.days[m.me]
    out["fresh_today"] = {"S8": m.ids[Q.lowvol_mom(m, i, none)[:30]], "S11u": m.ids[Q.high52(m, i, none)[:30]]}
    pickle.dump(out, open(cache, "wb"))
    return out


# ---------------------------------------------------------------- splits
STAR = "S11u*"
CORE = {"S8": 0.30, "S2b": 0.30, "S1": 0.30, "CASH": 0.10}
FALLS = ("2021-26", "2011-22 capped ETFs", "2011-22 uncapped ETFs")
JOB = {}


def register(o):
    """Adds S11u* to the risk module's tables, with its own tax lots."""
    d, tr, _ = o["star"]
    R.EXC[STAR] = (d.ret - d.cash).reindex(R.DAYS).fillna(0.0)
    R.EXC_U[STAR], R.FUND[STAR] = R.EXC[STAR], d.exposure.reindex(R.DAYS).ffill()
    g, u, chk = R.lots(STAR, d, tr)
    R.GAINS[STAR] = (g, u)
    return chk


def mix(x):
    return pd.Series({"S8": 0.6 * x, STAR: 0.4 * x, "S2b": (0.9 - x) / 2, "S1": (0.9 - x) / 2, "CASH": 0.10})


def returns(w, begin=None, exc=None):
    nav = R.run_book(w, 1.0, True, exc=exc, begin=begin)[0]
    r = nav.pct_change()
    r.iloc[0] = nav.iloc[0] / C.CAPITAL - 1
    return r


def falls(w):
    """1-in-10 worst fall over 8 years: worse of daily (20-day) and monthly (6-month) blocks."""
    out = {}
    for lab, bt, r in ((FALLS[0], JOB["six"], returns(w, SIX)), (FALLS[1], JOB["pre"], returns(w)), (FALLS[2], JOB["pre"], returns(w, exc=R.EXC_U))):
        q = bt.p90(r - R.CASH, 1.0)
        out[lab] = min(q.values())
    r = returns(w, SIX, R.EXC_U)
    out["2021-26 uncapped ETFs"] = min(JOB["six"].p90(r - R.CASH, 1.0).values())
    return out


def rate(nav, a, b):
    """Yearly growth of a NAV series from the last close before a (Rs 1 crore if none) to b."""
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    old = nav[nav.index < a]
    v0, d0 = (old.iloc[-1], old.index[-1]) if len(old) else (C.CAPITAL, nav.index[0])
    return (nav[:b].iloc[-1] / v0) ** (365.25 / (nav[:b].index[-1] - d0).days) - 1


def premium_points():
    """Points a year that S2b earned from MON100's price rising against its asset value, by window."""
    d = pd.read_parquet(C.OUT / "trades_final_S2b.parquet").query("id == 'MON100'")
    E = C.CAPITAL * (1 + R.raw("S2b").ret).cumprod()
    x, nav = C.etf("MON100"), C.mon100_nav()
    u = pd.Series((np.where(d.side == "buy", 1, -1) * d.qty * d.adj).to_numpy(), d.date.to_numpy()).groupby(level=0).sum().cumsum().reindex(E.index).ffill().fillna(0)
    w = u / x.f.cumprod().reindex(E.index).ffill() * x.c.reindex(E.index).ffill() / E
    split = pd.Series(np.where(nav / nav.shift(1) < 0.3, 0.1, 1.0), nav.index).cumprod()
    own = (nav / split).reindex(E.index, method="ffill").shift(1).pct_change().fillna(0)
    g = (w.shift(1) * (x.ret.reindex(E.index).fillna(0) - own)).fillna(0)
    return {"2021-26": g[SIX:].sum() / (len(g[SIX:]) / 248), "2011-26": g.sum() / (len(g) / 248)}


def describe(w):
    """Every requested number for one split."""
    end = str(R.DAYS[-1].date())
    d = {}
    for lab, begin in (("six", SIX), ("all", None)):
        r = returns(w, begin)
        nav = C.CAPITAL * (1 + r).cumprod()
        # tax accrued to each mark is taken off, so part-years are comparable
        mk = ("2024-09-30",) if lab == "six" else None
        net = {x: R.run_book(w, 1.0, True, tax=x, arb_long=0.5, begin=begin, marks=mk)[1] for x in ("liquid", "arb")}
        n = {"six": "2021-26", "all": "2011-26"}[lab]
        a = SIX if lab == "six" else "2011-01-01"
        s = R.stats(r, R.CASH[r.index])
        d[f"{n} before tax"], d[f"{n} after tax"], d[f"{n} after tax, arbitrage fund"] = rate(nav, a, end), rate(net["liquid"], a, end), rate(net["arb"], a, end)
        d[f"{n} cash"], d[f"{n} sharpe"], d[f"{n} worst fall"], d[f"{n} worst year"], d[f"{n} worst year is"] = s["cash"], s["sharpe"], s["maxdd"], s["worst_year"], s["worst_year_is"]
        if lab == "six":
            d["Oct 2024-Dec 2026 before tax"], d["Oct 2024-Dec 2026 after tax"] = rate(nav, OCT, end), rate(net["liquid"], OCT, end)
    return d


def forward(w, d):
    """Today's liquid-fund rate plus the tested edge. S8 planned at 13.0% instead of 15.4%; MON100 premium gain removed from S2b."""
    out, prem = {}, premium_points()
    now, cash_w = JOB["now"], pd.Series({"CASH": 1.0})
    lucky = C.metrics(R.raw("S8"), "all")["cagr"] - 0.13
    for n, begin in (("2021-26", SIX), ("2011-26", None)):
        cut_off = w.get("S8", 0) * lucky + w["S2b"] * prem[n]
        edge = d[f"{n} before tax"] - d[f"{n} cash"]
        cn = rate(R.run_book(cash_w, tax="liquid", begin=begin)[1], begin or "2011-01-01", R.DAYS[-1])
        net = (d[f"{n} after tax"] - cn) * (edge - cut_off) / edge
        for lab, cut in (("whole edge", 0), ("edge less a third", 1 / 3), ("edge halved", 0.5)):
            out[f"forward from {n}, {lab}, before tax"] = now + (1 - cut) * (edge - cut_off)
            out[f"forward from {n}, {lab}, after tax"] = now * (1 - R.SLAB) + (1 - cut) * net
    out["taken off: S8 filter date"], out["taken off: MON100 premium"] = w.get("S8", 0) * lucky, w["S2b"] * prem["2021-26"]
    return out


def one(a):
    name, w = a
    return name, falls(w)


def day_one(w, o):
    """Rupees on day one for Rs 1 crore, from the last month-end read (30 Nov 2026), and the 24 Dec reading for comparison."""
    m = G.EtfMarket(o["days"], "open")
    i, t = int(np.searchsorted(o["days"], o["me"][-1])), len(o["days"]) - 1
    q, rows = len(m.me) - 1, []
    v = m.sig[m.me[q - 9: q + 1]]
    up, up_now = v[-1] > v.mean(0), m.sig[t] > np.vstack([m.sig[m.me[q - 8: q + 1]], m.sig[t]]).mean(0)
    px = C.etf
    for k, s in enumerate(G.ETFS):
        ok = bool(up[k]) and (s != "MON100" or m.prem[i] <= 0.03)
        rs = w["S2b"] * 0.2 * C.CAPITAL
        rows.append({"sleeve": "S2b", "item": s, "signal": ("above" if up[k] else "below") + " 10-month average" + (f", premium {m.prem[i]:.1%} (now {m.prem[t]:.1%})" if s == "MON100" else ""),
                     "gap_to_average": v[-1][k] / v[:, k].mean() - 1, "above_on_24_dec": bool(up_now[k]), "buy_rs": rs if ok else 0.0, "liquid_rs": 0.0 if ok else rs, "price": m.c[t, k],
                     "order_vs_daily_turnover": rs / m.med[t, k] if ok else 0.0})
    for s, z in (("NIFTYBEES", .2), ("JUNIORBEES", .15), ("GOLDBEES", .2)):
        k = G.ETFS.index(s)
        rows.append({"sleeve": "S1", "item": s, "signal": "always held", "buy_rs": w["S1"] * z * C.CAPITAL, "liquid_rs": 0.0, "price": m.c[t, k], "order_vs_daily_turnover": w["S1"] * z * C.CAPITAL / m.med[t, k]})
    rows.append({"sleeve": "S1", "item": "liquid fund", "signal": "always held", "buy_rs": 0.0, "liquid_rs": w["S1"] * 0.45 * C.CAPITAL})
    rows.append({"sleeve": "CASH", "item": "liquid fund", "signal": "kept free", "buy_rs": 0.0, "liquid_rs": w["CASH"] * C.CAPITAL})
    sym, close = dict(zip(o["ids"], o["sym"])), dict(zip(o["ids"], o["close"]))
    for s, key in (("S8", "S8"), (STAR, "star")):
        if s not in w:
            continue
        on = s == STAR or bool(o["tf"][o["me"][-1]])
        ids = o[key][2][-1][2]
        now = set(o["fresh_today"]["S8" if s == "S8" else "S11u"])
        slot = w[s] * C.CAPITAL / 30
        for x in ids:
            n = int(slot // close[x])
            rows.append({"sleeve": s, "item": sym[x], "signal": f"invested, signal of {o['days'][o[key][2][-1][0]].date()}" if on else "in cash", "buy_rs": slot if on else 0.0, "liquid_rs": 0.0 if on else slot,
                         "price": close[x], "whole_shares": n, "still_picked_24_dec": x in now})
    return pd.DataFrame(rows)


def main(cache):
    o = pickle.load(open(cache, "rb"))
    chk = register(o)
    now = (C.cash_index().iloc[-1] / C.cash_index()[: R.DAYS[-1] - pd.Timedelta(days=91)].iloc[-1]) ** (365 / 91) - 1
    JOB.update(pre=R.Boot(R.PRE), six=R.Boot(slice(SIX, "2026-12-24")), now=now)
    core = pd.Series(CORE)
    todo = [(f"x={x}", mix(x / 100)) for x in (25, 30, 35, 40, 45, 50)] + [("core 30/0/30/30/10", core)]
    for a in ((20, 15, 30, 25), (20, 15, 25, 30), (20, 10, 30, 30), (15, 10, 35, 30), (15, 10, 30, 35), (25, 15, 25, 25), (25, 10, 25, 30), (25, 10, 30, 25), (15, 15, 30, 30), (18, 12, 30, 30)):
        todo.append(("round " + "/".join(map(str, a)) + "/10", pd.Series(dict(zip(("S8", STAR, "S2b", "S1", "CASH"), np.array([*a, 10]) / 100)))))
    with mp.get_context("fork").Pool(4) as p:
        F = dict(p.map(one, todo, chunksize=1))
    F = pd.DataFrame(F).T
    F["passes"] = (F[list(FALLS)] >= -0.15).all(axis=1)
    print("S11u* lots check", {k: round(v, 5) if not isinstance(v, str) else v for k, v in chk.items()}, "| liquid rate now", round(now, 4), "| MON100 premium points a year in S2b", {k: round(100 * v, 2) for k, v in premium_points().items()})
    print((F.drop(columns="passes") * 100).round(2).assign(passes=F.passes).to_string())
    pickle.dump((dict(todo), F), open(cache + ".falls", "wb"))


def report(cache, name):
    """Second step, once the split is known: python final_split.py report CACHE "round a/b/c/d/10"."""
    o = pickle.load(open(cache, "rb"))
    register(o)
    todo, F = pickle.load(open(cache + ".falls", "rb"))
    JOB["now"] = (C.cash_index().iloc[-1] / C.cash_index()[: R.DAYS[-1] - pd.Timedelta(days=91)].iloc[-1]) ** (365 / 91) - 1
    bt = R.betas()
    bt.loc[STAR] = bt.loc["S11u"]
    sets = {}
    for lab, pro in (("2008 replay, filters work", True), ("2008 replay, filters fail", False)):
        x, cash, _ = R.replay_2008(bt, pro)
        sets[lab] = (x.assign(**{STAR: x.S11u}), cash)
    cols = {}
    for lab, n in (("with S11u*", name), ("without S11u", "core 30/0/30/30/10")):
        w = todo[n]
        d = describe(w)
        d |= {k: R.replay_book(w, 1.0, True, x, c) for k, (x, c) in sets.items()}
        d |= {f"1-in-10 fall, {k}": v for k, v in F.loc[n].items() if k != "passes"}
        d |= forward(w, d)
        cols[f"{lab}: {n}"] = pd.Series({**{f"weight {k}": v for k, v in w.items()}, **d})
    T = pd.DataFrame(cols)
    F.rename_axis("split (S8/S11u*/S2b/S1/cash)").to_csv(C.OUT / "risk_split_search.csv")
    T.to_csv(C.OUT / "risk_final_split.csv")
    print((T.iloc[:, :2].dropna(how="all").apply(pd.to_numeric, errors="coerce") * 100).round(1).to_string())
    D = pd.concat([day_one(todo[n], o).assign(split=lab) for lab, n in (("with S11u*", name), ("without S11u", "core 30/0/30/30/10"))])
    D.to_csv(C.OUT / "day_one.csv", index=False)
    print(D[D.sleeve.isin(["S2b", "S1", "CASH"])].drop(columns=["whole_shares", "still_picked_24_dec"]).round(4).to_string())
    print(D.groupby(["split", "sleeve"])[["buy_rs", "liquid_rs"]].sum().assign(total=lambda z: z.sum(axis=1)).round(0).to_string(), "\n", D.groupby("split")[["buy_rs", "liquid_rs"]].sum())
    s = D[(D.split == "with S11u*") & D.sleeve.isin(["S8", STAR])]
    for k, g in s.groupby("sleeve"):
        print(k, g.signal.iloc[0], len(g), "names; still picked 24 Dec:", int(g.still_picked_24_dec.sum()), "; zero whole shares:", g.item[g.whole_shares == 0].tolist(), "\n ", ", ".join(g.item))


if __name__ == "__main__" and "rerun" in sys.argv:
    o = rerun(sys.argv[-1])
    f = R.raw("S11u")
    print("in-memory frozen rerun equals saved run:", float((o["base"][0].ret - f.ret).abs().max()), float((o["S8"][0].ret - R.raw("S8").ret).abs().max()))
    C.PERIODS["six"] = (SIX, "2026-12-24")
    for k, d in (("frozen", f), ("moved", o["star"][0])):
        print(k, {p: {x: round(C.metrics(d, p)[x], 4) for x in ("cagr", "sharpe", "maxdd")} for p in ("six", "all")})
    print(o["star"][0]["2024-10-30":"2024-11-07"][["ret", "exposure", "turnover"]].to_string())
    print("last month-end read", o["me"][-1], "NIFTY above 200-day:", bool(o["tf"][o["me"][-1]]), "| today", bool(o["tf"].iloc[-1]))

if __name__ == "__main__" and "search" in sys.argv:
    main(sys.argv[-1])
if __name__ == "__main__" and "report" in sys.argv:
    report(sys.argv[2], sys.argv[3])
