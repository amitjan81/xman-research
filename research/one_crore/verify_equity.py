"""Checks on the engine and the equity trials. `python verify_equity.py` prints one line per check. Development data only."""
import numpy as np
import pandas as pd

import common as C
import engine as G
import run_equity as R

assert not C.FINAL, "verification uses development data only"


def toy():
    """(a) Three names, a 1:1 bonus with a dividend, a locked buy day, a locked sell day; every rupee recomputed by hand."""
    class M:
        pass
    m, d = M(), pd.bdate_range("2020-01-01", periods=7)
    m.days, m.ids, m.sym = d, np.array(["A", "B", "Z"]), np.array(["A", "B", "Z"], object)
    m.c = np.array([[100, 50, 10], [102, 51, 10], [52, 52, 10], [53, 53, 10], [54, 54, 10], [55, 55, 10], [56, 56, 10.]])
    m.px = m.c - 1.0
    m.f, m.div = np.ones((7, 3)), np.zeros((7, 3))
    m.f[2, 0], m.div[2, 0] = 0.5, 1.0                     # A: 1:1 bonus and Rs 1 dividend per new share on day 2
    m.traded, m.lock = np.ones((7, 3), bool), np.zeros((7, 3), bool)
    m.lock[1, 2] = True                                    # Z cannot be bought on day 1
    m.lock[4, 1] = True                                    # B cannot be sold on day 4, so it goes on day 5
    m.med, m.rank, m.idle, m.F, m.merge = np.full((7, 3), 1e12), np.array([[50, 150, 300]] * 7), np.zeros((7, 3)), np.cumprod(m.f, 0), {}
    m.cost = lambda v, buy, rk, slip, stt: C.stock_cost(v, buy, rk, slip, 1, stt)

    def decide(i, s):
        if i == 0:
            s.target(0, np.arange(3), np.array([3e6, 3e6, 3e6]))
        if i == 3:
            s.target(0, [], 0)
    r, t = G.simulate(m, decide, np.full(7, 0.0001), 0)
    up = 1.0001
    fee = (0.0000307 + 0.000001) * 1.18
    qa, qb = 30000.0, 60000.0                              # 30 lakh at closes of 100 and 50
    cash = 1e7 * up - qa * 101 * (1 + 0.001 + fee + 0.0010 + 0.00015) - qb * 50 * (1 + 0.001 + fee + 0.0015 + 0.00015)
    qa *= 2
    cash = cash * up + qa * 1.0                            # day 2: bonus, dividend
    cash *= up                                             # day 3
    cash = cash * up + qa * 53 * (1 - 0.001 - fee - 0.0010) - 15.34
    cash = cash * up + qb * 54 * (1 - 0.001 - fee - 0.0015) - 15.34
    cash *= up
    got = 1e7 * (1 + r.ret).prod()
    print(f"a  toy book: engine Rs {got:,.4f} by hand Rs {cash:,.4f} difference {got - cash:.6f}; fills {len(t)} (expected 4)")


def by_hand_real():
    """(a2) S6: rebuild the first month's equity from the trades file and raw closes only."""
    t = pd.read_parquet(C.OUT / "trades_S6.parquet")
    d = pd.read_parquet(C.OUT / "nav_dev/S6__base.parquet")
    m, first = R.SM, t.date.min()
    b = t[t.date == first]
    end = m.days[m.days.get_loc(first) + 55]
    raw = C.load_eq(["c", "f", "div"])
    raw = raw[raw.id.isin(b.id) & (raw.date >= first) & (raw.date <= end)].sort_values("date")
    act = raw[(raw.date > first) & ((raw.f != 1) | (raw["div"] != 0))]
    cr = C.cash_returns(m.days)
    idle = m.days[(m.days > m.days[R.start(m)]) & (m.days <= first)]
    cash = 1e7 * (1 + cr[idle]).prod() - (b.value + b.cost).sum()
    q = b.set_index("id").qty.astype(float).copy()
    for day in m.days[(m.days > first) & (m.days <= end)]:
        cash *= 1 + cr[day]
        for a in act[act.date == day].itertuples():
            q[a.id] /= a.f
            cash += q[a.id] * a.div
    last = raw.groupby("id").c.last()
    got, hand = 1e7 * (1 + d.ret[:end]).prod(), cash + (q * last).sum()
    print(f"a2 S6 after 55 sessions: engine Rs {got:,.2f}, rebuilt from trades and raw closes Rs {hand:,.2f}; {len(b)} buys, {len(act)} actions")


def niftybees():
    m = R.EM["open"]
    dec, K = R.hold_nifty(m)
    d, _ = G.simulate(m, dec, R.CR, R.start(m), K, cap=None)
    tri = C.nifty().tri.reindex(m.days, method="ffill").pct_change()
    for a, b in (("2011-02-01", "2018-12-31"), ("2019-01-01", "2022-12-31")):
        x, y = d.ret[a:b], tri[a:b]
        yr = len(x) / 248
        yr = (x.index[-1] - x.index[0]).days / 365.25
        g = (1 + x).prod() ** (1 / yr) - (1 + y).prod() ** (1 / yr)
        mm = lambda z: (1 + z).groupby(z.index.to_period("M")).prod()
        print(f"b  NIFTYBEES held {a[:4]}-{b[:4]}: gap to NIFTY TRI {g * 100:+.2f} points a year, monthly correlation {np.corrcoef(mm(x), mm(y))[0, 1]:.4f}")


def lookahead():
    """(c) Rebuild everything from data cut at each date; the choices made on that date must be identical."""
    eq = C.load_eq()
    picks = {}
    for t in ("S6", "S8u", "S9u", "S11u", "S12", "S2a", "S2b"):
        kind, kw, _ = R.specs()[t]
        picks[t] = (kind, kw)

    def last_picks(sm, em, i, held):
        out = {}
        for t, (kind, kw) in picks.items():
            if kind == "ranked":
                kw = {k: v for k, v in kw.items() if k in ("rank", "look")}
                out[t] = tuple(sm.ids[kw["rank"](sm, i, np.zeros(len(sm.ids), bool), kw.get("look", 252))])
            else:
                m = sm if kind == "jump" else em
                s = G.State(m, 1)
                s.i = i
                R.BUILD[kind](m, **kw)[0](i, s)
                out[t] = tuple(np.round(s.buy[0][s.buy[0] > 0], 6)) + tuple(m.ids[s.buy[0] > 0])
        out["TF"] = bool(sm.tf[i])
        return out
    dates = [d for d in ("2011-03-31", "2013-08-30", "2016-09-30", "2018-06-29", "2020-03-31", "2021-12-31")]
    real, same, n = (C.load_eq, C.nifty, C.mon100_nav), 0, 0
    for d in dates:
        ts = pd.Timestamp(d)
        i = R.SM.days.get_loc(ts)
        full = last_picks(R.SM, R.EM["open"], i, None)
        C.load_eq = lambda columns=None, _d=ts: real[0](columns).query("date <= @_d")
        C.nifty = lambda _d=ts: real[1]()[:_d]
        C.mon100_nav = lambda _d=ts: real[2]()[:_d]
        sm = G.Market(C.load_eq())
        em = G.EtfMarket(sm.days)
        cut = last_picks(sm, em, len(sm.days) - 1, None)
        C.load_eq, C.nifty, C.mon100_nav = real
        for t in full:
            n += 1
            same += full[t] == cut[t]
            if full[t] != cut[t]:
                print("   differs:", d, t, len(full[t]), len(cut[t]), sorted(set(full[t]) ^ set(cut[t]))[:6])
    print(f"c  look-ahead: {same} of {n} ordered selections identical when data are cut at the signal date ({len(dates)} dates)")


def actions_case():
    """(d) Buy and hold one name through its events; wealth must follow the total-return series."""
    m = R.SM
    eqs = C.load_eq(["symbol", "series", "c", "f", "div", "ret"])
    first_be = None
    for k in np.flatnonzero((m.f != 1).sum(0) >= 2):
        x = eqs[eqs.id == m.ids[k]]
        x = x[x.date >= "2011-01-03"]
        if len(x) and x.series.iloc[0] == "EQ" and (x.series == "BE").any() and (x.f < 0.95).sum() >= 2 and x.date.diff().dt.days.max() < 20:
            first_be = k
            break
    names = [("bonus/split", s) for s in ("INFY", "RELIANCE", "HDFCBANK", "EICHERMOT")] + [("EQ to BE", m.sym[first_be])]
    for why, s in names:
        k = [q for q in np.flatnonzero(m.sym == s) if m.idle[-1, q] < 5][0]
        dec = lambda i, st, k=k: st.target(0, np.array([k]), np.array([5e6])) if i == R.start(m) else None
        d, t = G.simulate(m, dec, np.zeros(len(m.days)), R.start(m), 1, cap=None)
        q, spent = t.qty.iloc[0], t.value.iloc[0] + t.cost.iloc[0]
        x = eqs[(eqs.id == m.ids[k]) & (eqs.date >= t.date.iloc[0])].sort_values("date")
        qty, divs = q, 0.0
        for r in x.iloc[1:].itertuples():
            qty /= r.f
            divs += qty * r.div
        hand = 1e7 - spent + divs + qty * x.c.iloc[-1]
        got = 1e7 * (1 + d.ret).prod()
        ev = x[x.f != 1][["date", "f"]]
        print(f"d  {why:11s} {s}: engine Rs {got:,.2f}, by hand Rs {hand:,.2f}; factors {[round(v, 3) for v in ev.f]}; series {'>'.join(x.series.drop_duplicates())}")


def broad():
    d = pd.read_parquet(C.OUT / "nav_dev/B_EW200__base.parquet")
    n = C.nifty().tri.reindex(d.index, method="ffill").pct_change().fillna(0)
    ix = {k: C.index_close(v)["close"] for k, v in {"NIFTY 200": ["NIFTY 200", "CNX 200"], "NIFTY 500": ["NIFTY 500", "CNX 500", "S&P CNX 500"]}.items()}
    y = lambda x: (1 + x).groupby(x.index.year).prod() - 1
    t = pd.DataFrame({"B_EW200": y(d.ret), "NIFTY TRI": y(n), **{k + " px": y(v.reindex(d.index, method="ffill").pct_change().fillna(0)) for k, v in ix.items()}})
    print("e  yearly returns, %\n" + (t * 100).round(1).T.to_string())


if __name__ == "__main__":
    R.load()
    toy()
    by_hand_real()
    niftybees()
    actions_case()
    broad()
    lookahead()
