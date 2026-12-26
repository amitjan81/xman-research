"""Evidence that the derivatives engine is right: python verify_derivatives.py [a b c d e]. Development data only."""
import multiprocessing as mp
import sys

import numpy as np
import pandas as pd

import common as C
import derivs_engine as X
import run_derivatives as R

assert not C.FINAL, "verification uses development data only"
MIN = "/home/ranjab/niftyoption/data/kaggle_2020_2024/nifty_options/year={}/data_0.parquet"


class Free(X.Book):                                                          # no costs
    def _cost(self, *a):
        return 0.0


def a():
    """Long NIFTY roll plus cash against total return, and against the official futures index."""
    D = R.D
    r = Free(D).run(R.Const(1.0))
    fut = r.ret - D.rc[D.i0 + 1:]                                            # futures P&L only
    tri = pd.Series(D.mret, D.cal)[r.index]
    con = {y: c for (k, y), c in D.con.items() if k == "NIFTY"}
    basis = []
    for i in range(D.i0 + 1, D.T):
        y, c = D.front("NIFTY", i, 2) or (None, None)
        n = con.get(y + 1) if y else None
        if n is not None and D.fno[i] and n.i0 <= i <= n.i1 and i == c.e[i - c.i0] - 3:
            gap = (n.e[i - n.i0] - c.e[i - c.i0]) / 252
            basis.append((D.cal[i], np.log(n.get("s", i) / c.get("s", i)) / gap))
    b = pd.Series(dict(basis))
    dy = np.log(C.nifty().tri / C.nifty().tri.shift(1)) - np.log(C.nifty().px / C.nifty().px.shift(1))
    print("year  roll+cash  TRI  gap | roll yield paid  dividend yield  cash  => expected gap = cash - (roll cost + dividend)")
    for y in range(2011, 2023):
        s = str(y)
        g = lambda x: 100 * ((1 + x[s]).prod() - 1)
        k, d, c = 100 * b[s].mean(), 100 * dy[s].sum(), g(pd.Series(D.rc, D.cal))
        print(f"{y}  {g(r.ret):7.2f} {g(tri):7.2f} {g(r.ret) - g(tri):6.2f} | {k:6.2f} {d:6.2f} {c:6.2f} => {c - k - d:6.2f}")
    print("correlation of daily returns", round(float(np.corrcoef(r.ret, tri)[0, 1]), 4))
    x = C.index_close(["NIFTY 50 FUTURES TR INDEX"]).close.astype(float)
    e = C.index_close(["NIFTY 50 FUTURES INDEX"]).close.astype(float)
    n = (1 + fut).cumprod()
    for nm, q in (("FUTURES TR INDEX", x), ("FUTURES INDEX", e)):
        k = q.index.intersection(r.index)
        q, z = q[k], n.reindex(k)
        yr = (k[-1] - k[0]).days / 365.25
        w = (1 + r.ret).cumprod().reindex(k)
        cg = lambda s: 100 * ((s.iloc[-1] / s.iloc[0]) ** (1 / yr) - 1)
        print(f"NIFTY 50 {nm} {k[0]:%Y-%m} on: official {cg(q):.2f}% a year, ours without cash {cg(z):.2f}%, with cash {cg(w):.2f}%, "
              f"daily corr {q.pct_change(fill_method=None).corr(z.pct_change()):.4f}")


def b():
    """One option cycle and one stock-future trade rebuilt from the raw rows with plain arithmetic."""
    t = pd.read_parquet(C.OUT / "trades_S4.parquet")
    o = C.load_nopt()
    o = o[o.date.isin(set(t.entry_date) | set(t.exit_date)) & (o.cp == "P")]
    f = C.load_fut()
    f = f[f.kind == "STK"]
    nav = pd.read_parquet(C.OUT / "nav_dev/S4__base.parquet")
    for tid in (t[t.entry_date >= "2020-02-25"].trade_id.iloc[0], t[t.entry_date >= "2016-06-01"].trade_id.iloc[0]):
        g = t[t.trade_id == tid].sort_values("side")
        en, ex = g.entry_date.iloc[0], g.exit_date.iloc[0]
        E = nav.equity[:en].iloc[-2]
        spot = C.nifty().px[en]
        z = o[o.date == en]
        exp = z.expiry[z.expiry.dt.strftime("%Y-%m") == g.contract.iloc[0]].max()
        px = lambda d, k: float(o[(o.date == d) & (o.expiry == exp) & (o.strike == k) & (o.cp == "P")].c.iloc[0])
        ks, kl = g.short.iloc[0], g.long.iloc[0]
        credit = px(en, ks) - px(en, kl)
        q = int(0.06 * E // ((ks - kl - credit) * 0.165 * E / spot))
        u = q * 0.165 * E / spot
        gross = u * (credit - (px(ex, ks) - px(ex, kl)))
        cost = 0.0
        for p, buy in ((px(en, ks), 0), (px(en, kl), 1), (px(ex, ks), 1), (px(ex, kl), 0)):
            v = p * u
            cost += v * 0.0003503 * 1.18 + v * 0.000001 + v * (0.00003 if buy else 0.0015) + max(1, 0.01 * p) * u + 23.6
        print(f"S4 {en:%Y-%m-%d} to {ex:%Y-%m-%d} expiry {exp:%Y-%m-%d}: sell {ks:.0f}P {px(en, ks)} buy {kl:.0f}P {px(en, kl)}, {q} spreads, {u:.3f} units; exit "
              f"{px(ex, ks)} / {px(ex, kl)}. By hand gross {gross:,.2f} cost {cost:,.2f} net {gross - cost:,.2f} | engine {g.gross.sum():,.2f} {g.cost.sum():,.2f} {g.net.sum():,.2f}")
    t = pd.read_parquet(C.OUT / "trades_S14.parquet")
    nav = pd.read_parquet(C.OUT / "nav_dev/S14__base.parquet")
    s = t[(t.kind == "STK") & (t.price_factor == 1)]
    n = s.groupby("trade_id").size()
    tid = n[n == 2].index[len(n[n == 2]) // 2]
    g = s[s.trade_id == tid].sort_values("entry_date")
    gross = cost = 0
    for x in g.itertuples():
        E = nav.equity[:x.entry_date].iloc[-2]
        r = f[f.symbol == x.symbol]
        r = r[r.expiry.dt.strftime("%Y-%m") == x.contract].set_index("date")
        p0 = r.o[x.entry_date] if x.entry_reason == "signal" else r.c[x.entry_date]
        p1 = r.c[x.exit_date]
        u = 0.0635 * E / p0
        gross += x.side * u * (p1 - p0)
        for p, buy in ((p0, x.side > 0), (p1, x.side < 0)):
            cost += u * p * ((0.0000173 + 0.000001) * 1.18 + 0.0004 + (0.00002 if buy else 0.0005)) + 23.6
        print(f"S14 {x.symbol} {'long' if x.side > 0 else 'short'} {x.contract} {x.entry_date:%Y-%m-%d} at {p0} -> {x.exit_date:%Y-%m-%d} at {p1}, {u:.3f} units ({x.exit_reason})")
    print(f"    by hand gross {gross:,.2f} cost {cost:,.2f} net {gross - cost:,.2f} | engine {g.gross.sum():,.2f} {g.cost.sum():,.2f} {g.net.sum():,.2f}")


def _trunc(day):
    C.END = pd.Timestamp(day)                                                # earlier than the lock, never later
    R.load_data()
    out = {}
    for t, (cls, _, _) in R.TRIALS.items():
        bk = X.Book(R.D, roll=1 if t == "S7" else 2)
        r = bk.run(cls())
        out[t] = r.ret, dict(bk.orders), dict(bk.sorders)
    return day, out


def c():
    """Signals, orders and NAV from data cut at a date must equal the full run stopped at that date."""
    days = ["2013-12-31", "2015-03-31", "2017-06-30", "2018-09-21", "2020-03-20", "2021-12-31"]
    with mp.get_context("spawn").Pool(6) as pool:
        res = pool.map(_trunc, days, chunksize=1)
    D = R.D
    for day, out in res:
        i = int(np.searchsorted(D.cal, pd.Timestamp(day), side="right") - 1)
        line = []
        for t, (cls, _, _) in R.TRIALS.items():
            bk = X.Book(D, roll=1 if t == "S7" else 2)
            r = bk.run(cls(), stop=i)
            q, o, so = out[t]
            dif = (r.ret - q).abs()
            same = o == bk.orders and so.keys() == bk.sorders.keys() and all(abs(so[k] - bk.sorders[k]) < 1 for k in so)
            line.append(f"{t} {'ok' if dif.max() < 1e-9 and same and len(q) == len(r) else f'DIFF nav {dif.max():.1e} from {dif[dif > 1e-9].index.min()} orders same {same}'}({len(o) + len(so)})")
        print(day, "|", ", ".join(line))


def d():
    """Futures held through a split and a bonus, against the raw prices and the cash share."""
    act = C.load_actions()
    f = C.load_fut()
    e = C.load_eq(["symbol", "c", "f"])
    seen = set()
    for t in ("S14", "S15", "S13"):
        x = pd.read_parquet(C.OUT / f"trades_{t}.parquet")
        x = x[(x.kind == "STK") & (x.price_factor < 0.9)]
        for r in x.itertuples():
            k = act[(act.id == r.id) & (act.xd > r.entry_date) & (act.xd <= r.exit_date) & (act.f != 1)]
            if len(k) != 1 or k.kind.iloc[0].split("+")[0] not in ("split", "bonus") or k.kind.iloc[0].split("+")[0] in seen:
                continue
            seen.add(k.kind.iloc[0].split("+")[0])
            z = f[f.symbol == r.symbol]
            z = z[z.expiry.dt.strftime("%Y-%m") == r.contract].set_index("date").sort_index()
            q = e[(e.id == r.id)].set_index("date").sort_index()
            xd = k.xd.iloc[0]
            p = z.index[z.index < xd][-1]
            print(f"{t} {r.symbol} {k.kind.iloc[0]} factor {k.f.iloc[0]:.4f} on {xd:%Y-%m-%d}: {'long' if r.side > 0 else 'short'} {r.entry_date:%Y-%m-%d} at {r.entry_price} -> "
                  f"{r.exit_date:%Y-%m-%d} at {r.exit_price}; settle {z.settle[p]} -> {z.settle[xd]}, cash {q.c[p]} -> {q.c[xd]}")
            u = r.units * r.price_factor                                     # units before the split
            hand = r.side * u * (r.exit_price / k.f.iloc[0] - r.entry_price)
            print(f"    units {u:.2f} -> {r.units:.2f}; gross by hand {hand:,.2f}, engine {r.gross:,.2f}; naive (no factor) would be {r.side * u * (r.exit_price - r.entry_price):,.2f}")


def _chain(d):
    f = [("ts", ">=", (d + pd.Timedelta(hours=14)).to_pydatetime()), ("ts", "<=", (d + pd.Timedelta(hours=15, minutes=15)).to_pydatetime())]
    m = pd.read_parquet(MIN.format(d.year), columns=["ts", "expiry", "strike", "option_type", "close"], filters=f)
    m["expiry"] = pd.to_datetime(m.expiry)
    return m.sort_values("ts").groupby(["expiry", "strike", "option_type"]).close.last().unstack()


def _pick(ce, pe, T):
    """-0.25 and -0.10 delta strikes under the S4 rule, forward from put-call parity."""
    j = pd.concat([ce, pe], axis=1, keys=["C", "P"]).dropna()
    j = j[j.index % 100 == 0]
    at = j.loc[(j.C - j.P).abs().sort_values().index[:3]]
    F = float((at.index + at.C - at.P).mean())
    k, p = pe.index[(pe.index % 100 == 0) & (pe.index < F * 1.02)].to_numpy(float), None
    p = pe.loc[k].to_numpy(float)
    dl = -X.put_px(F, k, T, 0.05, X.put_iv(F, k, T, 0.05, p))[1]
    return k[np.nanargmin(abs(dl - 0.25))], k[np.nanargmin(abs(dl - 0.10))]


def e():
    """Closing prices against the 15:15 minute chain, 2020-2022. The minute files carry only the front expiry, so the monthly chain is
    absent on every S4 entry day: exits are compared directly, strike choice on the front weekly chain of the same entry days."""
    t = pd.read_parquet(C.OUT / "trades_S4.parquet")
    t = t[(t.entry_date >= "2020-01-01")]
    o = C.load_nopt()
    o = o[(o.contracts > 0) & (o.o > 0)]
    r = []
    for g in (x for _, x in t[t.exit_reason != "open at end"].groupby("trade_id")):
        d, y = g.exit_date.iloc[0], g.contract.iloc[0]
        m = _chain(d)
        ex = [v for v in m.index.get_level_values(0).unique() if v.strftime("%Y-%m") == y]
        s, l = g[g.side == -1].iloc[0], g[g.side == 1].iloc[0]
        q = m.loc[max(ex)].PE if ex else pd.Series(dtype=float)
        r.append((d, s.exit_price, l.exit_price, q.get(s.strike, np.nan), q.get(l.strike, np.nan), s.units, s.net + l.net))
    x = pd.DataFrame(r, columns=["exit", "s", "l", "s1515", "l1515", "u", "net"]).dropna()
    dif = (x.s1515 - x.l1515) - (x.s - x.l)
    print(f"exits: {len(x)} of {len(r)} cycles in the minute data; spread value 15:15 less booked close: mean {dif.mean():+.2f} points, median {dif.median():+.2f}, "
          f"range {dif.min():+.1f} to {dif.max():+.1f}; total effect Rs {-(dif * x.u).sum():,.0f} against Rs {x.net.sum():,.0f} net")
    r = []
    for d in sorted(t.entry_date.unique()):
        d = pd.Timestamp(d)
        m = _chain(d)
        ex = m.index.get_level_values(0).max()
        z = o[(o.date == d) & (o.expiry == ex)].pivot(index="strike", columns="cp", values="c")
        T = max((ex - d).days, 1) / 365
        r.append((d, *_pick(z.C.dropna(), z.P.dropna(), T), *_pick(m.loc[ex].CE.dropna(), m.loc[ex].PE.dropna(), T)))
    x = pd.DataFrame(r, columns=["d", "s", "l", "s1515", "l1515"])
    ds, dl = (x.s1515 - x.s).abs() / 100, (x.l1515 - x.l).abs() / 100
    print(f"strike choice on the front weekly chain, {len(x)} entry days: short same strike {(ds == 0).sum()}, within one {(ds <= 1).sum()}; "
          f"long same {(dl == 0).sum()}, within one {(dl <= 1).sum()}; mean signed shift {((x.s1515 - x.s) / 100).mean():+.2f} / {((x.l1515 - x.l) / 100).mean():+.2f} strikes")


if __name__ == "__main__":
    R.load_data()
    for k in sys.argv[1:] or "abcde":
        print(f"--- ({k}) {globals()[k].__doc__}")
        globals()[k]()
