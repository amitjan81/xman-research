"""One portfolio engine for all cash-equity and ETF trials (back tester A). Data come only from common.py loaders (holdout lock applies).

Market = day x name matrices. simulate() holds cash plus shares in rupees, starts at Rs 1 crore and marks daily at the close.
Order of a day: interest on cash -> corporate actions -> vanished names -> fills at the trade price -> mark at close -> decide().
"""
import numpy as np
import pandas as pd

import common as C

# Same company, new symbol, in the 2010-11 files that carry no ISIN: the panel gave the old symbol its own id (SYM_x).
# Each pair trades on consecutive sessions with an opening price within 6% of the old close.
RENAMED = {"ABSHEKINDS": "TRIDENT", "ANGAUTO": "ANGIND", "ANSALINFRA": "ANSALAPI", "AVAYAGCL": "AGCNET", "BAJAUTOFIN": "BAJFINANCE",
           "CHOLADBS": "CHOLAFIN", "GMRFER": "CRONIMET", "GWALCHEM": "GEECEE", "ICI": "AKZOINDIA", "ILFSTRANS": "IL&FSTRANS",
           "IVRPRIME": "IVRCLAH", "JPHYDRO": "JPPOWER", "KIRIDYES": "KIRIINDUS", "KSERAPRO": "KSERASERA", "MAYTASINFR": "IL&FSENGG",
           "MSKPROJ": "WELPROJ", "NAGARCONST": "NCC", "NET4INDIA": "NET4", "OBEROIREAL": "OBEROIRLTY", "RMEDIA": "RBN",
           "SEJALGLASS": "SEZALGLASS", "SHASUNCHEM": "SHASUNPHAR", "SREINTFIN": "SREINFRA", "SUBHASPROJ": "SPMLINFRA",
           "SWARAJMAZD": "SMLISUZU", "TATATEA": "TATAGLOBAL", "VATECH": "WABAG", "WELGUJ": "WELCORP", "XLTELENE": "XLENERGY", "ZANDUPHARM": "ZANDUREALT"}

# M2 manual table: absorbed company, successor, successor shares per old share, (rupees of preference shares per old share). Scheme terms.
# Used only if the price parity is within 30%, which catches a wrong ratio or symbol; otherwise the frozen "half the last price" rule
# applies. A successor that lists later: the holding stays at its last price until then. Entries after 2022 were added from the public
# scheme terms without looking at any price. Cash buy-outs (delisting offers) are not mergers and keep the half-price rule.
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
          ("TATACOFFEE", "TATACONSUM", 0.3), ("ISEC", "ICICIBANK", 0.67), ("TV18BRDCST", "NETWORK18", 1.72), ("JSWISPL", "JSWSTEEL", 1 / 22), ("PEL", "PIRAMALFIN", 1.0)]

VANISH = 20                                              # sessions without a trade


def month_ends(days):
    """Positions of the last session of each month. The last month counts only if no weekday of it is left."""
    p = days.to_period("M")
    m = np.flatnonzero(np.r_[p[1:] != p[:-1], (days[-1] + pd.offsets.BDay(1)).to_period("M") != p[-1]])
    return m


def rename_ids(e):
    ids = {}
    for old, new in RENAMED.items():
        t = e.id[e.symbol == new]
        if len(t) and (e.id == f"SYM_{old}").any():
            ids[f"SYM_{old}"] = t.iloc[0]
    k = e.id.isin(ids)
    first = {v: e.date[e.id == v].min() for v in ids.values()}
    e.loc[k, "id"] = e.id[k].map(ids)
    e = e.sort_values(["id", "date"]).drop_duplicates(["id", "date"], keep="last").reset_index(drop=True)
    j = e.index[(e.id.map(first) == e.date)]
    j = j[(j > 0)]
    j = j[e.id.to_numpy()[j] == e.id.to_numpy()[j - 1]]
    prev, f = e.c.to_numpy()[j - 1], e.f.to_numpy()[j]
    e.loc[j, "ret_px"] = e.c.to_numpy()[j] / (prev * f) - 1
    e.loc[j, "ret"] = (e.c.to_numpy()[j] + e["div"].to_numpy()[j]) / (prev * f) - 1
    e.loc[j, "gap_days"] = (e.date.to_numpy()[j] - e.date.to_numpy()[j - 1]) / np.timedelta64(1, "D")
    return e


def roll(x, w, how, mp):
    r = pd.DataFrame(x).rolling(w, min_periods=mp)
    return getattr(r, how)().to_numpy()


class Market:
    """Stocks. All windows are market sessions and use data up to and including the row's own day."""

    def __init__(self, eq, vols=(200, 252, 300)):
        e = rename_ids(eq[~eq.fund].copy())
        self.days = pd.DatetimeIndex(np.sort(e.date.unique()))
        self.ids = np.array(sorted(e.id.unique()))
        T, N = len(self.days), len(self.ids)
        i, j = self.days.get_indexer(e.date), np.searchsorted(self.ids, e.id.to_numpy().astype(str))
        self.sym = np.empty(N, object)
        self.sym[j] = e.symbol.to_numpy()                 # last row wins: latest symbol

        u = e[["symbol", "id", "date"]].sort_values("date").drop_duplicates("symbol", keep="last")
        self.ever = dict(zip(u.symbol, np.searchsorted(self.ids, u.id.to_numpy().astype(str)).tolist()))

        def mat(v, fill=np.nan, dtype=float):
            m = np.full((T, N), fill, dtype)
            m[i, j] = v
            return m
        self.traded = mat(True, False, bool)
        self.lock = mat((e.h == e.l).to_numpy(), True, bool)
        self.f, self.div = mat(e.f, 1.0), mat(e["div"], 0.0)
        self.px = mat(np.where(e.vol > 0, e.value / e.vol.replace(0, np.nan), e.c))
        craw, h, l = mat(e.c), mat(e.h), mat(e.l)
        self.c = pd.DataFrame(craw).ffill().to_numpy()
        self.ret = mat(e.ret)
        F = np.cumprod(self.f, axis=0)
        self.F = F
        self.adj = self.c / F                              # price-adjusted close (splits, bonuses, rights, demergers; not dividends)
        self.hi = h / F
        eqs = pd.DataFrame(mat((e.series == "EQ").to_numpy().astype(float))).ffill().to_numpy() == 1
        row = np.arange(T)[:, None]
        start = np.full((T, N), np.nan)                    # listing (or relisting after a gap over 45 days)
        s = (e.gap_days.isna() | (e.gap_days > 45)).to_numpy()
        start[i[s], j[s]] = i[s]
        self.age = row - pd.DataFrame(start).ffill().to_numpy()
        last = np.where(self.traded, row, np.nan)
        self.idle = row - pd.DataFrame(last).ffill().to_numpy()
        value = np.where(self.traded, mat(e.value), np.where(np.isnan(self.age), np.nan, 0.0))
        self.med = roll(value, 126, "median", 60)
        cnt = roll(self.traded.astype(float), 126, "sum", 126)
        self.any = (self.age + 1 >= 252) & (cnt >= 0.95 * 126)
        self.elig = self.any & eqs
        self.rank = np.full((T, N), 9999, np.int32)        # place by median traded value among eligible names
        med = np.nan_to_num(self.med)
        for t in range(T):
            m = -np.sort(-med[t, self.elig[t]])
            self.rank[t] = np.searchsorted(-m, -med[t], side="left") + 1
        self.vol = {w: roll(self.ret, w, "std", int(0.8 * w)) for w in vols}
        self.high = {w: roll(self.hi, w, "max", int(0.8 * w)) for w in vols}
        va = np.where(self.traded, mat(e.vol.astype(float)) * F, np.where(np.isnan(self.age), np.nan, 0.0))
        self.volratio = np.full((T, N), np.nan)
        with np.errstate(all="ignore"):
            self.volratio[1:] = va[1:] / roll(va, 60, "mean", 60)[:-1]    # average of the 60 sessions before the day
            self.pos = (craw - l) / (h - l)
        n = C.nifty()[: self.days[-1]]
        self.tf = (n.px > n.px.rolling(200).mean()).reindex(self.days, method="ffill").to_numpy()
        self.mkt = n.tri.reindex(self.days, method="ffill").pct_change().to_numpy()
        self.me = month_ends(self.days)
        self.cost = lambda v, buy, rk, slip, stt: C.stock_cost(v, buy, rk, slip, 1, stt)
        self.merge = self._merges()

    def _merges(self):
        """old column -> (new column, ratio, rupees), after the parity check."""
        out, self.merge_log = {}, []
        at = self.ever                                      # every symbol a company has used, so later renames change nothing
        for old, new, r, *pref in MERGED:
            a, b = at.get(old), at.get(new)
            if a is None or b is None or self.idle[-1, a] < VANISH:
                continue
            t = int(len(self.days) - 1 - self.idle[-1, a])
            u = np.flatnonzero(~np.isnan(self.c[t:, b]))        # first session with a successor price
            pref = pref[0] if pref else 0.0
            par = (r * self.c[t + u[0], b] + pref) / self.c[t, a] - 1 if len(u) else np.nan
            ok = abs(par) < 0.30
            self.merge_log.append((str(self.days[t].date()), old, new, round(r, 4), round(float(par), 3), ok))
            if ok:
                out[a] = (b, r, pref)
        return out

    def adj_ret(self, i, a, b):
        """Price b sessions ago to a sessions ago."""
        if i - b < 0:
            return np.full(len(self.ids), np.nan)
        r = self.adj[i - a] / self.adj[i - b] - 1
        return np.where(self.age[i] >= b, r, np.nan)


ETFS = ["NIFTYBEES", "JUNIORBEES", "GOLDBEES", "MON100", "LTGILTBEES"]


class EtfMarket:
    """ETFs on the same session list. px = t+1 open; an open more than 2% from the day's VWAP is a stub print and becomes the VWAP."""

    def __init__(self, days, how="open"):
        self.days, self.ids, self.sym = days, np.array(ETFS), np.array(ETFS, object)
        x = {s: C.etf(s).reindex(days) for s in ETFS}
        g = lambda f: np.column_stack([f(x[s]).to_numpy(float) for s in ETFS])
        raw = g(lambda d: d.c)
        self.traded = ~np.isnan(raw)
        self.lock = ~self.traded | (g(lambda d: d.h) == g(lambda d: d.l))
        self.f, self.div = np.nan_to_num(g(lambda d: d.f), nan=1.0), np.zeros_like(raw)
        self.c = pd.DataFrame(raw).ffill().to_numpy()
        op, vw = g(lambda d: d.o), g(lambda d: d.value / d.vol)
        self.stub = np.abs(op / vw - 1) > 0.02
        self.px = {"open": np.where(self.stub, vw, op), "vwap": vw, "raw": op}[how]
        self.F = np.cumprod(self.f, axis=0)
        self.adj = self.c / self.F
        row = np.arange(len(days))[:, None]
        self.idle = row - pd.DataFrame(np.where(self.traded, row, np.nan)).ffill().to_numpy()
        value = g(lambda d: d.value)
        self.med = pd.DataFrame(np.nan_to_num(value)).rolling(126, min_periods=1).median().to_numpy()
        self.rank = np.ones(raw.shape, np.int32)
        self.merge = {}
        self.me = month_ends(days)
        self.cost = lambda v, buy, rk, slip, stt: C.etf_cost(v, buy, slip)
        # MON100: signals on the latest published NAV. The NAV dated t is out after the open of t+1, so day t uses the NAV of t-1.
        nav = C.mon100_nav()
        nav = nav[: days[-1]]
        r = nav / nav.shift(1)
        fr = np.array([0.001, 0.01, 0.1, 0.2, 0.5])
        k = np.abs(np.log(r.fillna(1).to_numpy()[:, None] / fr))
        nf = pd.Series(np.where(k.min(1) < 0.12, fr[k.argmin(1)], 1.0), nav.index).cumprod()
        navadj = (nav / nf).reindex(days, method="ffill").shift(1).to_numpy()
        m = ETFS.index("MON100")
        self.sig = self.adj.copy()
        self.sig[:, m] = navadj
        self.prem = self.adj[:, m] / navadj - 1
        self.sig = pd.DataFrame(self.sig).to_numpy()


class State:
    """What decide() sees: holdings and equity at the close of day i, and the order methods."""

    def __init__(self, m, K):
        n = len(m.ids)
        self.m, self.qty, self.sell, self.buy = m, np.zeros((K, n)), np.zeros((K, n)), np.zeros((K, n))
        self.entry = np.full((K, n), -1)
        self.cash = self.E = C.CAPITAL
        self.i, self.mem = 0, {}

    def held(self, k):
        """Holdings that are not already on their way out."""
        return (self.qty[k] > 0) & (self.sell[k] < self.qty[k] * 0.999)

    def target(self, k, idx, val):
        """Full reset of book k: shares worth val at the last close, everything else sold."""
        t = np.zeros(len(self.m.ids))
        t[idx] = val / self.m.c[self.i, idx]
        d = t - self.qty[k]
        self.sell[k], self.buy[k] = np.maximum(-d, 0), np.maximum(d, 0)

    def add(self, k, idx, val):
        self.buy[k][idx] = val / self.m.c[self.i, idx]

    def exit(self, k, idx):
        self.sell[k][idx] = self.qty[k][idx]


def simulate(m, decide, cr, i0, K=1, delay=1, slip=1.0, div=True, scrap=0.5, cap=0.01, stt=None):
    """-> daily frame (ret, exposure, turnover, div), trades frame. decide(i, state) places orders for the next session (delay=1) or for
    the same close (delay=0). cap = largest order as a share of the 126-day median traded value (None = no cap). scrap = share of the last price recovered on a vanished name."""
    s, T, trades = State(m, K), len(m.days), []
    E, ex, tu, dv = np.full(T, np.nan), np.zeros(T), np.zeros(T), np.zeros(T)
    E[i0] = C.CAPITAL
    s.i = i0
    s.vanished = []

    def log(i, k, idx, side, q, p, cost):
        trades.append(pd.DataFrame({"date": m.days[i], "id": m.ids[idx], "symbol": m.sym[idx], "side": side, "value": q * p, "price": p,
                                    "cost": cost, "qty": q, "adj": m.F[i, idx], "tranche": k}))

    def fill(i, price):
        ok, rk, st = m.traded[i] & ~m.lock[i], m.rank[i - 1], 0.001 if stt is None else stt(m.days[i])
        room = np.full(len(m.ids), np.inf) if cap is None else np.nan_to_num(cap * m.med[i - 1]) / price[i]   # shares per name per day
        traded = 0.0
        for k in range(K):
            j = np.flatnonzero((s.sell[k] > 0) & ok & (s.qty[k] > 0) & (room > 0))
            if len(j):
                q = np.minimum(np.minimum(s.sell[k][j], s.qty[k][j]), room[j])
                v = q * price[i, j]
                co = m.cost(v, False, rk[j], slip, st)
                s.cash += (v - co).sum()
                s.qty[k][j] -= q
                s.sell[k][j] -= q
                room[j] -= q
                dust = j[s.qty[k][j] * price[i, j] < 1]
                s.qty[k][dust] = s.sell[k][dust] = 0
                traded += v.sum()
                log(i, k, j, "sell", q, price[i, j], co)
        for k in range(K):
            j = np.flatnonzero((s.buy[k] > 0) & ok & (room > 0))
            if len(j):
                q = np.minimum(s.buy[k][j], room[j])
                v = q * price[i, j]
                need = (v + m.cost(v, True, rk[j], slip, st)).sum()
                z = min(1.0, max(s.cash, 0.0) / need)
                if z > 1e-9:
                    q, v = q * z, v * z
                    co = m.cost(v, True, rk[j], slip, st)
                    s.cash -= (v + co).sum()
                    new = j[s.qty[k][j] == 0]
                    s.entry[k][new] = i
                    s.qty[k][j] += q
                    room[j] -= q
                    traded += v.sum()
                    log(i, k, j, "buy", q, price[i, j], co)
            s.buy[k][:] = 0                                 # an unfilled buy lapses; its money stays in cash
        s.sell[s.qty <= 0] = 0
        return traded

    if delay:
        s.E = C.CAPITAL
        decide(i0, s)
    for i in range(i0 + 1, T):
        s.i = i
        s.cash *= 1 + cr[i]
        hold = s.qty > 0
        a = np.flatnonzero(hold.any(0) & ((m.f[i] != 1) | (m.div[i] != 0)))
        if len(a):
            for x in (s.qty, s.sell, s.buy):
                x[:, a] /= m.f[i, a]
            if div:
                d = (s.qty[:, a] * m.div[i, a]).sum()
                s.cash += d
                dv[i] = d / E[i - 1]
        g = np.flatnonzero((s.buy > 0).any(0) & ~hold.any(0) & (m.f[i] != 1))    # ordered yesterday, splits today
        s.buy[:, g] /= m.f[i, g]
        gone = np.flatnonzero(hold.any(0) & (m.idle[i] >= VANISH))
        for j in gone:
            for k in np.flatnonzero(s.qty[:, j] > 0):
                q, p = s.qty[k, j], m.c[i, j]
                if j in m.merge:
                    b, r, pref = m.merge[j]
                    if np.isnan(m.c[i, b]):
                        continue                         # successor not listed yet
                    s.cash += q * pref
                    s.qty[k, b] += q * r
                    s.sell[k, b] += s.sell[k, j] * r
                    s.entry[k, b] = max(s.entry[k, b], s.entry[k, j])
                    s.vanished.append((m.days[i], m.sym[j], q * p / E[i - 1], "converted"))
                    log(i, k, np.array([j]), "convert_out", np.array([q]), np.array([p]), 0.0)
                    log(i, k, np.array([b]), "convert_in", np.array([q * r]), np.array([m.c[i, b]]), 0.0)
                else:
                    p = p * scrap
                    s.cash += q * p
                    s.vanished.append((m.days[i], m.sym[j], q * m.c[i, j] / E[i - 1], "written down"))
                    log(i, k, np.array([j]), "vanished", np.array([q]), np.array([p]), 0.0)
                s.qty[k, j] = s.sell[k, j] = s.buy[k, j] = 0
        tv = fill(i, m.px) if delay else 0.0
        mark = lambda: float(np.nansum(s.qty * m.c[i]))
        s.E = s.cash + mark()
        decide(i, s)
        if not delay:
            tv = fill(i, m.c)
            s.E = s.cash + mark()
        E[i], ex[i], tu[i] = s.E, 1 - s.cash / s.E, tv / E[i - 1]
    d = pd.DataFrame({"ret": pd.Series(E, m.days).pct_change(fill_method=None), "exposure": ex, "turnover": tu, "div": dv}, index=m.days)[i0 + 1:]
    t = pd.concat(trades, ignore_index=True) if trades else pd.DataFrame(columns=["date", "id", "symbol", "side", "value", "price", "cost"])
    d.attrs["vanished"] = s.vanished
    return d, t
