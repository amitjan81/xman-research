"""Futures, option and stock-leg engine for the derivatives trials (DESIGN.md v2). Strategies live in run_derivatives.py.

One Book holds everything: futures and options in lots, stock legs in shares, the rest in cash. Every position is a tranche, so a
trade log with costs falls out of the same numbers as the NAV. Day order: interest, ex-date rescale and dividends, trades at the
open, stock trades at VWAP, trades at the close, rolls at the close, marks at settlement.
"""
import numpy as np
import pandas as pd
from scipy.special import ndtr

import common as C

MID_LOT = 0.171                                       # MIDCPNIFTY lot as a share of capital (ideas_quant section 3)
ym_of = lambda d: d.year * 12 + d.month - 1           # month number


# ---------------------------------------------------------------- identity tables (public facts, same terms as the equity engine)
# Early rows without an ISIN carry the id SYM_<symbol>: symbol renames that would otherwise cut the history.
RENAMED = {"ABSHEKINDS": "TRIDENT", "ANGAUTO": "ANGIND", "ANSALINFRA": "ANSALAPI", "AVAYAGCL": "AGCNET", "BAJAUTOFIN": "BAJFINANCE",
           "CHOLADBS": "CHOLAFIN", "GMRFER": "CRONIMET", "GWALCHEM": "GEECEE", "ICI": "AKZOINDIA", "ILFSTRANS": "IL&FSTRANS",
           "IVRPRIME": "IVRCLAH", "JPHYDRO": "JPPOWER", "KIRIDYES": "KIRIINDUS", "KSERAPRO": "KSERASERA", "MAYTASINFR": "IL&FSENGG",
           "MSKPROJ": "WELPROJ", "NAGARCONST": "NCC", "NET4INDIA": "NET4", "OBEROIREAL": "OBEROIRLTY", "RMEDIA": "RBN",
           "SEJALGLASS": "SEZALGLASS", "SHASUNCHEM": "SHASUNPHAR", "SREINTFIN": "SREINFRA", "SUBHASPROJ": "SPMLINFRA",
           "SWARAJMAZD": "SMLISUZU", "TATATEA": "TATAGLOBAL", "VATECH": "WABAG", "WELGUJ": "WELCORP", "XLTELENE": "XLENERGY", "ZANDUPHARM": "ZANDUREALT"}

# Absorbed company, successor, successor shares per old share, (Rs of preference shares per old share). A conversion is refused, and the
# frozen half-price rule applies, if the terms are more than 30% away from the last price. Cash buy-outs keep the half-price rule.
MERGED = [("SATYAMCOMP", "TECHM", 2 / 17), ("STER", "SSLT", 3 / 5), ("RANBAXY", "SUNPHARMA", 0.8), ("INGVYSYABK", "KOTAKBANK", 0.725),
          ("CMC", "TCS", 79 / 100), ("CAIRN", "VEDL", 1.0, 40.0), ("ABIRLANUVO", "GRASIM", 1.5), ("BHARATFIN", "INDUSINDBK", 0.639),
          ("GRUH", "BANDHANBNK", 0.568), ("CAPF", "IDFCFIRSTB", 13.9), ("MONSANTO", "BAYERCROP", 2 / 3), ("MINDTREE", "LTIM", 0.73),
          ("GSKCONS", "HINDUNILVR", 4.39), ("SBBJ", "SBIN", 2.8), ("SBT", "SBIN", 2.2), ("DENABANK", "BANKBARODA", 0.11),
          ("VIJAYABANK", "BANKBARODA", 0.402), ("CORPBANK", "UNIONBANK", 0.33), ("ANDHRABANK", "UNIONBANK", 0.325), ("ALBK", "INDIANB", 0.115),
          ("SYNDIBANK", "CANBK", 0.158), ("ORIENTBANK", "PNB", 1.15), ("SHASUNPHAR", "STAR", 5 / 16), ("WYETH", "PFIZER", 0.7),
          ("JSWISPAT", "JSWSTEEL", 1 / 72), ("TATASTLBSL", "TATASTEEL", 1 / 15), ("SHRIRAMCIT", "SHRIRAMFIN", 1.55), ("ADVANTA", "UPL", 1.0, 30.0),
          ("KALINDEE", "TEXRAIL", 1.0), ("GEOMETRIC", "HCLTECH", 10 / 43, 68.0), ("INDIABULLS", "IBULHSGFIN", 1.0), ("DALMIABHA", "DALBHARAT", 2.0),
          ("DISHMAN", "DCAL", 1.0), ("GUJRATGAS", "GUJGASLTD", 1.0),
          # after the holdout date, untested here by design
          ("HDFC", "HDFCBANK", 1.68), ("IDFC", "IDFCFIRSTB", 1.55), ("EQUITAS", "EQUITASBNK", 2.31), ("INOXLEISUR", "PVRINOX", 0.3),
          ("UJJIVAN", "UJJIVANSFB", 11.6), ("TATASTLLP", "TATASTEEL", 6.7), ("TINPLATE", "TATASTEEL", 3.3), ("TATAMETALI", "TATASTEEL", 7.9),
          ("TATACOFFEE", "TATACONSUM", 0.3), ("ISEC", "ICICIBANK", 0.67), ("TV18BRDCST", "NETWORK18", 1.72), ("JSWISPL", "JSWSTEEL", 1 / 22),
          ("PEL", "PIRAMALFIN", 1.0)]


# ---------------------------------------------------------------- data
class Contract:
    """One futures contract (symbol, expiry month). Arrays start at session i0; NaN price = no row or no trade.
    Rows with contracts but no open/high/low (off-book prints) carry a stale close and do not count as trades."""
    __slots__ = ("i0", "i1", "o", "c", "s", "e")

    def __init__(self, i, o, c, s, n, e):
        self.i0, self.i1 = int(i[0]), int(i[-1])
        k, m = i - i[0], self.i1 - self.i0 + 1
        self.o, self.c, self.s = np.full(m, np.nan), np.full(m, np.nan), np.full(m, np.nan)
        self.e = np.zeros(m, int)
        ok = (n > 0) & (o > 0)
        self.o[k], self.c[k], self.s[k] = np.where(ok & (o > 0), o, np.nan), np.where(ok & (c > 0), c, np.nan), s
        self.e[k] = e
        for j in range(1, m):
            if self.e[j] == 0:
                self.e[j] = self.e[j - 1]

    def get(self, fld, i):
        return getattr(self, fld)[i - self.i0] if self.i0 <= i <= self.i1 else np.nan


def _roll_gcd(v, w=21):
    out, v = np.zeros(len(v), "int64"), v.astype("int64")
    for j in range(len(v)):
        out[j] = np.gcd.reduce(v[max(0, j - w + 1): j + 1])
    return out


class Data:
    def __init__(self):
        self.cal = cal = C.calendar()
        self.T = T = len(cal)
        n = C.nifty().reindex(cal)
        self.px, self.tri = n.px.to_numpy(), n.tri.to_numpy()
        self.mret = np.r_[0, self.tri[1:] / self.tri[:-1] - 1]
        self.sma = {w: C.nifty().px.rolling(w).mean().reindex(cal).to_numpy() for w in (150, 200, 250)}
        self.rc = C.cash_returns(cal).to_numpy()
        self.cashidx = C.cash_index().reindex(cal, method="ffill").to_numpy()
        self.vix = C.vix().reindex(cal, method="ffill").to_numpy()
        self.month = np.array([ym_of(d) for d in cal])
        self.i0 = int(np.searchsorted(cal, C.START) - 1)                   # last session of 2010: signals only
        self._calendar()
        self._stocks()
        self._futures()
        self._factors()

    # -- sessions left in the month / week. Past the last session, weekdays stand in for the (published) exchange calendar.
    def _calendar(self):
        cal, T = self.cal, self.T
        last = cal[-1]
        eom = (last + pd.offsets.MonthEnd(0)).normalize()
        extra = int(np.busday_count((last + pd.Timedelta(days=1)).date(), (eom + pd.Timedelta(days=1)).date())) if last < eom else 0
        s = pd.Series(1, index=cal).groupby(self.month)
        self.sess_no = s.cumsum().to_numpy()
        size = s.transform("size").to_numpy()
        size = size + np.where(self.month == self.month[-1], extra, 0)
        self.left = size - self.sess_no                                     # sessions still to come this month
        self.month_end = self.left == 0
        wk = cal.to_period("W")
        self.week_end = np.r_[wk[1:] != wk[:-1], last.weekday() >= 4]

    def exp_index(self, expiry):
        """Session index of an expiry date (last session on or before it; weekdays counted beyond the data)."""
        e = pd.DatetimeIndex(expiry)
        k = np.searchsorted(self.cal, e, side="right") - 1
        far = np.asarray(e > self.cal[-1])
        if far.any():
            a = (self.cal[-1] + pd.Timedelta(days=1)).date()
            k = k.copy()
            k[far] = self.T - 1 + np.busday_count(a, (e[far] + pd.Timedelta(days=1)).values.astype("datetime64[D]"))
        return k

    def _stocks(self):
        cal = self.cal
        e = C.load_eq(["symbol", "series", "h", "l", "c", "vol", "value", "f", "div", "ret", "ret_px", "fund"])
        fsym = C.load_fut()
        fsym = fsym[fsym.kind == "STK"][["date", "symbol"]].drop_duplicates()
        e = e[~e.fund]
        ids = {f"SYM_{a}": e.id[e.symbol == b].iloc[0] for a, b in RENAMED.items() if (e.id == f"SYM_{a}").any() and (e.symbol == b).any()}
        self.renamed = ids
        if ids:                                                              # join the two parts and rebuild the return at the seam
            k = e.id.isin(ids)
            e.loc[k, "id"] = e.id[k].map(ids)
            e = e.sort_values(["id", "date"]).drop_duplicates(["id", "date"], keep="last").reset_index(drop=True)
            pc = e.groupby("id").c.shift(1)
            seam = e.ret.isna() & pc.notna() & e.id.isin(ids.values()) & (e.date - e.groupby("id").date.shift(1) <= pd.Timedelta(days=45))
            e.loc[seam, "ret_px"] = e.c / (pc * e.f) - 1
            e.loc[seam, "ret"] = (e.c + e["div"]) / (pc * e.f) - 1
        lastid = e.sort_values("date").groupby("symbol").id.last()
        self.merged = {lastid[a]: (lastid.get(b), q, sum(x)) for a, b, q, *x in MERGED if a in lastid.index}
        fid = set(fsym.merge(e[["date", "symbol", "id"]], on=["date", "symbol"]).id)
        val = e.pivot(index="date", columns="id", values="value").reindex(cal).fillna(0.0).astype("float32")
        med = val.rolling(126).median()
        rk = med.rank(axis=1, ascending=False, method="first")
        keep = sorted(fid | set(rk.columns[(rk <= 260).any()]) | {v[0] for v in self.merged.values() if v[0]})
        self.ids, self.col = keep, {k: j for j, k in enumerate(keep)}
        self.fcol = np.array([k in fid for k in keep])
        self.rank, self.med = rk[keep].to_numpy("float32"), med[keep].to_numpy("float64")
        del val, med, rk
        e = e[e.id.isin(set(keep))].sort_values(["id", "date"])
        g = e.groupby("id")
        e["cf"] = g.f.cumprod()
        e["cd"] = g["div"].cumsum()
        e["ct"] = np.log1p(e.ret.fillna(0.0)).groupby(e.id).cumsum()
        e["cp"] = np.log1p(e.ret_px.fillna(0.0)).groupby(e.id).cumsum()
        e["vw"] = e.value / e.vol.where(e.vol > 0)
        e["lock"] = e.h == e.l
        e["advol"] = e.vol * e.cf
        self.name = g.symbol.last().to_dict()
        self.last = np.searchsorted(cal, g.date.max().reindex(keep).to_numpy(), side="right") - 1         # last session with a row
        first = g.date.min()
        p = lambda c: e.pivot(index="date", columns="id", values=c).reindex(columns=keep)
        # carry cumulative series over the few sessions that are not on the shared calendar
        cum = lambda c: p(c).ffill().reindex(cal, method="ffill").to_numpy("float64")
        cf, cd, ct, cp = cum("cf"), cum("cd"), cum("ct"), cum("cp")
        d0 = lambda x, z: np.vstack([np.full(x.shape[1], z), x[1:] - x[:-1]])
        self.F = np.nan_to_num(np.vstack([np.ones(cf.shape[1]), cf[1:] / cf[:-1]]), nan=1.0)
        self.DIV = np.nan_to_num(d0(cd, 0.0))
        self.CT, self.CP = ct, cp
        self.C = p("c").reindex(cal).to_numpy("float64")
        self.here = ~np.isnan(self.C)
        self.R = np.where(self.here, np.expm1(d0(ct, np.nan)), np.nan)
        self.VW = p("vw").reindex(cal).to_numpy("float64")
        self.lock = p("lock").reindex(cal).fillna(True).to_numpy(bool)
        self.eq = (p("series").reindex(cal) == "EQ").to_numpy()
        self.ADV = p("advol").reindex(cal).to_numpy("float64")
        self.first = np.searchsorted(cal, first.reindex(keep).to_numpy())
        days = np.sort(e.date.unique())                                      # every cash session, also the few off the shared calendar
        self.age = np.searchsorted(days, cal)[:, None] - np.searchsorted(days, first.reindex(keep).to_numpy())[None, :] + 1
        self.freq = pd.DataFrame(self.here).rolling(126).mean().to_numpy()
        a = C.load_actions()
        a = a[a.id.isin(self.col)]
        self.act = np.zeros_like(self.here)
        k = np.searchsorted(cal, a.xd.to_numpy())
        ok = k < self.T
        self.act[k[ok], a.id.map(self.col).to_numpy()[ok]] = True
        self.symdate = e[["date", "symbol", "id", "c"]]

    def _futures(self):
        f = C.load_fut()
        f = f[(f.kind == "STK") | f.symbol.isin(["NIFTY", "MIDCPNIFTY"])]
        f = f.merge(self.symdate[["date", "symbol", "id"]], on=["date", "symbol"], how="left")
        f["key"] = np.where(f.kind == "STK", f.id, f.symbol)
        f = f[f.date.isin(self.cal) & f.key.notna()].copy()
        f["ym"] = f.expiry.dt.year * 12 + f.expiry.dt.month - 1
        f = f.sort_values(["key", "ym", "date", "expiry"]).drop_duplicates(["key", "ym", "date"], keep="last")    # monthly = last of month
        f["i"], f["e"] = np.searchsorted(self.cal, f.date), self.exp_index(f.expiry)
        self.fno = np.zeros(self.T, bool)
        self.fno[f.i.unique()] = True
        self.con, self.yms = {}, {}
        lots = np.zeros(len(f), "int64")
        cols = {c: f[c].to_numpy() for c in ("i", "o", "c", "settle", "contracts", "e", "oi", "ym")}
        cols["oi"] = np.nan_to_num(cols["oi"]).round().astype("int64")
        cols["contracts"] = np.nan_to_num(cols["contracts"])
        key = f.key.to_numpy()
        b = np.flatnonzero(np.r_[True, (key[1:] != key[:-1]) | (cols["ym"][1:] != cols["ym"][:-1])])
        for a, z in zip(b, np.r_[b[1:], len(f)]):
            k, y = key[a], int(cols["ym"][a])
            i = cols["i"][a:z]
            self.con[k, y] = Contract(i, cols["o"][a:z], cols["c"][a:z], cols["settle"][a:z], cols["contracts"][a:z], cols["e"][a:z])
            if k in self.col:                                                # lot size = gcd of open interest, restarted at a split
                fx = np.cumsum(self.F[i, self.col[k]] != 1)
                for u in np.unique(fx):
                    w = fx == u
                    lots[a:z][w] = _roll_gcd(cols["oi"][a:z][w])
        f["to"] = f.contracts.fillna(0) * lots * f.settle
        s = f[f.kind == "STK"]
        t = s.pivot_table(index="i", columns="key", values="to", aggfunc="sum").reindex(index=range(self.T), columns=self.ids)
        t[~self.fno] = np.nan
        listed = t.notna().to_numpy().copy()
        t = t.fillna(0.0)[self.fno].rolling(63).median().reindex(range(self.T)).ffill()
        listed[~self.fno] = False
        self.tomed = t.where(listed).to_numpy()
        self.torank = t.where(listed).rank(axis=1, ascending=False, method="first").to_numpy()
        self.nexp = np.array(sorted({(y, c.e[-1]) for (k, y), c in self.con.items() if k == "NIFTY"}))      # month, expiry session

    def _factors(self):
        """Futures factor = split factor, times (1 - dividend/price) when NSE treated the dividend as extraordinary and adjusted the
        contract. Threshold 10% to 2018-08, 5% to 2022-06, 2% after; applied only if the futures price really dropped by it."""
        self.FF, self.xdiv = self.F.copy(), []
        for i, j in zip(*np.nonzero((self.DIV > 0) & self.fcol[None, :])):
            prev = self.C[i - 1, j] * self.F[i, j]
            d = self.DIV[i, j] / prev if prev > 0 else 0
            t = self.cal[i]
            thr = 0.10 if t < pd.Timestamp("2018-09-01") else 0.05 if t < pd.Timestamp("2022-07-01") else 0.02
            if d < 0.9 * thr:
                continue
            c = self.front(self.ids[j], i, 0)
            if c is None or np.isnan(c[1].get("s", i - 1)):
                continue
            mv = c[1].get("s", i) / (c[1].get("s", i - 1) * self.F[i, j]) - 1
            px = self.C[i, j] / prev - 1
            if abs(mv - px) < abs(mv - (px + d)):
                self.FF[i, j] *= 1 - d
                self.xdiv.append((t, self.name[self.ids[j]], d))

    def front(self, sym, i, roll):
        """(month, contract) of the nearest contract listed on day i that is not on or past its roll day."""
        for y in range(self.month[i], self.month[i] + 4):
            c = self.con.get((sym, y))
            if c is not None and c.i0 <= i <= c.i1 and i < c.e[i - c.i0] - roll + (roll == 0):
                return y, c
        return None

    # -- rolling statistics
    def beta(self, w=252, need=240):
        """w-day daily beta to NIFTY total return; row i uses data to the close of i."""
        k = f"_beta{w}"
        if not hasattr(self, k):
            ok = ~np.isnan(self.R)
            r, m = np.where(ok, self.R, 0.0), self.mret[:, None] * ok
            S = lambda x: pd.DataFrame(x).rolling(w, min_periods=1).sum().to_numpy()
            n, sr, sm = S(ok.astype(float)), S(r), S(m)
            cov, var = S(r * m) - sr * sm / np.maximum(n, 1), S(m * m) - sm * sm / np.maximum(n, 1)
            setattr(self, k, np.where(n >= need, cov / np.where(var > 0, var, np.nan), np.nan))
        return getattr(self, k)

    def vol(self, w=252, need=240):
        k = f"_vol{w}"
        if not hasattr(self, k):
            setattr(self, k, pd.DataFrame(self.R).rolling(w, min_periods=need).std().to_numpy())
        return getattr(self, k)

    def mom(self, i, far, near=21):
        """Total return from far to near sessions ago; NaN without that much history."""
        if i < far:
            return np.full(len(self.ids), np.nan)
        x = np.exp(self.CT[i - near] - self.CT[i - far]) - 1
        return np.where(self.first <= i - far, x, np.nan)

    def shock(self):
        """Residual return in units of its prior 60-day sd, and share volume over its prior 60-day median (both exclude day t)."""
        if not hasattr(self, "_shock"):
            b = np.vstack([np.full(len(self.ids), np.nan), 0.6 * self.beta()[:-1] + 0.4])
            R, m = pd.DataFrame(self.R), pd.Series(self.mret)
            M = pd.DataFrame(np.where(np.isnan(self.R), np.nan, self.mret[:, None]))
            ro = lambda x: x.rolling(60, min_periods=50)
            vr, vm = ro(R).var().shift(1).to_numpy(), ro(M).var().shift(1).to_numpy()
            n = ro(R).count().shift(1).to_numpy()
            cv = (ro(R * M).mean() - ro(R).mean() * ro(M).mean()).shift(1).to_numpy() * n / (n - 1)
            sd = np.sqrt(np.maximum(vr - 2 * b * cv + b * b * vm, 1e-12))
            z = (self.R - b * self.mret[:, None]) / sd
            v = pd.DataFrame(self.ADV)
            self._shock = z, (v / v.rolling(60, min_periods=50).median().shift(1)).to_numpy()
        return self._shock


class Puts:
    """NIFTY monthly puts (last expiry of each month), strikes in multiples of 100, as session x strike arrays."""
    def __init__(self, D):
        o = C.load_nopt()
        o = o[(o.cp == "P") & (o.strike % 100 == 0) & o.date.isin(D.cal)].copy()
        o["ym"] = o.expiry.dt.year * 12 + o.expiry.dt.month - 1
        o["i"] = np.searchsorted(D.cal, o.date)
        o = o[o.expiry == o.groupby(["i", "ym"]).expiry.transform("max")]
        o = o[o.ym - D.month[o.i] <= 1]
        self.t = {}
        for y, g in o.groupby("ym"):
            k = np.sort(g.strike.unique())
            r0, r1 = g.i.min(), g.i.max()
            a = {c: np.full((r1 - r0 + 1, len(k)), np.nan) for c in ("c", "settle", "contracts")}
            g = g.assign(contracts=g.contracts.where(g.o > 0, 0))             # a bar without an open is an off-book print
            ii, kk = g.i.to_numpy() - r0, np.searchsorted(k, g.strike)
            for c in a:
                a[c][ii, kk] = g[c]
            ex = np.full(r1 - r0 + 1, np.datetime64("NaT"), "datetime64[ns]")
            ex[ii] = g.expiry.to_numpy("datetime64[ns]")
            self.t[int(y)] = (int(r0), k, a, ex)

    def row(self, y, i):
        r0, k, a, ex = self.t[y]
        return k, a["c"][i - r0], a["settle"][i - r0], a["contracts"][i - r0], pd.Timestamp(ex[i - r0])


def put_px(F, K, T, r, s):
    d1 = (np.log(F / K) + 0.5 * s * s * T) / (s * np.sqrt(T))
    return np.exp(-r * T) * (K * ndtr(s * np.sqrt(T) - d1) - F * ndtr(-d1)), -np.exp(-r * T) * ndtr(-d1)


def put_iv(F, K, T, r, p):
    lo, hi = np.full(np.shape(K), 0.01), np.full(np.shape(K), 3.0)
    for _ in range(60):
        m = (lo + hi) / 2
        up = put_px(F, K, T, r, m)[0] < p
        lo, hi = np.where(up, m, lo), np.where(up, hi, m)
    s = (lo + hi) / 2
    return np.where((s > 0.0101) & (s < 2.99), s, np.nan)


# ---------------------------------------------------------------- historical STT (sell side), sensitivity only
def _step(t, table):
    for until, x in table:
        if t < pd.Timestamp(until):
            return x
    return table[-1][1]


FUT_STT = [("2013-06-01", 0.00017), ("2023-04-01", 0.0001), ("2024-10-01", 0.000125), ("2026-04-01", 0.0002), ("2100-01-01", 0.0005)]
OPT_STT = [("2016-06-01", 0.00017), ("2023-04-01", 0.0005), ("2024-10-01", 0.000625), ("2026-04-01", 0.001), ("2100-01-01", 0.0015)]


# ---------------------------------------------------------------- book
class Tranche:
    __slots__ = ("sym", "ym", "kind", "side", "lots", "units", "i", "px", "mark", "cost", "gross", "tid", "how", "fac", "strike")

    def __init__(self, **k):
        self.cost = self.gross = 0.0
        self.fac, self.strike = 1.0, np.nan
        for a, b in k.items():
            setattr(self, a, b)


class Book:
    def __init__(self, D, stock_lot=C.STOCK_LOT, slip=1.0, hist=False, roll=2, use_div=True, vanish=0.5):
        self.D, self.stock_lot, self.slip, self.hist, self.roll, self.use_div, self.vanish = D, stock_lot, slip, hist, roll, use_div, vanish
        self.E = C.CAPITAL
        self.fut, self.opt, self.stk = {}, [], {}                          # sym -> tranches; option tranches; id -> tranches
        self.orders, self.sorders, self.gone = {}, {}, {}                    # futures targets (lots); stock targets (Rs); missing sessions
        self.trades, self.rows, self.log, self.ntid, self.tid = [], [], [], 0, {}
        self.optdelta, self.optmargin = 0.0, 0.0
        self.pnl = self.traded = 0.0

    # -- views
    def share(self, sym):
        return C.NIFTY_LOT if sym == "NIFTY" else MID_LOT if sym == "MIDCPNIFTY" else self.stock_lot

    def lots(self, sym):
        return sum(t.side * t.lots for t in self.fut.get(sym, ()))

    def notional(self, sym):
        return sum(t.side * t.units * t.mark for t in self.fut.get(sym, ()))

    def stock_value(self, k=None):
        if k is not None:
            return sum(t.units * t.mark for t in self.stk.get(k, ()))
        return sum(t.units * t.mark for v in self.stk.values() for t in v)

    # -- tranche plumbing
    def _cost(self, t, units, px, buy, slip):
        v, now = units * px, self.D.cal[self.i]
        if t.kind == "OPT":
            return C.opt_cost(px, units, buy, slip, stt=_step(now, OPT_STT) if self.hist else 0.0015)
        if t.kind == "EQ":
            r = self.D.rank[self.i - 1, self.D.col[t.sym]]
            return float(C.stock_cost(v, buy, 999 if np.isnan(r) else r, slip, scrips=1))
        mult = slip * (2 if t.sym == "MIDCPNIFTY" else 1)
        return C.fut_cost(v, buy, mult, stock=t.kind == "STK", stt=_step(now, FUT_STT) if self.hist else 0.0005)

    def _open(self, box, t, slip=None):
        c = self._cost(t, t.units, t.px, t.side > 0, self.slip if slip is None else slip)
        t.cost, t.mark, t.i = c, t.px, self.i
        self.pnl -= c
        self.traded += t.units * t.px
        box.append(t)

    def _move(self, t, px):
        g = t.side * t.units * (px - t.mark)
        t.gross, t.mark = t.gross + g, px
        self.pnl += g

    def _close(self, box, t, px, how, frac=1.0, slip=None):
        """Close a fraction of a tranche at px and log it."""
        self._move(t, px)
        c = self._cost(t, t.units * frac, px, t.side < 0, self.slip if slip is None else slip)
        self.pnl -= c
        self.traded += t.units * frac * px
        self._log(t, px, how, frac, c)
        if frac >= 1 - 1e-12:
            box.remove(t)
        else:
            for a in ("units", "lots", "cost", "gross"):
                setattr(t, a, getattr(t, a) * (1 - frac))

    def _log(self, t, px, how, frac=1.0, c=0.0):
        d, y = self.D.cal, t.ym
        cost = t.cost * frac + c
        self.trades.append(dict(trade_id=t.tid, kind=t.kind, symbol=self.D.name.get(t.sym, t.sym), id=t.sym, side=t.side, lots=t.lots * frac,
                                contract=f"{y // 12}-{y % 12 + 1:02d}" if y else "", strike=t.strike, entry_date=d[t.i], exit_date=d[self.i],
                                entry_price=t.px, exit_price=px, price_factor=t.fac, units=t.units * frac, entry_reason=t.how, exit_reason=how,
                                gross=t.gross * frac, cost=cost, net=t.gross * frac - cost, equity=self.E))

    # -- futures trades
    def execute(self, orders, fld):
        """Bring each symbol to its target lots at the open (o) or close (c). No trade that day: entries lapse, exits stay queued."""
        D, i = self.D, self.i
        for sym in list(orders):
            tgt, cur = orders[sym], self.lots(sym)
            d = tgt - cur
            if abs(d) < 1e-9:
                del orders[sym]
                continue
            box = self.fut.setdefault(sym, [])
            if cur * d < 0:                                                  # reduce, oldest first
                px = D.con[sym, box[0].ym].get(fld, i)
                if np.isnan(px):
                    self.log.append((D.cal[i], sym, "exit retried"))
                    orders[sym] = tgt if tgt * cur > 0 else 0
                    continue
                q = min(abs(d), abs(cur))
                while q > 1e-9:
                    t = box[0]
                    x = min(q, t.lots)
                    self._close(box, t, px, "signal", x / t.lots)
                    q -= x
                d = tgt - self.lots(sym)
            if abs(d) > 1e-9:
                y = box[0].ym if box else (D.front(sym, i, self.roll) or (None,))[0]
                px = D.con[sym, y].get(fld, i) if y else np.nan
                if np.isnan(px):
                    self.log.append((D.cal[i], sym, "entry skipped"))
                else:
                    self.enter(sym, y, d, px, "signal")
            del orders[sym]
            if not self.fut.get(sym):
                self.fut.pop(sym, None)
                self.tid.pop(sym, None)

    def enter(self, sym, y, lots, px, how):
        if sym not in self.tid:
            self.ntid += 1
            self.tid[sym] = self.ntid
        u = abs(lots) * self.share(sym) * self.E / px                        # self.E is still last night's equity
        self._open(self.fut.setdefault(sym, []), Tranche(sym=sym, ym=y, kind="STK" if sym in self.D.col else "IDX", side=1 if lots > 0 else -1,
                                                         lots=abs(lots), units=u, px=px, tid=self.tid[sym], how=how))

    def _rolls(self):
        D, i = self.D, self.i
        for sym in list(self.fut):
            box = self.fut[sym]
            y = box[0].ym
            c, n = D.con[sym, y], D.con.get((sym, y + 1))
            if i > c.i1:                                                     # contract withdrawn early (merger, demerger): settled at last mark
                for t in list(box):
                    self._close(box, t, t.mark, "withdrawn")
                self.log.append((D.cal[i], D.name.get(sym, sym), "contract withdrawn"))
            else:
                e = c.e[i - c.i0]
                if i < e - self.roll:
                    continue
                a, b = c.get("c", i), n.get("c", i) if n is not None else np.nan
                listed = n is not None and n.i0 <= i <= n.i1
                if (np.isnan(a) or (listed and np.isnan(b))) and i < e - 1:
                    continue                                                 # wait one more session
                if np.isnan(a):
                    if i < e:
                        continue
                    a = c.get("s", i) if not np.isnan(c.get("s", i)) else box[0].mark
                lots = self.lots(sym)
                how = "roll" if not np.isnan(b) else "no next contract"
                for t in list(box):
                    self._close(box, t, a, how)
                if not np.isnan(b):
                    self.enter(sym, y + 1, lots, b, "roll")
                else:
                    self.log.append((D.cal[i], D.name.get(sym, sym), "roll impossible"))
            if not self.fut.get(sym):
                self.fut.pop(sym, None)
                self.tid.pop(sym, None)

    # -- stock legs
    def _stock_day(self):
        D, i = self.D, self.i
        for k in list(self.stk):
            j, box = D.col[k], self.stk[k]
            if D.here[i, j]:
                self.gone[k] = 0
                f, dv = D.F[i, j], D.DIV[i, j] if self.use_div else 0.0
                for t in box:
                    t.units, t.mark, t.fac = t.units / f, t.mark * f, t.fac * f
                    t.gross += t.units * dv
                    self.pnl += t.units * dv
            elif k in D.merged and i > D.last[j] and self._convert(k, j):
                continue
            else:
                self.gone[k] = self.gone.get(k, 0) + 1
                if self.gone[k] >= 20:
                    self.log.append((D.cal[i], D.name[k], "vanished: sold at a share of the last price"))
                    for t in list(box):
                        self._close(box, t, t.mark * self.vanish, "vanished")
                    del self.stk[k]
                    self.sorders.pop(k, None)
        for k in sorted(self.sorders, key=lambda k: self.sorders[k] - self.stock_value(k)):        # sales first
            j, tgt = D.col[k], self.sorders[k]
            ok = D.here[i, j] and not D.lock[i, j] and D.VW[i, j] > 0
            box = self.stk.setdefault(k, [])
            held = sum(t.units for t in box)
            if not ok:
                if self.stock_value(k) <= tgt:
                    del self.sorders[k]
                if not box:
                    del self.stk[k]
                continue
            px = D.VW[i, j]
            d = tgt - held * px
            if d < 0 and held:
                q = min(-d / px, held)
                while q > 1e-9 * held and box:
                    t = box[0]
                    x = min(q, t.units)
                    self._close(box, t, px, "signal", x / t.units if x < t.units * (1 - 1e-9) else 1.0)
                    q -= x
            elif d > 0:
                d = min(d, 0.01 * D.med[i - 1, j])
                self.ntid += 1
                self._open(box, Tranche(sym=k, ym=0, kind="EQ", side=1, lots=0.0, units=d / px, px=px, tid=self.ntid, how="signal"))
            del self.sorders[k]
            if not box:
                del self.stk[k]
        for k, box in self.stk.items():
            j = D.col[k]
            if D.here[i, j]:
                for t in box:
                    self._move(t, D.C[i, j])

    def _convert(self, k, j):
        """Absorbed company: swap into the successor at the scheme ratio on the first day it trades. False if the terms do not fit."""
        D, i = self.D, self.i
        new, q, pref = D.merged[k]
        n = D.col.get(new)
        self.sorders.pop(k, None)
        if n is None or not D.here[i, n]:
            return n is None or i < D.first[n]                               # successor not listed yet: wait at the last price
        px = D.C[i, n]
        gap = (q * px + pref) / self.stk[k][0].mark - 1
        if abs(gap) > 0.30:
            return False
        for t in self.stk.pop(k):
            g = t.units * (q * px + pref - t.mark)
            self.pnl += g
            t.gross += g
            t.sym, t.units, t.px, t.mark = new, t.units * q, t.px / q, px
            self.stk.setdefault(new, []).append(t)
        self.log.append((D.cal[i], D.name[k], f"merged into {D.name[new]}, parity {100 * gap:.1f}%"))
        return True

    # -- one session
    def step(self, i, strat):
        D = self.D
        self.i, self.pnl, self.traded = i, 0.0, 0.0
        optv = sum(t.side * t.units * t.mark for t in self.opt)
        interest = (self.E - self.stock_value() - optv) * D.rc[i]
        for sym, box in self.fut.items():
            if sym in D.col and D.FF[i, D.col[sym]] != 1:
                f = D.FF[i, D.col[sym]]
                for t in box:
                    t.units, t.mark, t.fac = t.units / f, t.mark * f, t.fac * f
        if D.fno[i]:                                                         # nothing can trade on the two missing F&O days: orders wait
            self.execute(self.orders, "o")
        self._stock_day()
        if D.fno[i]:
            strat.at_close(i)
            self._rolls()
            for sym, box in self.fut.items():
                for t in box:
                    s = D.con[sym, t.ym].get("s", i)
                    if s > 0:
                        self._move(t, s)
            strat.mark_options(i)
        self.E += interest + self.pnl
        E = self.E
        idx = sum(self.notional(s) for s in self.fut if s not in D.col)
        sf = [self.notional(s) for s in self.fut if s in D.col]
        sv = self.stock_value()
        self.rows.append((D.cal[i], interest + self.pnl, E, (idx + sum(sf) + sv + self.optdelta) / E,
                          (abs(idx) + sum(map(abs, sf)) + sv + abs(self.optdelta)) / E, self.traded / E,
                          (0.114 * abs(idx) + 0.25 * sum(map(abs, sf)) + self.optmargin) / E, sv / E, self.optdelta / E))

    def run(self, strat, stop=None):
        D = self.D
        self.i = D.i0
        strat.start(self)
        strat.after(D.i0)
        for i in range(D.i0 + 1, D.T if stop is None else stop + 1):
            self.step(i, strat)
            strat.after(i)
        for box in [*self.fut.values(), *self.stk.values(), self.opt]:       # still open at the end: logged at the last mark, no exit cost
            for t in box:
                self._log(t, t.mark, "open at end")
        r = pd.DataFrame(self.rows, columns=["date", "pnl", "equity", "net_exp", "gross_exp", "turnover", "margin", "stock", "optdelta"]).set_index("date")
        r["ret"] = r.equity / r.equity.shift(1).fillna(C.CAPITAL) - 1
        return r


class Strategy:
    """Hooks: after(i) sees the close of i and queues orders for the next open; at_close(i) trades at the close of i on calendar rules."""
    def start(self, book):
        self.b, self.D = book, book.D

    def after(self, i):
        pass

    def at_close(self, i):
        pass

    def mark_options(self, i):
        pass
