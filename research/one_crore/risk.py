"""Risk manager: combined books, scaling, stress, tax (DESIGN.md v2, M12-M14 and M19-M21). Reads the finished final run, never re-runs it.

  ONE_CRORE_FINAL=1 python risk.py      -> out/risk_*.csv and a short printout

Books: A = S8 S2b S1 (the frozen rule's choice), B = A + S11u, C = B + S7, D = B + S5.
frozen   = risk weights from 2011-2022, book = cash + k x sum(w x sleeve excess), weights held constant (daily).
fixed    = round rupee weights, no leverage, sleeves drift and are reset once a year on the first session of April.
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "4")
import collections
import multiprocessing as mp

import numpy as np
import pandas as pd

import common as C

assert C.FINAL, "set ONE_CRORE_FINAL=1 (the final run is over)"
NAV = C.OUT / "nav_final"
SLEEVES = ["S8", "S11u", "S2b", "S1", "S7", "S5"]
BOOKS = {"A": ["S8", "S2b", "S1"], "B": ["S8", "S11u", "S2b", "S1"], "C": ["S8", "S11u", "S2b", "S1", "S7"], "D": ["S8", "S11u", "S2b", "S1", "S5"]}
PRE = slice("2011-01-01", "2022-12-31")
PER = {"2011-2022": PRE, "2023-2026": slice("2023-01-01", "2026-12-24"), "2011-2026": slice("2011-01-01", "2026-12-24")}
LIMIT, PATHS, YEARS = 0.15, 10_000, 8


# ---------------------------------------------------------------- sleeves
def raw(t, mode="base"):
    return pd.read_parquet(NAV / f"{t}__{mode}.parquet")


CASH = raw("S8").cash
DAYS = CASH.index
NIFTY = C.nifty().tri.reindex(DAYS, method="ffill").pct_change()
NIFTY.iloc[0] = C.nifty().tri[: DAYS[0]].pct_change().iloc[-1]


def excess(t, mode="base"):
    """Daily sleeve return less cash. S5 and S7 skip 7 sessions with no F&O file; the move sits in their next session."""
    d = raw(t, mode)
    return (d.ret - d.cash).reindex(DAYS).fillna(0.0)


def funded(t, mode="base"):
    """Share of the sleeve's capital that sits in stocks or ETFs. The rest earns the liquid-fund rate."""
    d = raw(t, mode)
    return (d.exposure if "exposure" in d else d.stock).reindex(DAYS).ffill()


def stats(ret, cash, k=None):
    """DESIGN M15 metrics plus worst calendar year (full years and the part-year 2026)."""
    d = pd.DataFrame({"ret": ret, "cash": cash})
    yrs = (d.index[-1] - d.index[0]).days / 365.25
    g = (1 + d).prod() ** (1 / yrs) - 1
    m = C.monthly_excess(d)
    mr = (1 + d.ret).groupby(d.index.to_period("M")).prod() - 1
    y = (1 + d.ret).groupby(d.index.year).prod() - 1
    return {"cagr": g.ret, "cash": g.cash, "excess": g.ret - g.cash, "vol": m.std() * 12 ** .5, "sharpe": m.mean() / m.std() * 12 ** .5,
            "maxdd": C.maxdd(d.ret), "worst_month": mr.min(), "worst_year": y.min(), "worst_year_is": int(y.idxmin())}


# ---------------------------------------------------------------- risk weights (M19)
def monthly(x):
    return (1 + x).groupby(x.index.to_period("M")).prod() - 1


def mexcess(t, mode="base"):
    e = excess(t, mode)
    return monthly(e + CASH) - monthly(CASH)


def risk_table(modes=None):
    """Sleeve risk = max(volatility, monthly 95% CVaR x sqrt(12)/2.06) and correlation with NIFTY in its down months, 2011-2022."""
    n = monthly(NIFTY)[:"2022-12"]
    rows = {}
    for t in SLEEVES:
        m = mexcess(t, (modes or {}).get(t, "base"))[:"2022-12"]
        tail = -m.nsmallest(int(np.ceil(0.05 * len(m)))).mean() * 12 ** .5 / 2.06
        dn = n < 0
        rows[t] = {"vol": m.std() * 12 ** .5, "cvar_risk": tail, "risk": max(m.std() * 12 ** .5, tail), "corr_down": m[dn].corr(n[dn])}
    r = pd.DataFrame(rows).T
    r["crash"] = r.corr_down > 0.5
    return r


def risk_weights(names, R):
    """Equal risk, then crash-correlated sleeves together capped at half of the risk. Capital weights add to 1."""
    share = pd.Series(1 / len(names), names)
    cr = R.crash[names].astype(bool)
    if cr.any() and not cr.all() and share[cr].sum() > 0.5:
        share[cr] *= 0.5 / share[cr].sum()
        share[~cr] *= 0.5 / share[~cr].sum()
    w = share / R.risk[names]
    return w / w.sum()


# ---------------------------------------------------------------- tax: realised gains by lot
EQ_ETF = {"NIFTYBEES", "JUNIORBEES"}
LISTED_OTHER = {"GOLDBEES", "MON100"}
B = ["st_eq", "lt_eq", "st_slab", "lt_other", "div", "fno"]    # buckets; liquid-fund income is added at book level


def bucket(sym, etf, days):
    lt = days > 365
    if not etf or sym in EQ_ETF:
        return "lt_eq" if lt else "st_eq"
    if sym in LISTED_OTHER:
        return "lt_other" if lt else "st_slab"
    return "st_slab"                                             # gilt ETF: always slab


def lots(t, d=None, tr=None):
    """FIFO lots for a cash sleeve -> daily bucket gains as a share of the previous day's sleeve equity, open lots, reconciliation gap.
    Slippage and fees are in the cost; STT is not deductible from capital gains."""
    d = raw(t) if d is None else d
    E = C.CAPITAL * (1 + d.ret).cumprod()
    Ep = E.shift(1).fillna(C.CAPITAL)
    tr = pd.read_parquet(C.OUT / f"trades_final_{t}.parquet") if tr is None else tr
    etf = t in ("S1", "S2a", "S2b")
    stt = 0.0 if etf else 0.001
    book, out, moved, pure = collections.defaultdict(collections.deque), [], None, 0.0
    for r in tr.itertuples():
        u, c = r.qty * r.adj, stt * r.value
        if r.side == "buy":
            book[r.id].append([r.date, u, r.value + r.cost - c, c])
            continue
        if r.side == "convert_in":                               # keeps the old buying dates and cost
            tot = sum(x[1] for x in moved)
            for x in moved:
                book[r.id].append([x[0], u * x[1] / tot, x[2], x[3]])
            continue
        left, take = u, []
        q = book[r.id]
        while left > 1e-9 * u and q:
            x = q[0]
            z = min(1.0, left / x[1])
            take.append([x[0], x[1] * z, x[2] * z, x[3] * z])
            left -= x[1] * z
            if z >= 1 - 1e-12:
                q.popleft()
            else:
                q[0] = [x[0], x[1] * (1 - z), x[2] * (1 - z), x[3] * (1 - z)]
        assert left < 1e-6 * u, (t, r)
        if r.side == "convert_out":
            moved = take
            continue
        c = c if r.side == "sell" else 0.0
        net = r.value - r.cost + c
        for x in take:
            gain = net * x[1] / u - x[2]
            pure += gain - c * x[1] / u - x[3]
            out.append((r.date, bucket(r.symbol, etf, (r.date - x[0]).days), gain))
    g = pd.DataFrame(out, columns=["date", "b", "gain"]).pivot_table(index="date", columns="b", values="gain", aggfunc="sum")
    g = g.reindex(index=DAYS, columns=B).fillna(0.0)
    cash_in = ((1 - d.exposure.shift(1).fillna(0)) * d.cash * Ep).sum()
    g["div"] = d["div"] * Ep
    basis = sum(x[2] + x[3] for q in book.values() for x in q)
    last = E.iloc[-1] * d.exposure.iloc[-1]
    gap = (E.iloc[-1] - C.CAPITAL) - (pure + (last - basis) + cash_in + g["div"].sum())
    # unrealised gain at the end, split by holding period at sleeve level using each lot's last price
    px = {}
    e = C.load_eq(["id", "symbol", "c", "f"])
    lt_ = tr.groupby("id").date.last()
    if etf:
        px = {i: C.etf(i).c.iloc[-1] for i in book}
        ad = {i: tr[tr.id == i].adj.iloc[-1] * C.etf(i).f[lt_[i]:].iloc[1:].prod() for i in book}
    else:
        e = e[e.id.isin([i for i, q in book.items() if q])].sort_values("date")
        px = e.groupby("id").c.last()[lambda x: x.index.isin(e.id[e.date >= DAYS[-20]])].to_dict()
        ad = {i: tr[tr.id == i].adj.iloc[-1] * x.f[x.date > lt_[i]].prod() for i, x in e.groupby("id")}
    un = collections.Counter()
    for i, q in book.items():
        for x in q:
            if i in px:
                un[bucket(i, etf, (DAYS[-1] - x[0]).days)] += x[1] / ad[i] * px[i] - x[2]
    un = pd.Series(un).reindex(B).fillna(0.0) / E.iloc[-1]
    miss = 1 - (un.sum() * E.iloc[-1] + sum(x[2] for q in book.values() for x in q)) / last
    return g.div(Ep, axis=0), un, {"sleeve": t, "pnl_rs": E.iloc[-1] - C.CAPITAL, "unexplained_rs": gap, "unexplained_share": gap / (E.iloc[-1] - C.CAPITAL), "open_value_gap": miss}


def derivs(t):
    """S7 and S5 from their closed-trade log. S7's logged stock profit includes dividends: these are moved to the dividend bucket."""
    d = raw(t)
    E = d.equity.reindex(DAYS).ffill()
    Ep = E.shift(1).fillna(C.CAPITAL)
    tr = pd.read_parquet(C.OUT / f"trades_{t}.parquet")
    op = tr.exit_reason.eq("open at end")
    days = (tr.exit_date - tr.entry_date).dt.days
    tr["b"] = np.where(tr.kind.eq("EQ"), np.where(days > 365, "lt_eq", "st_eq"), "fno")
    v = (tr.entry_price + tr.exit_price) * tr.units.abs()
    tr["gain"] = tr.net + np.where(tr.kind.eq("EQ"), 0.001 * v, 0.0)          # STT is an expense only for futures
    g = tr[~op].pivot_table(index="exit_date", columns="b", values="gain", aggfunc="sum").reindex(index=DAYS, columns=B).fillna(0.0)
    if t == "S7":
        dv = (d.ret - raw(t, "pxonly").ret).reindex(DAYS).fillna(0.0)
        g["div"] = dv.where(dv.abs() > 2e-6, 0.0).clip(lower=0) * Ep
        g["st_eq"] -= g["div"]
    un = tr[op].groupby("b").gain.sum().reindex(B).fillna(0.0) / E.iloc[-1]
    inter = ((1 - d.stock.shift(1).fillna(0)) * d.cash * d.equity.shift(1).fillna(C.CAPITAL)).sum()
    pnl = E.iloc[-1] - C.CAPITAL
    gap = pnl - tr.net.sum() - inter
    return g.div(Ep, axis=0), un, {"sleeve": t, "pnl_rs": pnl, "unexplained_rs": gap, "unexplained_share": gap / pnl, "open_value_gap": 0.0}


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


FY = DAYS.year + (DAYS.month >= 4)                              # financial year ending in March of FY


def run_book(w, k=1.0, fixed=False, tax="none", exc=None, start=C.CAPITAL, arb_long=0.0, begin=None, marks=None):
    """Daily book. fixed=False: constant weights, cash + k x excess. fixed=True: sleeves drift, reset each April.
    tax: none | liquid | arb. Tax falls on 31 March from the book. Returns NAV, NAV net of tax accrued in an unfinished year at the marks,
    and the end value if everything were sold on the last day."""
    names, wv = list(w.index), w.to_numpy()
    e = np.column_stack([(exc or EXC)[t].to_numpy() for t in names])
    fu = np.column_stack([FUND[t].shift(1).fillna(0).to_numpy() for t in names])
    c = CASH.to_numpy()
    G = {t: GAINS[t][0].to_numpy() for t in names}
    G = np.stack([G[t] for t in names])                         # sleeve x day x bucket
    V, man, y = wv * start, Taxman(), np.zeros(len(B) + 1)
    nav, accrued = np.empty(len(c)), np.zeros(len(c))
    marks = {np.flatnonzero(DAYS <= pd.Timestamp(x))[-1] for x in (marks or ("2022-12-31",))} | {len(c) - 1}
    i0 = 0 if begin is None else int(DAYS.searchsorted(pd.Timestamp(begin)))
    arb = None if tax == "liquid" else arb_long
    as_dict = lambda v: dict(zip(B + ["int"], v))
    for i in range(i0, len(c)):
        T = V.sum()
        if not fixed:
            V = wv * T
        if tax != "none":
            y[:-1] += np.maximum(k, 0) * (V[:, None] * G[:, i]).sum(0)
            y[-1] += max(0.0, c[i] * (T - k * (V * fu[i]).sum()))
        V = V * (1 + c[i] + k * e[i]) if fixed else V + V.sum() * wv * (c[i] + k * e[i])
        end = i + 1 == len(c)
        if tax != "none" and i in marks:
            accrued[i] = man.year(as_dict(y), FY[i], commit=False, arb=arb)
        if not end and FY[i + 1] != FY[i]:
            T = V.sum()
            if tax != "none":
                T -= man.year(as_dict(y), FY[i], arb=arb)
                y[:] = 0
            V = wv * T if fixed else V * T / V.sum()
        nav[i] = V.sum()
    nav, accrued = pd.Series(nav[i0:], DAYS[i0:]), accrued[i0:]
    sold = np.nan
    if tax != "none":
        un = k * sum(V[j] * GAINS[t][1] for j, t in enumerate(names))
        z = y.copy()
        z[:-1] += un.to_numpy()
        sold = nav.iloc[-1] - man.year(as_dict(z), FY[-1], commit=False, arb=arb)
    return nav, nav - accrued, sold


def growth(net, start=C.CAPITAL):
    """CAGR in the three periods from a NAV net of accrued tax at the marks."""
    a, b, z = pd.Timestamp("2011-01-03"), DAYS[DAYS <= pd.Timestamp("2022-12-31")][-1], DAYS[-1]
    y = lambda p, q: (q - p).days / 365.25
    return {"2011-2022": (net[b] / start) ** (1 / y(a, b)) - 1, "2023-2026": (net[z] / net[b]) ** (1 / y(b, z)) - 1, "2011-2026": (net[z] / start) ** (1 / y(a, z)) - 1}


# ---------------------------------------------------------------- bootstrap (M20)
def boot_index(n, length, block, paths=PATHS, seed=7):
    rng = np.random.default_rng(seed)
    idx = np.empty((length, paths), np.int32)
    idx[0] = rng.integers(0, n, paths)
    for j in range(1, length):
        jump = rng.random(paths) < 1 / block
        idx[j] = np.where(jump, rng.integers(0, n, paths), (idx[j - 1] + 1) % n)
    return idx


def path_stats(r, per_year, rule=False):
    """r: time x path returns -> CAGR and maximum drawdown of each path. rule: halve risk at -10% needs (cash, excess), see halve()."""
    w = np.cumsum(np.log1p(r), axis=0)
    dd = np.minimum(np.exp(w - np.maximum(np.maximum.accumulate(w, axis=0), 0)) - 1, 0).min(0)
    return np.exp(w[-1] * per_year / len(r)) - 1, dd


class Boot:
    """Joint resampling: the same dates for every sleeve and for cash."""

    def __init__(self, period, seed=7):
        self.c = CASH[period]
        self.per = period
        self.di = boot_index(len(self.c), 252 * YEARS, 20, seed=seed)
        self.mi = boot_index(self.c.index.to_period("M").nunique(), 12 * YEARS, 6, seed=seed + 1)

    def draw(self, e, freq, cut=0.0):
        """Resampled (cash, book excess). cut: share of the average excess removed (edge shrinkage)."""
        c, e = self.c, e[self.per]
        if freq == "m":
            mc = monthly(c)
            e = monthly(c + e) - mc
            c = mc
        i = self.di if freq == "d" else self.mi
        e = e - cut * e.mean()
        return c.to_numpy(np.float32)[i], e.to_numpy(np.float32)[i]

    def p90(self, e, k):
        out = {}
        for f in "dm":
            c, x = self.draw(e, f)
            out[f] = np.percentile(path_stats(c + k * x, 252 if f == "d" else 12)[1], 10)
        return out

    def solve(self, e):
        """k at which 9 in 10 paths stay above -15%, for the worse of daily and monthly resampling."""
        ks = {}
        for f in "dm":
            c, x = self.draw(e, f)
            lo, hi = 0.05, 12.0
            for _ in range(13):
                k = (lo + hi) / 2
                bad = np.percentile(path_stats(np.maximum(c + k * x, -0.95), 252 if f == "d" else 12)[1], 10)
                lo, hi = (k, hi) if bad > -LIMIT else (lo, k)
            ks[f] = lo
        return min(ks.values()), ks

    def ranges(self, e, k, cut=0.0):
        c, x = self.draw(e, "d", cut)
        g, dd = path_stats(c + k * x, 252)
        c, x = self.draw(e, "m", cut)
        dm = path_stats(c + k * x, 12)[1]
        worst = min(np.percentile(dd, 10), np.percentile(dm, 10))
        return {"cagr_p5": np.percentile(g, 5), "cagr_p50": np.median(g), "cagr_p95": np.percentile(g, 95), "dd_p50": np.median(dd), "dd_p90": worst,
                "dd_p95": np.percentile(dd, 5), "dd_p99": np.percentile(dd, 1), "p_dd_over_15": (dd < -LIMIT).mean(), "p_dd_over_20": (dd < -0.20).mean(),
                "p_cagr_over_15": (g > 0.15).mean()}


EXC = {t: excess(t) for t in SLEEVES}
FUND = {t: funded(t) for t in SLEEVES}
GAINS, CHECKS = {}, []
for _t in SLEEVES:
    _g, _u, _c = (derivs if _t in ("S5", "S7") else lots)(_t)
    GAINS[_t] = (_g, _u)
    CHECKS.append(_c)
CHECKS = pd.DataFrame(CHECKS).set_index("sleeve")
ZERO = pd.Series(0.0, DAYS)                                    # "CASH": money kept in the liquid fund
EXC["CASH"], FUND["CASH"], GAINS["CASH"] = ZERO, ZERO, (pd.DataFrame(0.0, DAYS, B), pd.Series(0.0, B))


# ---------------------------------------------------------------- books
UNCAP = {"S2b": "n_nocap", "S1": "n_nocap"}                    # ETF orders not limited to 1% of turnover: nearer to today's ETF volumes
R_BASE, R_UNCAP = risk_table(), risk_table(UNCAP)
EXC_U = {**EXC, **{t: excess(t, m) for t, m in UNCAP.items()}}


def round5(w):
    """Largest-remainder rounding to 5% steps."""
    u = w * 20
    f = np.floor(u + 1e-9)
    for t in (u - f).sort_values(ascending=False).index[: int(round(20 - f.sum()))]:
        f[t] += 1
    return f / 20


FROZEN = {b: risk_weights(n, R_BASE) for b, n in BOOKS.items()}
UNC = {b: risk_weights(n, R_UNCAP) for b, n in BOOKS.items()}
FIXED = {b: round5(UNC[b]) for b in BOOKS}
FIXED["B+"] = pd.Series({"S8": 0.30, "S11u": 0.25, "S2b": 0.25, "S1": 0.20})          # the owner's example weights


def dial(s):
    """Stock share s, split 60/40 S8/S11u by equal risk; the rest half S2b, half S1."""
    return pd.Series({"S8": 0.6 * s, "S11u": 0.4 * s, "S2b": (1 - s) / 2, "S1": (1 - s) / 2})


def combo(w, exc=None):
    return sum(w[t] * (exc or EXC)[t] for t in w.index)


def capital_use(w, k):
    """Money tied up in stocks, ETFs and futures margin, as a share of the book."""
    mg = {t: raw(t).margin.reindex(DAYS).ffill() for t in w.index if t in ("S5", "S7")}
    f = k * sum(w[t] * FUND[t] for t in w.index)
    m = k * sum((w[t] * mg[t] for t in mg), pd.Series(0.0, DAYS))
    return {"stocks_etfs_avg": f.mean(), "stocks_etfs_max": f.max(), "days_over_100pct": (f + m > 1).mean(), "margin_max": m.max()}


def halve(c, x, cost=0.0015, trigger=-0.10, wait=126):
    """Overlay: halve every risk position the day after the book is 10% below its high; back to full at a new high, or after 6 months, when the
    high-water mark restarts from that day's value. c, x: day x path cash and book excess. Returns daily returns."""
    c, x = np.atleast_2d(c.T).T, np.atleast_2d(x.T).T
    n = np.ones(c.shape[1])
    top, h, clock, r = n.copy(), n.copy(), np.zeros(len(n), int), np.empty(c.shape)
    swap = np.zeros(len(n))
    for i in range(len(c)):
        r[i] = c[i] + h * x[i] - swap
        n = n * (1 + r[i])
        half = h < 1
        clock = np.where(half, clock + 1, 0)
        high = n >= top
        late = half & ~high & (clock >= wait)
        top = np.where(high | late, n, top)
        new = np.where(half & (high | late), 1.0, np.where(~half & (n / top - 1 <= trigger), 0.5, h))
        swap = np.where(new != h, cost, 0.0)
        h = new
    return r


# ---------------------------------------------------------------- stress inputs
MONTH_ENDS_2007 = {"2007-02-28": 3745, "2007-03-30": 3822, "2007-04-30": 4088, "2007-05-31": 4296, "2007-06-29": 4318, "2007-07-31": 4529, "2007-08-31": 4464}
TWIN = {"S8": ("S8u", "base"), "S11u": ("S11u", "base"), "S2b": ("B_5ETF", "n_nocap"), "S1": ("S1", "n_nocap"), "S7": ("S7", "n_nohedge")}


def weekly(x):
    return (1 + x).groupby(x.index.to_period("W")).prod() - 1


def betas():
    """Weekly betas to NIFTY and gold of each sleeve with its filter switched off (the unfiltered twin), 2011-2026."""
    g = C.etf("GOLDBEES").ret.reindex(DAYS).fillna(0.0)
    X = pd.DataFrame({"n": weekly(NIFTY), "g": weekly(g)})
    out = {}
    for t, (a, m) in TWIN.items():
        y = weekly(excess(a, m))
        full = np.linalg.lstsq(np.column_stack([np.ones(len(X)), X]), y, rcond=None)[0]
        d = X.n < -0.02
        dn = np.linalg.lstsq(np.column_stack([np.ones(d.sum()), X[d]]), y[d], rcond=None)[0]
        out[t] = {"nifty": full[1], "gold": full[2], "nifty_down_weeks": dn[1], "used": max(full[1], dn[1])}
    j = weekly(C.etf("JUNIORBEES").ret.reindex(DAYS).fillna(0.0))
    out["Junior"] = {"nifty": np.polyfit(X.n, j, 1)[0], "gold": 0.0, "nifty_down_weeks": np.polyfit(X.n[X.n < -0.02], j[X.n < -0.02], 1)[0]}
    out["Junior"]["used"] = max(out["Junior"]["nifty"], out["Junior"]["nifty_down_weeks"])
    out["S5"] = {"nifty": 0.99, "gold": 0.0, "nifty_down_weeks": 0.99, "used": 0.99}       # only inside its window
    r = pd.DataFrame(out).T
    r["stress"] = r.used.clip(lower=pd.Series({"S8": 1.0, "S11u": 1.15, "Junior": 1.15}).reindex(r.index).fillna(0.0))
    return r                       # stress floors are judgement: smaller shares fell more than NIFTY in 2008, and recent betas are low


def replay_2008(bt, protected):
    """Daily sleeve excess returns, 2008-01-08 to 2009-03-09, from NIFTY, gold and Nasdaq in rupees and the sleeves' betas."""
    y = lambda f: pd.read_csv(C.REF / f"yahoo/{f}.csv", parse_dates=["date"]).set_index("date").close
    n = y("NSEI")
    old = pd.Series(MONTH_ENDS_2007)
    old.index = pd.to_datetime(old.index)
    old = old.reindex(pd.bdate_range(old.index[0], old.index[-1])).interpolate()     # month-ends typed from memory, straight lines between
    n = pd.concat([old, n["2007-09-17":]])
    fx = y("INR_X").reindex(n.index, method="ffill")
    p = pd.DataFrame({"n": n, "g": y("GC_F").reindex(n.index, method="ffill") * fx, "u": y("NDX").reindex(n.index, method="ffill") * fx})
    r = p.pct_change()
    me = pd.Series(p.index, p.index).groupby(p.index.to_period("M")).max()
    lag = lambda s: s.reindex(p.index).ffill().shift(2).fillna(1.0).astype(float)       # month-end signal, trade next day, effect the day after
    on = lag((p.n > p.n.rolling(200, min_periods=120).mean())[me])
    q = p.loc[me]
    up = {k: lag(q[k] > q[k].rolling(10, min_periods=8).mean()) for k in p}
    if not protected:
        on, up = on * 0 + 1, {k: v * 0 + 1 for k, v in up.items()}
    b, cash = bt.stress, 0.06 / 252
    lead = {k: r[k] - cash for k in r}
    m = p.index.to_period("M")
    pos = pd.Series(1, p.index).groupby(m).cumsum()
    left = pd.Series(1, p.index)[::-1].groupby(m[::-1]).cumsum()[::-1]
    win = ((pos <= 3) | (left <= 1)).astype(float)
    s = slice("2008-01-09", "2009-03-09")

    def drift(parts, weights, five):
        """Excess return of a buy-and-hold mix over the window: reset at the end of March, and at any month-end 5 points off (S1's rule)."""
        w0 = np.array(weights)
        v, out = w0.copy(), {}
        for d in r[s].index:
            y = np.array([z[d] for z in parts])
            out[d] = (v @ (1 + y + cash) + (1 - w0.sum() if d == r[s].index[0] else rest) * (1 + cash)) - 1
            tot = 1 + out[d]
            rest = (1 - w0.sum() if d == r[s].index[0] else rest) * (1 + cash) / tot
            v = v * (1 + y + cash) / tot
            if d in set(me) and (d.month == 3 or five and max(np.abs(v - w0).max(), abs(v.sum() - w0.sum())) >= 0.05):
                v, rest = w0.copy(), 1 - w0.sum()
        return pd.Series(out).reindex(p.index).fillna(cash) - cash
    x = pd.DataFrame({"S8": on * b.S8 * lead["n"], "S11u": b.S11u * lead["n"],
                      "S2b": 0.2 * (up["n"] * (1 + b.Junior) * lead["n"] + up["g"] * lead["g"] + up["u"] * lead["u"]),
                      "S1": drift([lead["n"], b.Junior * lead["n"], lead["g"]], [0.20, 0.15, 0.20], True),
                      "S7": (b.S7 - (1 - on) * 0.48) * lead["n"], "S5": win * 0.99 * lead["n"]})
    if not protected:
        x["S2b"] = drift([lead["n"], b.Junior * lead["n"], lead["g"], lead["u"]], [0.2, 0.2, 0.2, 0.2], False)
    x["CASH"] = 0.0
    return x[s], cash, {"nifty": (1 + r.n[s]).prod() - 1, "nifty_worst": C.maxdd(r.n[s]), "gold": (1 + r.g[s]).prod() - 1, "S8_first_exit": str(on[s][on[s] < 1].index.min())[:10]}


def replay_book(w, k, fixed, x, cash, rule=False):
    """Largest fall of a book in the 2008 replay. Fixed books drift and are reset once, in April 2008."""
    x = x[list(w.index)]
    if fixed:
        v, r = w.to_numpy(), []
        for d, y in x.iterrows():
            g = v * (1 + y.to_numpy() + cash)
            r.append(g.sum() - 1)
            v = w.to_numpy() if d == pd.Timestamp("2008-03-31") else g / g.sum()
        r = pd.Series(r, x.index)
    else:
        r = cash + k * x.mul(w).sum(axis=1)
    if rule:
        r = pd.Series(halve(np.full(len(r), cash), (r - cash).to_numpy())[:, 0], r.index)
    return C.maxdd(r)


def ddwin(r, a, b):
    """Return in a window and the largest fall inside it."""
    x = r[a:b]
    return (1 + x).prod() - 1, C.maxdd(x)


# ---------------------------------------------------------------- run
JOB = {}


def one(name):
    """Everything about one book: returns by period, bootstrap, stress, forward range."""
    W, pre, al, bt, now = (JOB[x] for x in ("W", "pre", "al", "bt", "now"))
    w, k, fx = W[name]
    rows, boots, fw = [], [], []

    def daily(exc=None):
        nav = run_book(w, k, fx, exc=exc)[0]
        r = nav.pct_change()
        r.iloc[0] = nav.iloc[0] / C.CAPITAL - 1
        return r
    r = daily()
    at = {x: run_book(w, k, fx, tax=x, arb_long=0.5) for x in ("liquid", "arb")}
    ga, gb = growth(at["liquid"][1]), growth(at["arb"][1])
    yrs = (DAYS[-1] - pd.Timestamp("2011-01-03")).days / 365.25
    for p, s in PER.items():
        rows.append({"book": name, "period": p, "k": k, **stats(r[s], CASH[s]), "after_tax": ga[p], "after_tax_arbitrage": gb[p],
                     "after_tax_all_sold": (at["liquid"][2] / C.CAPITAL) ** (1 / yrs) - 1 if p == "2011-2026" else np.nan})
    ru = daily(EXC_U)
    for n, B_, z in (("2011-2022", pre, r), ("2011-2026", al, r), ("2011-2022 ETFs uncapped", pre, ru), ("2011-2026 ETFs uncapped", al, ru)):
        boots.append({"book": name, "sample": n, **B_.ranges(z - CASH, 1.0)})

    d = {"book": name, "mar2020_month": ddwin(r, "2020-03-01", "2020-03-31")[0], "2020_fall": ddwin(r, "2020-01-14", "2020-04-30")[1]}
    d["midcap_slump_return"], d["midcap_slump_fall"] = ddwin(r, "2018-01-24", "2019-08-23")
    for n in ("prot", "bare"):
        d[{"prot": "2008_filters_work", "bare": "2008_filters_fail"}[n]] = replay_book(w, k, fx, JOB[n], JOB["cash08"])
        d[{"prot": "2008_work_halve", "bare": "2008_fail_halve"}[n]] = replay_book(w, k, fx, JOB[n], JOB["cash08"], True)
    b = bt.stress
    gap = {"S8": b.S8, "S11u": b.S11u, "S2b": 0.2 * (1 + b.Junior), "S1": 0.20 + 0.15 * b.Junior, "S7": b.S7, "S5": 0.99, "CASH": 0.0}
    d["gap10_full"] = -0.10 * k * sum(gap[t] * w[t] for t in w.index)
    ex = combo(w)
    vol = lambda z: monthly(z + CASH).std()
    d["corr1_vol_x"] = up = sum(w[t] * vol(EXC[t]) for t in w.index) / vol(ex)
    d["corr1_dd_p90"] = al.ranges(k * (ex - ex.mean()) * up + k * ex.mean(), 1.0)["dd_p90"]
    d["all_worst_falls_at_once"] = k * sum(w[t] * C.maxdd(raw(t).ret) for t in w.index if t != "CASH")
    d["slip2_cagr"] = stats(daily({t: ZERO if t == "CASH" else excess(t, "slip2") for t in w.index}), CASH)["cagr"]
    h = pd.Series(halve(CASH.to_numpy(), (r - CASH).to_numpy())[:, 0], DAYS)
    d["halve_cagr"], d["halve_maxdd"] = stats(h, CASH)["cagr"], C.maxdd(h)
    c, y = al.draw(r - CASH, "d")
    g, dd = path_stats(halve(c, y), 252)
    d["halve_dd_p90"], d["halve_cagr_p50"], d["halve_p_dd_over_15"] = np.percentile(dd, 10), np.median(g), (dd < -LIMIT).mean()

    # forward: today's cash rate plus the past excess, whole, less a third, halved, none
    a = rows[-1]
    cash_net = growth(run_book(pd.Series({"CASH": 1.0}), tax="liquid")[1])["2011-2026"]
    edge_net = a["after_tax"] - cash_net                       # after-tax edge over a liquid fund in the backtest
    for lab, cut in (("as tested", 0.0), ("edge less a third", 1 / 3), ("edge halved", 0.5), ("no edge", 1.0)):
        q = al.ranges(r - CASH + (now - a["cash"]) / 252 - cut * (r - CASH).mean(), 1.0)
        pre_tax = now + (1 - cut) * a["excess"]
        fw.append({"book": name, "case": lab, "before_tax": pre_tax, "after_tax_approx": now * (1 - SLAB) + (1 - cut) * edge_net,
                   **{x: q[x] for x in ("cagr_p5", "cagr_p50", "cagr_p95", "dd_p90", "p_dd_over_15", "p_cagr_over_15")}})
    return {"ret": r, "rows": rows, "boots": boots, "stress": d, "fwd": fw}


def main():
    pd.set_option("display.width", 250)
    ev = pd.read_csv(C.OUT / "eval_final.csv", index_col=0)
    for t in SLEEVES:                                          # verification: one-sleeve book = eval_final.csv
        s = stats(run_book(pd.Series({t: 1.0}))[0].pct_change().fillna(raw(t).ret.iloc[0]), CASH)
        for m in ("cagr", "excess", "vol", "sharpe", "maxdd"):
            CHECKS.loc[t, f"diff_{m}"] = s[m] - ev.at[t, f"all_{m}"]
    assert CHECKS.filter(like="diff_").abs().max().max() < 1e-4
    CHECKS.to_csv(C.OUT / "risk_checks.csv")
    pd.concat({"frozen_input": R_BASE, "uncapped_etf": R_UNCAP}).to_csv(C.OUT / "risk_sleeve_risk.csv")

    pre, al = Boot(PRE), Boot(PER["2011-2026"])
    scale, W = [], {}
    for b in BOOKS:
        k, ks = pre.solve(combo(FROZEN[b]))
        ku, _ = pre.solve(combo(UNC[b], EXC_U))
        W[f"{b} frozen k=1"], W[f"{b} frozen scaled"] = (FROZEN[b], 1.0, False), (FROZEN[b], k, False)
        W[f"{b} uncapped-risk k=1"] = (UNC[b], 1.0, False)
        scale.append({"book": b, "k": k, "k_daily": ks["d"], "k_monthly": ks["m"], **capital_use(FROZEN[b], k), "k_uncapped": ku,
                      **{f"unc_{x}": v for x, v in capital_use(UNC[b], ku).items()}, **{f"w_{t}": v for t, v in FROZEN[b].items()}})
    for b, w in FIXED.items():
        W[f"{b} fixed"] = (w, 1.0, True)
    W["R 30/30/30/10"] = (pd.Series({"S8": 0.30, "S2b": 0.30, "S1": 0.30, "CASH": 0.10}), 1.0, True)
    W["R half 15/15/15/55"] = (pd.Series({"S8": 0.15, "S2b": 0.15, "S1": 0.15, "CASH": 0.55}), 1.0, True)
    W["R 25/15/30/30"] = (pd.Series({"S8": 0.25, "S11u": 0.15, "S2b": 0.30, "S1": 0.30}), 1.0, True)
    W["R simple 40/30/30"] = (pd.Series({"S8": 0.40, "S2b": 0.30, "S1": 0.30}), 1.0, True)
    for t in SLEEVES:
        W[t] = (pd.Series({t: 1.0}), 1.0, False)
    for s in (0, .2, .4, .5, .6, .8, 1):
        W[f"dial {s:.0%}"] = (dial(s), 1.0, True)
    bt = betas()
    bt.to_csv(C.OUT / "risk_betas.csv")
    prot, cash08, info = replay_2008(bt, True)
    bare, _, _ = replay_2008(bt, False)
    now = (C.cash_index().iloc[-1] / C.cash_index()[: DAYS[-1] - pd.Timedelta(days=91)].iloc[-1]) ** (365 / 91) - 1
    JOB.update(W=W, pre=pre, al=al, bt=bt, prot=prot, bare=bare, cash08=cash08, now=now)
    with mp.get_context("fork").Pool(10) as pool:
        res = pool.map(one, list(W), chunksize=1)
    RET = {n: x["ret"] for n, x in zip(W, res)}
    T = pd.DataFrame([r for x in res for r in x["rows"]])
    T.to_csv(C.OUT / "risk_books.csv", index=False)
    S = pd.DataFrame(scale).set_index("book")
    S.to_csv(C.OUT / "risk_scaling.csv")
    BT = pd.DataFrame([r for x in res for r in x["boots"]])
    BT.to_csv(C.OUT / "risk_bootstrap.csv", index=False)
    pd.DataFrame({n: w for n, (w, _, _) in W.items()}).T.fillna(0).round(4).to_csv(C.OUT / "risk_weights.csv")
    pd.DataFrame({n: (1 + r).groupby(r.index.year).prod() - 1 for n, r in {**RET, "cash": CASH, "NIFTY TRI": NIFTY}.items()}).to_csv(C.OUT / "risk_years.csv")

    ST_ = pd.DataFrame([x["stress"] for x in res]).set_index("book")
    ST_.to_csv(C.OUT / "risk_stress.csv")
    pd.Series(info).to_csv(C.OUT / "risk_2008_inputs.csv")
    F = pd.DataFrame([r for x in res for r in x["fwd"]])
    F.to_csv(C.OUT / "risk_forward.csv", index=False)

    pc = lambda d, c: (d[c] * 100).round(1)
    print("cash now", round(now, 4), "| 2008:", info)
    print(S.round(3).to_string())
    c = ["cagr", "excess", "vol", "maxdd", "worst_month", "worst_year", "after_tax", "after_tax_arbitrage"]
    for p in PER:
        q = T[T.period == p].set_index("book")
        print("\n" + p + "\n" + pd.concat([pc(q, c), q.sharpe.round(2)], axis=1).to_string())
    c = ["cagr_p5", "cagr_p50", "cagr_p95", "dd_p50", "dd_p90", "p_dd_over_15", "p_cagr_over_15"]
    for n in BT["sample"].unique():
        print("\nbootstrap " + n + "\n" + pc(BT[BT["sample"] == n].set_index("book"), c).to_string())
    print("\n" + bt.round(2).to_string() + "\n\n" + (ST_ * 100).round(1).to_string())
    print("\n" + pd.concat([F[["book", "case"]], pc(F, list(F.columns[2:]))], axis=1).to_string())


def practical():
    """Orders, costs and liquidity since 2023, scaled to a Rs 30 lakh and a Rs 15 lakh sleeve; ETF turnover. python risk.py practical"""
    e = C.load_eq(["id", "date", "value"]).query("date >= '2022-06-01'").sort_values("date")
    e["med"] = e.groupby("id").value.rolling(126, min_periods=60).median().reset_index(0, drop=True)
    rows, yrs = [], (DAYS[-1] - pd.Timestamp("2023-01-01")).days / 365.25
    for t in ("S8", "S11u", "S2b", "S1"):
        d = pd.read_parquet(C.OUT / f"trades_final_{t}.parquet")
        d = d[d.side.isin(["buy", "sell"]) & (d.date >= "2023")]
        E = C.CAPITAL * (1 + raw(t).ret).cumprod()
        d["f"], d["cf"] = d.value / d.date.map(E), d.cost / d.date.map(E)
        r = {"sleeve": t, "orders_a_year": len(d) / yrs, "trading_days_a_year": d.date.nunique() / yrs, "turnover_both_sides": d.f.sum() / yrs, "cost_pct_a_year": d.cf.sum() / yrs * 100}
        x = d.merge(e[["id", "date", "med"]], on=["id", "date"], how="left")
        for z in (30e5, 15e5):
            r[f"dp_charge_pct_{z / 1e5:.0f}_lakh"] = (d.side == "sell").sum() / yrs * 15.34 / z * 100
            r[f"median_order_{z / 1e5:.0f}_lakh"] = d.f.median() * z
            if t in ("S8", "S11u"):
                r[f"order_p99_pct_of_daily_turnover_{z / 1e5:.0f}_lakh"] = (x.f * z / x.med).quantile(0.99) * 100
        rows.append(r)
    pd.DataFrame(rows).to_csv(C.OUT / "risk_practical.csv", index=False)
    v = {t: C.etf(t).value / 1e5 for t in ("NIFTYBEES", "JUNIORBEES", "GOLDBEES", "MON100", "LTGILTBEES")}
    q = pd.DataFrame({t: {"median_whole_history": x.median(), "median_2019_22": x["2019":"2022"].median(), "median_2026": x["2026"].median(), "last_126_days": x[-126:].median(),
                          "worst_tenth_last_year": x[-252:].quantile(0.1)} for t, x in v.items()}).T
    q.round(1).to_csv(C.OUT / "risk_etf_liquidity_lakh.csv")
    print(pd.DataFrame(rows).round(3).T.to_string(), "\n", q.round(1).to_string())


if __name__ == "__main__":
    import sys
    practical() if "practical" in sys.argv else main()
