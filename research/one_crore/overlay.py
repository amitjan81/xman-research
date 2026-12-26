"""Drawdown-control study (DRAWDOWN.md v3, frozen). Overlays on the always-invested books S8u, S9u and S11u, 2021-01 to 2026-12.

  ONE_CRORE_FINAL=1 ./capped.sh 20G python overlay.py            -> out/overlay_*.csv and a short printout
  ... overlay.py verify     -> one O3 switch and one O7 stop by hand, full ledger replay, O1 against the frozen S8
  ... overlay.py lookahead  -> signals recomputed from data cut at 6 dates (slow)
  ... overlay.py observe    -> what weakened before the falls, with false alarms (description only)

Shadow = the frozen run of engine.py. Actual book = exposure x shadow holdings: it copies the shadow's fills, scaled by k = exposure x actual
equity / shadow equity. k is set anew when the overlay changes, when the book itself rebalances and (static match) at each month-end.
Readings of unclear points: CHANGES.md, lines tagged [D].
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
import collections
import multiprocessing as mp
import pathlib
import pickle
import sys
import time

import numpy as np
import pandas as pd

import common as C
import engine as G
import run_equity as R

BOOKS = ["S8u", "S9u", "S11u"]
D0 = pd.Timestamp("2020-12-31")                          # signal day before the window; first trade 2021-01-01
WORKERS, PLACEBOS, MINSHIFT = 10, 1000, 63
OV = ["O3", "O4", "O6", "O7", "O8"]
NEIGHBOURS = {"O4": [0.12, 0.18], "O6": [0.08, 0.12], "O7": [0.20, 0.30], "O8": [0.08, 0.12]}
BASE = {"O4": 0.15, "O6": 0.10, "O7": 0.25, "O8": 0.10}
BK = {}                                                  # book name -> Book, inherited by forked workers


# ---------------------------------------------------------------- shadow book
class Book:
    """The frozen run from 2020-12-31 on, cut down to the names it ever holds."""

    def __init__(self, m, name, cr):
        self.name = name
        kw = R.specs()[name][1]
        dec, K = R.ranked(m, **kw)
        i0, a = R.start(m), int(m.days.get_indexer([D0])[0])
        T, N = len(m.days), len(m.ids)
        Q, OUT = np.zeros((T - a, K, N)), np.zeros((T - a, K, N), bool)
        ent = {}

        def spy(i, s):
            dec(i, s)
            if i >= a:
                Q[i - a], OUT[i - a] = s.qty, (s.qty > 0) & (s.sell >= s.qty * 0.999)
                ent.setdefault("e", s.entry.copy())
        d, tr = G.simulate(m, spy, cr, i0, K, cap=0.01)
        d.attrs = {}
        self.full = d                                    # shadow returns since 2011: O4 and O8 read them
        E = C.CAPITAL * (1 + d.ret).cumprod()
        use = np.flatnonzero((Q > 0).any((0, 1)))
        use = np.union1d(use, [m.merge[j][0] for j in use if j in m.merge]).astype(int)
        pos = {j: x for x, j in enumerate(use)}
        self.F = np.zeros((T - a, K, len(use)))          # shadow fills, shares, + buy - sell
        t = tr[tr.side.isin(["buy", "sell"]) & (tr.date > D0)]
        np.add.at(self.F, (m.days.get_indexer(t.date) - a, t.tranche.to_numpy(int), [pos[j] for j in np.searchsorted(m.ids, t.id.to_numpy().astype(str))]),
                  np.where(t.side == "buy", t.qty, -t.qty))
        self.days, self.K, self.n, self.sym, self.ids = m.days[a:], K, len(use), m.sym[use], m.ids[use]
        self.Q, self.out = Q[:, :, use], OUT[:, :, use]
        self.ES = E.reindex(self.days).to_numpy()
        self.cr = cr[a:]
        s = slice(a, T)
        self.c, self.px, self.adj, self.cumf = m.c[s][:, use], m.px[s][:, use], m.adj[s][:, use], m.F[s][:, use]
        self.f, self.div, self.idle = m.f[s][:, use], m.div[s][:, use], m.idle[s][:, use]
        self.ok = (m.traded & ~m.lock)[s][:, use]
        prev = slice(a - 1, T - 1)
        with np.errstate(all="ignore"):
            self.room = np.nan_to_num(0.01 * m.med[prev][:, use]) / self.px
        self.rank = m.rank[prev][:, use]
        one = np.ones(self.rank.shape)
        self.cb, self.cs = C.stock_cost(one, True, self.rank), C.stock_cost(one, False, self.rank)      # rates; Rs 15.34 a sale is added on top
        self.merge = {pos[j]: (pos[v[0]], *v[1:]) for j, v in m.merge.items() if j in pos}
        assert not [j for j in use if j in m.cash_exit and m.idle[-1, j] >= G.VANISH], "cash exits are not needed in this window"
        self.ca = (self.f != 1) | (self.div != 0)
        me = np.zeros(T, bool)
        me[m.me] = True
        self.me = me[a:]
        mon = self.days.month
        self.reb = np.column_stack([self.me & np.isin(mon, list(g)) for g in kw["months"]])
        # highest close of each holding spell up to the start day
        self.high0 = np.full((K, self.n), -np.inf)
        for k in range(K):
            for x in np.flatnonzero(self.Q[0, k] > 0):
                self.high0[k, x] = np.nanmax(m.adj[ent["e"][k, use[x]]: a + 1, use[x]])
        self.Qs, self.Fs = self.Q.sum(1), self.F.sum(1)
        self.ma50 = pd.DataFrame(m.adj[:, use]).rolling(50, min_periods=50).mean().to_numpy()[s]
        self.cash = pd.Series(self.cr, self.days)


# ---------------------------------------------------------------- actual book
def actual(b, e=None, reset=None, stop=None, checks=None, forced=None, start=C.CAPITAL, log=False, seed=None):
    """e[t] = exposure decided at close t, traded at t+1. reset[t] = also restore the weights at close t (static match).
    stop = O7 distance with checks[t] = weekly check days; forced = {t: number} sells that many random held names instead (placebo)."""
    T, n, K = len(b.days), b.n, b.K
    e = np.ones(T) if e is None else e
    o7 = stop is not None or forced is not None
    rng = np.random.default_rng(seed) if forced is not None else None
    k = e[0] * start / b.ES[0]
    qty, pend = k * b.Qs[0], np.zeros(n)
    cash = start - qty @ np.nan_to_num(b.c[0])
    E, ex, tu, co = np.full(T, start), np.zeros(T), np.zeros(T), np.zeros(T)
    ex[0] = 1 - cash / start
    mask, high = np.ones((K, n)), b.high0.copy()
    todo, stops, trades, divs = [], [], [], np.zeros(T)

    def close(t):
        """Signals at close t. Returns True if the whole book is set anew at t+1."""
        nonlocal high, todo
        todo = []
        if o7:
            held = (b.Q[t] > 0) & (mask > 0)
            if t:
                high = np.where(held, np.maximum(np.where(np.isfinite(high), high, -np.inf), b.adj[t]), -np.inf)
            live = held & ~b.out[t]
            if stop is not None and checks[t]:
                todo = [tuple(x) for x in np.argwhere(live & (b.adj[t] <= (1 - stop) * high))]
            elif forced is not None and forced.get(t):
                x = np.argwhere(live)
                todo = [tuple(v) for v in x[rng.permutation(len(x))[: forced[t]]]]
            for q in np.flatnonzero(b.reb[t]):
                mask[q] = 1                               # the tranche's scheduled rebalance: stopped names may return
            for q, j in todo:
                mask[q, j] = 0
                stops.append((t, q, j))
        return bool(b.reb[t].any() or (t and e[t] != e[t - 1]) or (reset is not None and reset[t]))
    fresh = close(0)
    if fresh:
        k = e[0] * start / b.ES[0]
    for t in range(1, T):
        cash *= 1 + b.cr[t]
        a = np.flatnonzero((qty > 0) & b.ca[t])
        if len(a):
            qty[a] /= b.f[t, a]
            pend[a] /= b.f[t, a]
            divs[t] = qty[a] @ b.div[t, a]
            cash += divs[t]
        for j in np.flatnonzero((qty > 0) & (b.idle[t] >= G.VANISH)):
            assert j in b.merge, (b.name, b.sym[j])
            x, r, pref = b.merge[j]
            if np.isnan(b.c[t, x]):
                continue
            cash += qty[j] * pref
            if log:
                trades.append((t, j, "convert_out", qty[j], b.c[t, j], 0.0))
                trades.append((t, x, "convert_in", qty[j] * r, b.c[t, x], 0.0))
            qty[x] += qty[j] * r
            pend[x] += pend[j] * r
            qty[j] = pend[j] = 0
        if o7:
            for j in np.flatnonzero((b.idle[t] == G.VANISH)):
                if j in b.merge:                          # a stopped name stays stopped under its successor
                    mask[:, b.merge[j][0]] = np.minimum(mask[:, b.merge[j][0]], mask[:, j])
            want, move = (mask * b.Q[t]).sum(0), (mask * b.F[t]).sum(0)
        else:
            want, move = b.Qs[t], b.Fs[t]
        if fresh:
            d = k * want - qty
        else:
            d = k * move - pend
            for q, j in todo:
                d[j] -= k * (b.Q[t, q, j] - b.F[t, q, j])
            d = np.where(want > 0, d, -qty)
        pend[:] = 0
        p = b.px[t]
        j = np.flatnonzero((d < 0) & (qty > 0))
        traded = 0.0
        if len(j):
            s = np.minimum(-d[j], qty[j])
            s = np.where(s * b.c[t, j] < 1, 0, s)
            q = np.where(b.ok[t, j], np.minimum(s, np.nan_to_num(b.room[t, j])), 0.0)
            pend[j] = s - q
            g = q > 0
            j, q = j[g], q[g]
            v = q * p[j]
            fee = v * b.cs[t, j] + 15.34
            cash += (v - fee).sum()
            qty[j] -= q
            z = j[qty[j] * p[j] < 1]
            qty[z] = pend[z] = 0
            traded += v.sum()
            co[t] += fee.sum()
            if log:
                trades += [(t, x, "sell", y, p[x], w) for x, y, w in zip(j, q, fee)]
        j = np.flatnonzero((d > 0) & b.ok[t])
        if len(j):
            q = np.minimum(d[j], np.nan_to_num(b.room[t, j]))
            g = q * p[j] >= 1
            j, q = j[g], q[g]
            v = q * p[j]
            need = (v * (1 + b.cb[t, j])).sum()
            if len(j):
                z = min(1.0, max(cash, 0.0) / need)
                q, v = q * z, v * z
                fee = v * b.cb[t, j]
                cash -= (v + fee).sum()
                qty[j] += q
                traded += v.sum()
                co[t] += fee.sum()
                if log:
                    trades += [(t, x, "buy", y, p[x], w) for x, y, w in zip(j, q, fee)]
        h = np.flatnonzero(qty > 0)
        E[t] = cash + qty[h] @ b.c[t, h]
        ex[t], tu[t] = 1 - cash / E[t], traded / E[t - 1]
        co[t] /= E[t - 1]
        fresh = close(t)
        if fresh:
            k = e[t] * E[t] / b.ES[t]
    r = np.zeros(T)
    r[1:] = E[1:] / E[:-1] - 1
    return {"ret": r, "E": E, "ex": ex, "tu": tu, "co": co, "stops": stops, "trades": trades, "div": divs / np.r_[start, E[:-1]], "qty": qty}


# ---------------------------------------------------------------- scores
def quick(r, c, yrs):
    """CAGR, cash CAGR, worst fall, ulcer index, Martin. r, c exclude the start day."""
    n = np.cumprod(1 + r)
    dd = n / np.maximum(np.maximum.accumulate(n), 1.0) - 1
    g, cc, u = n[-1] ** (1 / yrs) - 1, np.prod(1 + c) ** (1 / yrs) - 1, np.sqrt((dd ** 2).mean())
    return g, cc, dd.min(), u, (g - cc) / u


def years(b):
    return (b.days[-1] - b.days[1]).days / 365.25


def score(b, x, switches=None):
    r, c, Y = x["ret"][1:], b.cr[1:], years(b)
    g, cc, dd, u, mt = quick(r, c, Y)
    m = C.monthly_excess(pd.DataFrame({"ret": r, "cash": c}, b.days[1:]))
    return {"cagr": g, "excess": g - cc, "vol": m.std() * 12 ** .5, "sharpe": m.mean() / m.std() * 12 ** .5, "maxdd": dd, "ulcer": u, "martin": mt,
            "calmar": (g - cc) / -dd, "exposure": x["ex"][1:].mean(), "switches": switches, "turnover": x["tu"][1:].sum() / Y, "cost": x["co"][1:].sum() / Y}


def falls():
    f = pd.read_csv(C.OUT / "falls.csv", parse_dates=["peak", "low", "recovered"])
    return f


def leave_out(b, x):
    """Martin ratio with the sessions from each peak to its recovery (or the end) removed."""
    out = []
    for p, q in zip(falls().peak, falls().recovered.fillna(b.days[-1])):
        keep = ((b.days <= p) | (b.days > q))[1:]
        out.append(quick(x["ret"][1:][keep], b.cr[1:][keep], years(b) * keep.mean())[4])
    return np.array(out)


# ---------------------------------------------------------------- signals: arrays over ALL sessions, exposure decided at that close
def weekly_days(days, wd):
    """Last session on or before each calendar weekday wd (0 = Monday)."""
    w = pd.date_range(days[0], days[-1], freq="D")
    w = w[w.weekday == wd]
    f = np.zeros(len(days), bool)
    f[np.searchsorted(days, w, side="right") - 1] = True
    return f


def monthly_days(m, back, left=4):
    """The session `back` places before each month's last session. left = sessions still to come in the unfinished last month (28-31 Dec 2026)."""
    ends = list(m.me)
    if ends[-1] != len(m.days) - 1:
        ends.append(len(m.days) - 1 + left)
    f = np.zeros(len(m.days) + left, bool)
    f[[x - back for x in ends if x >= back]] = True
    return f[: len(m.days)]


def hold(target, check, start=1.0):
    """Take the target on check days, keep it otherwise."""
    return pd.Series(np.where(check, target, np.nan)).ffill().fillna(start).to_numpy()


class Signals:
    def __init__(self, m):
        self.m = m
        ok = m.elig & (m.rank <= 500)
        r = np.where(ok[:-1], m.ret[1:], np.nan)
        self.broad = np.cumprod(1 + np.r_[0.0, np.nan_to_num(np.nanmean(np.clip(r, -0.9, 3), axis=1))])      # same as falls.broad()
        ma = pd.DataFrame(m.adj).rolling(200, min_periods=200).mean().to_numpy()
        use = ok & np.isfinite(ma)
        with np.errstate(all="ignore"):
            self.breadth = (use & (m.adj > ma)).sum(1) / use.sum(1)
        self.b200 = self.broad > pd.Series(self.broad).rolling(200).mean().to_numpy()
        self.b50 = self.broad > pd.Series(self.broad).rolling(50).mean().to_numpy()
        self.votes = (m.tf.astype(int) + self.b200 + (self.breadth > 0.5)) / 3

    def o1(self, back):
        return hold(self.m.tf.astype(float), monthly_days(self.m, back))

    def o3(self, wd):
        return hold(self.votes, weekly_days(self.m.days, wd))

    def o4(self, ret, wd, target=0.15):
        """ret = shadow daily returns on all sessions (nan before the book starts)."""
        vol = pd.Series(ret).rolling(60).std().to_numpy() * 252 ** .5
        want, cur, out = np.minimum(1, target / vol), np.nan, np.ones(len(ret))
        for i, c in enumerate(weekly_days(self.m.days, wd)):
            if c and np.isfinite(want[i]) and not abs(want[i] - cur) < 0.10 - 1e-12:
                cur = want[i]
            out[i] = 1.0 if np.isnan(cur) else cur
        return out

    def o6(self, drop=0.10):
        x, half, since, out = self.broad, False, 0, np.ones(len(self.broad))
        for i in range(60, len(x)):
            if half and self.b50[i]:
                half, since = False, i
            elif not half and x[i] <= (1 - drop) * x[max(since, i - 59): i + 1].max():
                half = True
            out[i] = 0.5 if half else 1.0
        return out

    def o8(self, ret, drop=0.10):
        n = np.cumprod(1 + np.nan_to_num(ret))
        top, half, at, out = 1.0, False, 0, np.ones(len(n))
        for i in range(len(n)):
            top = max(top, n[i])
            if half and (n[i] >= 0.95 * top or i - at >= 126):
                if n[i] < 0.95 * top:
                    top = n[i]
                half = False
            elif not half and n[i] <= (1 - drop) * top:
                half, at = True, i
            out[i] = 0.5 if half else 1.0
        return out


def build(end=None):
    """Market, books and signals. end cuts all data first (look-ahead test)."""
    if end is not None:
        C.END = pd.Timestamp(end)
    m = G.Market(C.load_eq())
    cr = C.cash_returns(m.days).to_numpy()
    return m, cr


def paths(sig, b, a):
    """All exposure paths of a book from the start day: {(overlay, check day, value): array}."""
    ret = b.full.ret.reindex(sig.m.days).to_numpy()
    P = {("O1", q, None): sig.o1(q) for q in range(20)}
    for d in range(5):
        P["O3", d, None] = sig.o3(d)
        for v in [0.15, *NEIGHBOURS["O4"]]:
            P["O4", d, v] = sig.o4(ret, d, v)
    for v in [0.10, *NEIGHBOURS["O6"]]:
        P["O6", 0, v] = sig.o6(v)
        P["O8", 0, v] = sig.o8(ret, v)
    return {k: v[a:] for k, v in P.items()}


# ---------------------------------------------------------------- jobs
WK = {}                                                  # weekday -> check flags in the window
PATH = {}                                                # book -> paths


def static(b, target):
    """Constant exposure, reset at each month-end, whose realised average equals target."""
    n, x = target / actual(b)["ex"][1:].mean(), None
    for _ in range(6):
        n = min(n, 1.0)
        x = actual(b, np.full(len(b.days), n), b.me)
        got = x["ex"][1:].mean()
        if abs(got - target) < 1e-5:
            break
        n *= target / got
    x["n"] = n
    return x


def job(a):
    bn, o, d, v = a
    b = BK[bn]
    if o == "O0":
        x = actual(b)
        return a, x, None, score(b, x, 0.0), None, leave_out(b, x), None
    if o == "O7":
        x = actual(b, stop=v, checks=WK[d])
        sw = len(x["stops"]) / years(b)
    else:
        e = PATH[bn][o, d, v]
        x = actual(b, e)
        sw = (np.diff(e) != 0).sum() / years(b)
    s = static(b, x["ex"][1:].mean())
    return a, x, s, score(b, x, sw), {**score(b, s, 12.0), "n": s["n"]}, leave_out(b, x), leave_out(b, s)


def placebo(a):
    bn, o, d, v, kind, arg = a
    b = BK[bn]
    if o == "O7":
        x = actual(b, forced=arg, seed=kind)
    else:
        x = actual(b, np.roll(PATH[bn][o, d, v], kind))
    return quick(x["ret"][1:], b.cr[1:], years(b))[4], x["ex"][1:].mean()


# ---------------------------------------------------------------- tables
def median_row(rows):
    """The run whose Martin ratio is in the middle (the lower of the two middle ones when the number is even)."""
    r = sorted(rows, key=lambda a: a[3]["martin"])
    return r[(len(r) - 1) // 2]


def window(r, days, p, q):
    k = (days > p) & (days <= q)
    return float(np.prod(1 + r[k]) - 1)


def fall_table(b, runs, o0):
    """runs: {overlay: (x, s, path or None)}. Return of O0, overlay and static match over each fall."""
    out = []
    for i, f in falls().iterrows():
        end = b.days[-1] if pd.isna(f.recovered) else f.recovered
        for o, (x, s, _) in runs.items():
            row = {"book": b.name, "overlay": o, "fall": i + 1}
            for nm, q in (("low", f.low), ("recovery", end)):
                for w, y in (("O0", o0), ("overlay", x), ("static", s)):
                    row[f"{w}_to_{nm}"] = window(y["ret"], b.days, f.peak, q)
            out.append(row)
    return out


def story_table(b, runs, o0, broad):
    """When each overlay acted in each fall, and how much of the fall had already happened at the first cut (close of the trade day)."""
    out, n0 = [], np.cumprod(1 + o0["ret"])
    for i, f in falls().iterrows():
        end = b.days[-1] if pd.isna(f.recovered) else f.recovered
        p, l, r = (b.days.get_loc(d) for d in (f.peak, f.low, end))
        for o, (x, s, e) in runs.items():
            row = {"book": b.name, "overlay": o, "fall": i + 1, "exposure_at_peak": x["ex"][p] / o0["ex"][p]}
            if e is None:
                z = [t for t, *_ in x["stops"] if p < t <= r]
                cut = z[0] if z else None
                row["cuts"] = len(z)
                row["cuts_to_low"] = sum(t <= l for t in z)
                back = None
            else:
                dn = [t for t in range(p + 1, r + 1) if e[t] < e[t - 1]]
                up = [t for t in range(p + 1, len(e)) if e[t] > e[t - 1]]
                cut = dn[0] if dn else None
                row["cuts"], row["cuts_to_low"] = len(dn), sum(t <= l for t in dn)
                back = next((t for t in up if cut is not None and t > cut), None)
            if cut is not None and cut + 1 < len(b.days):
                t = cut + 1                               # trade day
                row.update(first_cut_signal=b.days[cut].date(), sessions_after_peak=cut - p, before_low=cut < l,
                           broad_fall_done=(broad[t] / broad[p] - 1) / (broad[l] / broad[p] - 1), broad_at_cut=broad[t] / broad[p] - 1,
                           book_at_cut=n0[t] / n0[p] - 1, book_at_low=n0[l] / n0[p] - 1)
            if back is not None and back + 1 < len(b.days):
                row.update(first_raise_signal=b.days[back].date(), broad_since_cut=broad[back + 1] / broad[cut + 1] - 1, book_since_cut=n0[back + 1] / n0[cut + 1] - 1)
            row["exposure_fall"], row["exposure_rebound"] = x["ex"][p + 1: l + 1].mean(), x["ex"][l + 1: r + 1].mean() if r > l else np.nan
            w = lambda y, u, v: float(np.prod(1 + y["ret"][u + 1: v + 1]) - 1)
            row["O0_fall"], row["saved_vs_O0"], row["saved_vs_static"] = w(o0, p, l), w(x, p, l) - w(o0, p, l), w(x, p, l) - w(s, p, l)
            row["O0_rebound"], row["rebound_vs_O0"], row["rebound_vs_static"] = w(o0, l, r), w(x, l, r) - w(o0, l, r), w(x, l, r) - w(s, l, r)
            row["net_vs_O0"], row["net_vs_static"] = w(x, p, r) - w(o0, p, r), w(x, p, r) - w(s, p, r)
            out.append(row)
    return out


# ---------------------------------------------------------------- tax: FIFO lots (same rules as risk.py)
# Copied from risk.py, not imported: importing it loads the whole price panel, 2 GB in every worker (this exhausted the machine once).
SLAB, ST, LT, EXEMPT = 0.312, 0.208, 0.13, 125_000             # all with 4% cess; no surcharge


class Taxman:
    """One investor, one financial year at a time. Losses carried 8 years. b: rupee buckets incl. 'int' (liquid fund = slab short-term gain, s.50AA)."""

    def __init__(self):
        self.st, self.lt, self.biz = [], [], []                # (year, amount)

    def year(self, b, fy, commit=True, arb=None):
        """arb: share of the parked cash that counts as long-term when it sits in an arbitrage fund (None = liquid fund)."""
        g = {"slab": b["st_slab"], "st": b["st_eq"], "lto": b["lt_other"], "lta": b["lt_eq"], "oth": max(b["div"], 0.0)}
        if arb is None:
            g["slab"] += b["int"]
        else:
            g["st"] += b["int"] * (1 - arb)
            g["lta"] += b["int"] * arb
        old = lambda q: [x for x in q if fy - x[0] <= 8]
        S, L, Z = old(self.st), old(self.lt), old(self.biz)

        def use(loss, keys):
            """Set a loss off against positive amounts, highest rate first; return what is left."""
            for k in keys:
                z = min(loss, max(g[k], 0.0))
                g[k] -= z
                loss -= z
            return loss

        def eat(pool, keys):
            return [(y, r) for y, a in pool if (r := use(a, keys)) > 1]
        now_s = -min(g["slab"], 0) - min(g["st"], 0)
        g["slab"], g["st"] = max(g["slab"], 0), max(g["st"], 0)
        now_l = -min(g["lto"], 0) - min(g["lta"], 0)
        g["lto"], g["lta"] = max(g["lto"], 0), max(g["lta"], 0)
        now_l = use(now_l, ["lto", "lta"])
        now_s = use(now_s, ["slab", "st", "lto", "lta"])
        f = b["fno"]
        now_b = 0.0
        if f < 0:
            now_b = use(-f, ["oth", "slab", "st", "lto", "lta"])
            f = 0.0
        L = eat(L, ["lto", "lta"])
        S = eat(S, ["slab", "st", "lto", "lta"])
        g["biz"] = f
        Z = eat(Z, ["biz"])
        if commit:
            self.st, self.lt, self.biz = S + [(fy, now_s)] * int(now_s > 1), L + [(fy, now_l)] * int(now_l > 1), Z + [(fy, now_b)] * int(now_b > 1)
        return SLAB * (g["slab"] + g["oth"] + g["biz"]) + ST * g["st"] + LT * (g["lto"] + max(g["lta"] - EXEMPT, 0.0))


def after_tax(b, kw):
    """CAGR after tax, unfinished year accrued; and if everything is sold on the last day. The start holdings count as bought on 2020-12-31."""
    x = actual(b, log=True, **kw)
    T, c0 = len(b.days), kw.get("start", C.CAPITAL)
    first = x["trades"]
    q0 = kw["e"][0] if kw.get("e") is not None else 1.0
    book = collections.defaultdict(collections.deque)
    for j in np.flatnonzero(b.Qs[0] > 0):
        q = q0 * c0 / b.ES[0] * b.Qs[0, j]
        if q > 0:
            book[j].append([0, q * b.cumf[0, j], q * b.c[0, j]])
    g = {k: np.zeros(T) for k in ("st_eq", "lt_eq")}
    long = lambda t, t0: "lt_eq" if (b.days[t] - b.days[t0]).days > 365 else "st_eq"
    moved = []
    for t, j, side, q, p, fee in first:
        u, v = q * b.cumf[t, j], q * p
        stt = 0.001 * v if side in ("buy", "sell") else 0.0
        if side == "buy":
            book[j].append([t, u, v + fee - stt])
        elif side == "convert_in":
            tot = sum(z[1] for z in moved)
            book[j].extend([z[0], u * z[1] / tot, z[2]] for z in moved)
        else:
            left, take = u, []
            while left > 1e-9 * u and book[j]:
                z = book[j][0]
                w = min(1.0, left / z[1])
                take.append([z[0], z[1] * w, z[2] * w])
                left -= z[1] * w
                if w > 1 - 1e-12:
                    book[j].popleft()
                else:
                    book[j][0] = [z[0], z[1] * (1 - w), z[2] * (1 - w)]
            assert left < 1e-5 * u, (b.name, b.sym[j], left / u)
            if side == "convert_out":
                moved = take
                continue
            for z in take:
                g[long(t, z[0])][t] += (v - fee + stt) * z[1] / u - z[2]
    un = {"st_eq": 0.0, "lt_eq": 0.0}
    for j, q in book.items():
        for z in q:
            un[long(T - 1, z[0])] += z[1] / b.cumf[-1, j] * b.c[-1, j] - z[2]
    gap = sum(z[1] / b.cumf[-1, j] * b.c[-1, j] for j, q in book.items() for z in q) - x["E"][-1] * x["ex"][-1]
    assert abs(gap) < 50 * b.n, gap
    prev = np.r_[c0, x["E"][:-1]]
    fy = b.days.year + (b.days.month >= 4)
    man, V, y, paid = Taxman(), c0, collections.Counter(), 0.0
    asd = lambda y: {k: y.get(k, 0.0) for k in ("st_eq", "lt_eq", "st_slab", "lt_other", "div", "fno", "int")}
    for t in range(1, T):
        for k in g:
            y[k] += V * g[k][t] / prev[t]
        y["div"] += V * x["div"][t]
        y["int"] += V * (1 - x["ex"][t - 1]) * b.cr[t]
        V *= 1 + x["ret"][t]
        if t + 1 < T and fy[t + 1] != fy[t]:
            tax = man.year(asd(y), fy[t])
            V, paid, y = V - tax, paid + tax, collections.Counter()
    Y, last = years(b), V / x["E"][-1]
    net = V - man.year(asd(y), fy[-1], commit=False)
    z = collections.Counter(y)
    for k in un:
        z[k] += un[k] * last
    sold = V - man.year(asd(z), fy[-1], commit=False)
    return {"cagr_after_tax": (net / c0) ** (1 / Y) - 1, "cagr_after_tax_if_sold": (sold / c0) ** (1 / Y) - 1, "tax_paid_rs": paid + V - net}


def taxjob(a):
    bn, o, d, v, n = a
    b = BK[bn]
    if o == "O0":
        return a, after_tax(b, {})
    if n is not None:
        return a, after_tax(b, {"e": np.full(len(b.days), n), "reset": b.me})
    return a, after_tax(b, {"stop": v, "checks": WK[d]} if o == "O7" else {"e": PATH[bn][o, d, v]})


# ---------------------------------------------------------------- main
def prepare():
    """Load everything. OVERLAY_CACHE = optional pickle, for development only."""
    global BK, PATH, WK
    p = os.environ.get("OVERLAY_CACHE")
    if p and pathlib.Path(p).exists():
        BK, PATH, WK, side = pickle.load(open(p, "rb"))
        return side
    m, cr = build()
    sig, a = Signals(m), int(m.days.get_indexer([D0])[0])
    BK = {n: Book(m, n, cr) for n in BOOKS}
    PATH = {n: paths(sig, BK[n], a) for n in BOOKS}
    WK = {d: weekly_days(m.days, d)[a:] for d in range(5)}
    side = {"broad": sig.broad[a:], "breadth": sig.breadth[a:], "votes": sig.votes[a:], "tf": m.tf[a:], "b200": sig.b200[a:], "b50": sig.b50[a:]}
    if p:
        pickle.dump((BK, PATH, WK, side), open(p, "wb"))
    return side


def piece(name, fn, js, chunk):
    """Run one piece of work and keep its result on disk; a finished piece is skipped after an interruption (only with OVERLAY_CACHE set)."""
    c = os.environ.get("OVERLAY_CACHE")
    f = pathlib.Path(f"{c}.parts") / f"{name}.pkl" if c else None
    if f and f.exists():
        old, r = pickle.load(open(f, "rb"))
        if old == js:
            return r
    t = time.time()
    with mp.get_context("fork").Pool(WORKERS, maxtasksperchild=20) as p:
        r = p.map(fn, js, chunksize=chunk)
    if f:
        f.parent.mkdir(exist_ok=True)
        pickle.dump((js, r), open(f, "wb"))
    print(f"{name}: {len(js)} jobs, {time.time() - t:.0f}s", flush=True)
    return r


def main():
    t0 = time.time()
    side = prepare()
    reg = []
    for n, b in BK.items():
        f = pd.read_parquet(C.OUT / f"nav_final/{n}__base.parquet").ret["2021-01-01":].to_numpy()
        x, y = actual(b, start=b.ES[0]), actual(b)
        reg.append({"book": n, "max_daily_gap_own_size": np.abs(x["ret"][1:] - f).max(), "end_gap_own_size": x["E"][-1] / b.ES[-1] - 1,
                    "max_daily_gap_1cr": np.abs(y["ret"][1:] - f).max(), "end_gap_1cr": (y["E"][-1] / C.CAPITAL) / (b.ES[-1] / b.ES[0]) - 1})
    reg = pd.DataFrame(reg)
    reg.to_csv(C.OUT / "overlay_regression.csv", index=False)
    assert reg.max_daily_gap_own_size.max() < 1e-12, "O0 does not reproduce the frozen returns"
    js = [(n, "O0", 0, None) for n in BOOKS] + [(n, *k) for n in BOOKS for k in PATH[n]]
    js += [(n, "O7", d, v) for n in BOOKS for d in range(5) for v in [0.25, *NEIGHBOURS["O7"]]]
    main_, O0 = collections.defaultdict(list), {}
    res = [r for n in BOOKS for r in piece(f"runs_{n}", job, [j for j in js if j[0] == n], 2)]
    for r in res:
        if r[0][1] == "O0":
            O0[r[0][0]] = r
        else:
            main_[r[0][0], r[0][1], r[0][3]].append(r)
    pick = {k: median_row(v) for k, v in main_.items()}
    std = {(n, o): pick[n, o, BASE.get(o)] for n in BOOKS for o in ["O1", *OV]}

    # placebos on the median check day
    pr, keys = [], []
    for n in BOOKS:
        for q, o in enumerate(["O1", *OV]):
            _, _, d, v = std[n, o][0]
            rng = np.random.default_rng([2026, BOOKS.index(n), q])
            if o == "O7":
                c = dict(collections.Counter(t for t, *_ in std[n, o][1]["stops"]))
                pj = [(n, o, d, v, s, c) for s in range(PLACEBOS)]
            else:
                pj = [(n, o, d, v, int(s), None) for s in rng.choice(np.arange(MINSHIFT, len(BK[n].days) - MINSHIFT + 1), PLACEBOS, replace=False)]
            pr += piece(f"placebo_{n}_{o}", placebo, pj, 25)
            keys += [(n, o)] * PLACEBOS
    tj = [(n, "O0", 0, None, None) for n in BOOKS]
    for (n, o), r in std.items():
        tj += [(*r[0], None), (*r[0], r[4]["n"])]
    tax = dict(piece("tax", taxjob, tj, 1))
    P = pd.DataFrame({"book": [k[0] for k in keys], "overlay": [k[1] for k in keys], "martin": [x[0] for x in pr], "exposure": [x[1] for x in pr]})
    P.round(5).to_csv(C.OUT / "overlay_placebo_runs.csv", index=False)

    # all runs
    rows = []
    for r in res:
        n, o, d, v = r[0]
        z = {"book": n, "overlay": o, "check_day": d, "value": v, "median_day": o == "O0" or pick[n, o, v][0] == r[0], "frozen_value": v == BASE.get(o)}
        z.update(r[3])
        if r[4]:
            z.update({f"static_{k}": w for k, w in r[4].items() if k != "switches"})
        rows.append(z)
    A = pd.DataFrame(rows)
    A.round(6).to_csv(C.OUT / "overlay_runs.csv", index=False)

    # pass table
    out, lo, pas = [], [], []
    for (n, o), r in std.items():
        s0, s, st = O0[n][3], r[3], r[4]
        pc = 100 * (P[(P.book == n) & (P.overlay == o)].martin < s["martin"]).mean()
        wins = r[5] > r[6]
        for i in range(6):
            lo.append({"book": n, "overlay": o, "fall_removed": i + 1, "O0": O0[n][5][i], "martin": r[5][i], "static": r[6][i], "beats_static": wins[i]})
        c = {"a": -s["maxdd"] <= 0.75 * -s0["maxdd"], "b": s0["cagr"] - s["cagr"] <= 0.02, "c": s["martin"] > st["martin"], "e": wins.sum() >= 5}
        t, ts, t0_ = tax[(*r[0], None)], tax[(*r[0], st["n"])], tax[n, "O0", 0, None, None]
        pas.append({"book": n, "overlay": o, "check_day": r[0][2], "fall_cut": 1 - s["maxdd"] / s0["maxdd"], "cagr_cost": s0["cagr"] - s["cagr"],
                    "martin": s["martin"], "static_martin": st["martin"], "placebo_pct": pc, "loo_wins": int(wins.sum()), **c, "book_passes_abce": all(c.values())})
        out.append({"book": n, "overlay": o, "check_day": r[0][2], **{f"O0_{k}": s0[k] for k in ("cagr", "maxdd", "martin", "calmar")}, **s,
                    **{f"static_{k}": st[k] for k in ("n", "cagr", "maxdd", "martin", "calmar", "exposure", "turnover", "cost")}, "placebo_pct": pc,
                    "placebo_median_martin": P[(P.book == n) & (P.overlay == o)].martin.median(),
                    "at_cagr": t["cagr_after_tax"], "at_cagr_sold": t["cagr_after_tax_if_sold"], "O0_at_cagr": t0_["cagr_after_tax"], "O0_at_cagr_sold": t0_["cagr_after_tax_if_sold"],
                    "static_at_cagr": ts["cagr_after_tax"], "static_at_cagr_sold": ts["cagr_after_tax_if_sold"]})
    M, L, S = pd.DataFrame(out), pd.DataFrame(lo), pd.DataFrame(pas)
    M.round(6).to_csv(C.OUT / "overlay_results.csv", index=False)
    L.round(4).to_csv(C.OUT / "overlay_leave_one_out.csv", index=False)
    S.round(5).to_csv(C.OUT / "overlay_pass_by_book.csv", index=False)
    ov = []
    for o in ["O1", *OV]:
        s = S[S.overlay == o]
        d = s.placebo_pct.median()
        ov.append({"overlay": o, **{k: int(s[k].sum()) for k in "abc"}, "d_median_pct": d, "d": d >= 98, "e": int(s.e.sum()), "books_passing_abce": int(s.book_passes_abce.sum()),
                   "median_martin_gain": (s.martin - s.static_martin).median(), "PASS": bool(s.book_passes_abce.sum() >= 2 and d >= 98) if o != "O1" else "comparator"})
    V = pd.DataFrame(ov)
    V.round(4).to_csv(C.OUT / "overlay_pass.csv", index=False)

    # falls
    ft, sy = [], []
    for n in BOOKS:
        runs = {o: (std[n, o][1], std[n, o][2], None if o == "O7" else PATH[n][std[n, o][0][1:]]) for o in ["O1", *OV]}
        ft += fall_table(BK[n], runs, O0[n][1])
        sy += story_table(BK[n], runs, O0[n][1], side["broad"])
    pd.DataFrame(ft).round(5).to_csv(C.OUT / "overlay_falls.csv", index=False)
    pd.DataFrame(sy).round(5).to_csv(C.OUT / "overlay_story.csv", index=False)
    N = {}
    for n in BOOKS:
        d = {"O0": O0[n][1]["ret"]}
        for o in ["O1", *OV]:
            d[o], d[f"{o}_static"], d[f"{o}_exposure"] = std[n, o][1]["ret"], std[n, o][2]["ret"], std[n, o][1]["ex"]
        N[n] = pd.DataFrame(d, BK[n].days)[1:]
    pd.concat(N, names=["book", "date"]).round(7).to_csv(C.OUT / "overlay_daily.csv")
    pd.set_option("display.width", 250, "display.max_columns", 50)
    print(reg.to_string(), "\n", V.round(3).to_string(), "\n", S.round(3).to_string())
    print(f"{len(js)} real runs, {len(pr)} placebos, {time.time() - t0:.0f}s")


# ---------------------------------------------------------------- verification
def chosen():
    """{(book, overlay): check day} of the median runs."""
    r = pd.read_csv(C.OUT / "overlay_results.csv")
    return {(a, b): int(c) for a, b, c in zip(r.book, r.overlay, r.check_day)}


def ledger(b, x, raw, start_scale):
    """Replays a run from its trade log with raw exchange prices only. Returns equity, cash and shares by day."""
    qty = {b.ids[j]: start_scale * b.Qs[0, j] for j in np.flatnonzero(b.Qs[0] > 0)} if start_scale else {}
    last = {i: raw[i].c[: b.days[0]].iloc[-1] for i in qty}
    cash = C.CAPITAL - sum(q * last[i] for i, q in qty.items())
    by = collections.defaultdict(list)
    for z in x["trades"]:
        by[z[0]].append(z)
    E, H, S = np.zeros(len(b.days)), np.zeros(len(b.days)), {0: dict(qty)}
    E[0], H[0] = C.CAPITAL, cash
    for t in range(1, len(b.days)):
        d = b.days[t]
        cash *= 1 + b.cr[t]
        for i in list(qty):
            z = raw[i]
            if d in z.index:
                qty[i] /= z.f[d]
                cash += qty[i] * z["div"][d]
        for _, j, side, q, p, _ in by[t]:
            i = b.ids[j]
            if side in ("convert_in", "convert_out"):
                qty[i] = qty.get(i, 0.0) + (q if side == "convert_in" else -q)
                if side == "convert_out":
                    cash += q * b.merge[j][2]
            else:
                z = raw[i].loc[d]
                p = z.value / z.vol
                slip = {1: 0.0010, 2: 0.0015, 3: 0.0030}[1 if b.rank[t, j] <= 100 else 2 if b.rank[t, j] <= 200 else 3]
                fee = q * p * (0.001 + 0.0000317 * 1.18 + slip + (0.00015 if side == "buy" else 0)) + (15.34 if side == "sell" else 0)
                cash += (1 if side == "sell" else -1) * q * p - fee
                qty[i] = qty.get(i, 0.0) + (q if side == "buy" else -q)
            if qty[i] * p < 1.01:
                qty.pop(i)
        for i in qty:
            if d in raw[i].index:
                last[i] = raw[i].c[d]
            elif i not in last:
                last[i] = raw[i].c[:d].iloc[-1]
        E[t], H[t], S[t] = cash + sum(q * last[i] for i, q in qty.items()), cash, dict(qty)
    return E, H, S


def audit_stops(b, x, S, raw, check, show, dist=0.25):
    """Recomputes each spell's highest close from the ledger's holdings and raw closes; compares the stops with the engine's list (one tranche)."""
    real, high, mine = {(t, b.ids[j]) for t, _, j in x["stops"]}, {}, set()
    adj = {i: (z.c / z.f.cumprod()).reindex(b.days, method="ffill").to_numpy() for i, z in raw.items()}
    first = {i: b.high0[0, int(np.flatnonzero(b.ids == i)[0])] / b.adj[0, int(np.flatnonzero(b.ids == i)[0])] * adj[i][0] for i in S[0]}
    note, gone = "", set()
    for t in range(len(b.days)):
        high = {i: max(high.get(i, first.get(i, -1.0) if t == 0 else -1.0), adj[i][t]) for i in S[t]}
        gone &= set(S[t])                                 # stopped but locked: still on its way out
        if check[t]:
            for i in S[t]:
                if i not in gone and not b.out[t, 0, int(np.flatnonzero(b.ids == i)[0])] and adj[i][t] <= (1 - dist) * high[i]:
                    mine.add((t, i))
                    gone.add(i)
        if (t, show[1]) == show:
            note = f"; shown stop: close / highest close of the spell = {adj[show[1]][t] / high[show[1]]:.4f}"
    return f"{len(mine)} stops by hand, {len(real)} in the engine, {len(mine ^ real)} differ{note}"


def verify():
    """One switch of O3 and one stop of O7 (book S8u) worked out from raw prices, and the whole runs replayed from their logs."""
    prepare()
    b, ch, out = BK["S8u"], chosen(), []
    eq = C.load_eq(["symbol", "c", "value", "vol", "f", "div"])
    raw = {i: x.drop_duplicates("date", keep="last").set_index("date").sort_index() for i, x in eq[eq.id.isin(b.ids)].groupby("id")}
    for o in ("O3", "O7"):
        d = ch["S8u", o]
        e = np.ones(len(b.days)) if o == "O7" else PATH["S8u"][o, d, None]
        x = actual(b, log=True, stop=0.25, checks=WK[d]) if o == "O7" else actual(b, e, log=True)
        E, H, S = ledger(b, x, raw, e[0] * C.CAPITAL / b.ES[0])
        print(o, "whole run replayed: largest equity gap Rs", round(np.abs(E - x["E"]).max(), 4), "| end equity", round(E[-1], 2))
        if o == "O3":
            t = next(i for i in range(100, len(e)) if e[i] < e[i - 1] and e[i] > 0 and not b.reb[i].any()) + 1
            k = e[t - 1] * E[t - 1] / b.ES[t - 1]
            want = {b.ids[j]: k * b.Qs[t, j] for j in np.flatnonzero(b.Qs[t] > 0)}
        else:
            t, _, j = next(z for z in x["stops"] if z[0] > 100 and not b.reb[z[0]].any())
            t += 1
            print("  stop:", b.sym[j], "signal", b.days[t - 1].date(), "close", round(b.c[t - 1, j], 2))
            want = {**{i: q for i, q in S[t - 1].items()}, b.ids[j]: 0.0}
            print("  every weekly check audited from raw closes:", audit_stops(b, x, S, raw, WK[d], (t - 1, b.ids[j])))
        cash, tot, fees = H[t - 1] * (1 + b.cr[t]), 0.0, 0.0
        for i in sorted(set(want) | set(S[t - 1])):
            z, j = raw[i].loc[b.days[t]], int(np.flatnonzero(b.ids == i)[0])
            have = S[t - 1].get(i, 0.0) / z.f
            cash += have * z["div"]
            q, p = want.get(i, 0.0) - have, z.value / z.vol
            if abs(q) * p < 1:
                continue
            slip = 0.0010 if b.rank[t, j] <= 100 else 0.0015 if b.rank[t, j] <= 200 else 0.0030
            fee = abs(q) * p * (0.001 + 0.0000317 * 1.18 + slip + (0.00015 if q > 0 else 0)) + (15.34 if q < 0 else 0)
            cash -= q * p + fee
            tot, fees = tot + abs(q) * p, fees + fee
            out.append({"overlay": o, "trade_day": b.days[t].date(), "symbol": z.symbol, "shares_before": have, "shares_after": want.get(i, 0.0), "price": p, "value": q * p, "fee": fee})
        val = sum(want.get(i, 0.0) * raw[i].c[b.days[t]] for i in want)
        print(f"  {b.days[t].date()}: exposure {e[t-2]:.2f} -> {e[t-1]:.2f}; by hand traded {tot:,.2f} fees {fees:,.2f} cash {cash:,.2f} equity {cash+val:,.2f}")
        print(f"              engine  traded {x['tu'][t]*x['E'][t-1]:,.2f} fees {x['co'][t]*x['E'][t-1]:,.2f} cash {x['E'][t]*(1-x['ex'][t]):,.2f} equity {x['E'][t]:,.2f}")
    pd.DataFrame(out).round(4).to_csv(C.OUT / "overlay_reconcile.csv", index=False)
    # O1 on S8u against the frozen S8: same exposure days, different re-entry basket (S8 picks afresh, O1 buys back the shadow holdings)
    x = actual(b, PATH["S8u"]["O1", 0, None])
    f = pd.read_parquet(C.OUT / "nav_final/S8__base.parquet")[str(b.days[1].date()):]
    on, ex = PATH["S8u"]["O1", 0, None], x["ex"][1:]
    gap = pd.Series(np.log1p(x["ret"][1:]) - np.log1p(f.ret.to_numpy()), b.days[1:])
    print("O1 (month-end) v frozen S8: growth", np.prod(1 + x["ret"]).round(4), np.prod(1 + f.ret).round(4), "| days invested differ", int(((ex > 0.01) != (f.exposure.to_numpy() > 0.01)).sum()))
    up = [i for i in range(1, len(on)) if on[i] > on[i - 1]]
    for i in up:
        q = next(j for j in range(i + 1, len(on)) if b.reb[j].any()) if b.reb[i + 1:].any() else len(on) - 1
        print("  re-entry", b.days[i].date(), "to next rebalance", b.days[q].date(), "log gap", round(gap.iloc[i:q + 1].sum(), 4))
        gap.iloc[i:q + 1] = 0
    print("  gap outside those spells", round(gap.sum(), 5), "largest day", round(gap.abs().max(), 6))
    d = pd.read_csv(C.OUT / "overlay_results.csv")
    print("static match: largest exposure gap to the overlay", (d.exposure - d.static_exposure).abs().max())


CUTS = ["2021-12-20", "2022-06-30", "2023-03-28", "2024-03-13", "2025-03-03", "2026-10-23"]


def cutjob(end):
    full = BK["S8u"].days
    m, cr = build(end)
    sig, a = Signals(m), int(m.days.get_indexer([D0])[0])
    left = int(((full > m.days[-1]) & (full.to_period("M") == m.days[-1].to_period("M"))).sum())
    glob = globals()
    old = glob["monthly_days"]
    glob["monthly_days"] = lambda mm, back: old(mm, back, left)      # sessions left in the month: known from the published calendar
    n, bad, gap = 0, [], 0.0
    for name in BOOKS:
        b = Book(m, name, cr)
        T = len(b.days)
        P = paths(sig, b, a)
        for k, v in P.items():
            n += 1
            g = np.abs(v - PATH[name][k][:T]).max()
            gap = max(gap, g)
            if g > 1e-9:
                bad.append((end, name, k, g))
        for d in range(5):
            n += 1
            wk = weekly_days(m.days, d)[a:]
            # the last session may stand in for a weekday still to come, so it is compared only where both calendars agree
            x, y = actual(b, stop=0.25, checks=wk), actual(BK[name], stop=0.25, checks=WK[d])
            f = lambda q, z: [(t, k_, z.ids[j]) for t, k_, j in q["stops"] if t < T - 1]
            if f(x, b) != f(y, BK[name]) or np.abs(x["ret"][:T] - y["ret"][:T]).max() > 1e-12:
                bad.append((end, name, "O7", d))
    return end, n, bad, gap


def lookahead():
    prepare()
    with mp.get_context("fork").Pool(2, maxtasksperchild=1) as p:
        for end, n, bad, gap in p.imap(cutjob, CUTS, chunksize=1):
            print(end, f"{n} signal paths compared, {len(bad)} differ by more than 1e-9 (largest gap {gap:.1e})", bad[:4], flush=True)


# ---------------------------------------------------------------- observation only: what weakened before the falls
def observe():
    side = prepare()
    F, rows, alarms, los = falls(), [], [], []
    for n, b in BK.items():
        T = len(b.days)
        held = b.Qs > 0
        below = np.where(held.any(1), (held & (b.adj < b.ma50)).sum(1) / np.maximum(held.sum(1), 1), np.nan)
        r = b.full.ret.reindex(b.full.index)
        v20 = (r.rolling(20).std() * 252 ** .5).reindex(b.days).to_numpy()
        nav = np.cumprod(np.r_[1.0, 1 + b.full.ret[b.days[1:]].to_numpy()])
        pnl = np.zeros((T, b.n))
        with np.errstate(all="ignore"):
            pnl[1:] = np.nan_to_num(b.Qs[:-1] * ((b.c[1:] + b.div[1:]) / b.f[1:] - b.c[:-1])) / b.ES[:-1, None]
        br, x = side["breadth"], side["broad"]
        S = {"breadth": br, "breadth_change_20d": np.r_[np.full(20, np.nan), br[20:] - br[:-20]], "own_vol_20d": v20, "holdings_below_50d": below}
        for i, f in F.iterrows():
            p, l = b.days.get_loc(f.peak), b.days.get_loc(f.low)
            q = next(t for t in range(p, l + 1) if x[t] <= 0.95 * x[p])
            u = max(p - 20, 0)
            row = {"book": n, "fall": i + 1, "minus5_day": b.days[q].date(), "sessions_to_minus5": q - p, "book_20d_before": nav[p] / nav[u] - 1,
                   "book_below_own_high_at_peak": nav[p] / nav[: p + 1].max() - 1, "book_first5": nav[q] / nav[p] - 1}
            for k, s in S.items():
                worst = np.nanmin if k.startswith("breadth") else np.nanmax
                row.update({f"{k}_20d_before": s[u], f"{k}_at_peak": s[p], f"{k}_worst_before": worst(s[u: p + 1]), f"{k}_at_minus5": s[q], f"{k}_usual": np.nanmedian(s)})
            rows.append(row)
            for nm, s_, e_ in (("20 sessions before", u, p), ("first 5 points", p, q)):
                c = pnl[s_ + 1: e_ + 1].sum(0)
                j = np.argsort(c)[:5]
                los.append({"book": n, "fall": i + 1, "when": nm, "losers": ", ".join(f"{b.sym[z]} {100 * c[z]:+.1f}" for z in j if c[z] < 0),
                            "top5_share_of_losses": c[j][c[j] < 0].sum() / c[c < 0].sum(), "names_down": (c < 0).sum() / max((c != 0).sum(), 1)})
        R_ = pd.DataFrame([z for z in rows if z["book"] == n])
        near, infall, rebound = np.zeros(T, bool), np.zeros(T, bool), np.zeros(T, bool)
        for _, f in F.iterrows():
            p, l = b.days.get_loc(f.peak), b.days.get_loc(f.low)
            near[max(p - 20, 0): p + 1] = True
            infall[p + 1: l + 1] = True
            rebound[l + 1: T if pd.isna(f.recovered) else b.days.get_loc(f.recovered) + 1] = True
        for k, s in S.items():
            if n != "S8u" and k.startswith("breadth"):
                continue                                  # a market series: the same for every book
            for basis, col in (("worst of the 20 sessions before the peak", "worst_before"), ("after the first 5 points", "at_minus5")):
                lvl = R_[f"{k}_{col}"].median()
                on = s <= lvl if k.startswith("breadth") else s >= lvl
                ev, lastt = [], -99
                for t in np.flatnonzero(on):
                    if t - lastt > 20:
                        ev.append(t)
                    lastt = t
                kinds = ["before a peak" if near[t] else "during a fall" if infall[t] else "after a low" if rebound[t] else "false" for t in ev]
                hit = sum(bool(on[max(b.days.get_loc(f.peak) - 20, 0): b.days.get_loc(f.peak) + 1].any()) for _, f in F.iterrows())
                alarms.append({"book": "market" if k.startswith("breadth") else n, "sign": k, "level_from": basis, "level": lvl, "peaks_with_sign": hit, "episodes": len(ev), "start_before_peak": kinds.count("before a peak"),
                               "start_during_fall": kinds.count("during a fall"), "start_after_low": kinds.count("after a low"), "false_alarms": kinds.count("false"), "days_on_share": on.mean(),
                               "days_on_share_quiet": on[~near & ~infall & ~rebound].mean(), "days_on_share_before_peaks": on[near].mean()})
    for nm, z in (("overlay_warning", rows), ("overlay_false_alarms", alarms), ("overlay_leading_losers", los)):
        pd.DataFrame(z).round(4).to_csv(C.OUT / f"{nm}.csv", index=False)
    print(pd.DataFrame(alarms).round(3).to_string())
    trips()


def trips():
    """Every cut and re-entry of the median runs: what the full book did between the two trade days (up = whipsaw), and what stopped stocks did next."""
    ch, out, st, F = chosen(), [], [], falls()
    for n, b in BK.items():
        nav = b.ES
        for o in ["O1", "O3", "O4", "O6", "O8"]:
            e = PATH[n][o, ch[n, o], BASE.get(o)]
            t = 1
            for t in np.flatnonzero(np.diff(e) < 0) + 1:
                up = next((q for q in range(t + 1, len(e)) if e[q] > e[t]), None)
                u, v = min(t + 1, len(e) - 1), len(e) - 1 if up is None else min(up + 1, len(e) - 1)
                f = [i + 1 for i, z in F.iterrows() if z.peak <= b.days[t] <= z.low]
                out.append({"book": n, "overlay": o, "cut": b.days[t].date(), "raise": None if up is None else b.days[up].date(), "from": e[t - 1], "to": e[t], "sessions": v - u,
                            "in_fall": f[0] if f else 0, "book_meanwhile": nav[v] / nav[u] - 1, "whipsaw": nav[v] > nav[u]})
        x = actual(b, stop=0.25, checks=WK[ch[n, "O7"]])
        for t, k, j in x["stops"]:
            q = next((i for i in range(t + 1, len(b.days)) if b.reb[i, k]), len(b.days) - 1)
            u, v = min(t + 1, len(b.days) - 1), min(q + 1, len(b.days) - 1)
            f = [i + 1 for i, z in F.iterrows() if z.peak <= b.days[t] <= z.low]
            st.append({"book": n, "signal": b.days[t].date(), "symbol": b.sym[j], "sessions_to_rebalance": v - u, "in_fall": f[0] if f else 0,
                       "stock_after_stop": b.adj[v, j] / b.adj[u, j] - 1, "book_after_stop": nav[v] / nav[u] - 1})
    a, z = pd.DataFrame(out), pd.DataFrame(st)
    a.round(4).to_csv(C.OUT / "overlay_round_trips.csv", index=False)
    z.round(4).to_csv(C.OUT / "overlay_stops.csv", index=False)
    print(a.groupby(["overlay", "book"]).agg(cuts=("cut", "size"), in_a_fall=("in_fall", lambda q: (q > 0).sum()), whipsaws=("whipsaw", "sum"), mean_book=("book_meanwhile", "mean"), median_sessions=("sessions", "median")).round(3).to_string())
    print(z.groupby("book").agg(stops=("symbol", "size"), in_a_fall=("in_fall", lambda q: (q > 0).sum()), stock_after=("stock_after_stop", "mean"), median_after=("stock_after_stop", "median"), book_after=("book_after_stop", "mean"),
                                 share_up=("stock_after_stop", lambda q: (q > 0).mean())).round(3).to_string())


if __name__ == "__main__":
    assert C.FINAL, "set ONE_CRORE_FINAL=1 (the main study's final run is over)"
    {"main": main, "verify": verify, "lookahead": lookahead, "observe": observe}[sys.argv[1] if len(sys.argv) > 1 else "main"]()
