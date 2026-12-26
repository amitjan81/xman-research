"""Futures and options trials S3 S4 S5 S7 S10 S13 S14 S15 and baselines B_NIFTYconst, B_DELTA, B_S10mid (DESIGN.md v2).

python run_derivatives.py            all trials, all modes -> out/nav_*/<trial>__<mode>.parquet, out/trades_<trial>.parquet
python run_derivatives.py S3 S4      a subset
Runs unchanged under ONE_CRORE_FINAL=1. Readings of ambiguous rules are logged in CHANGES.md, tagged [B].
"""
import json
import multiprocessing as mp
import sys
import time

import numpy as np
import pandas as pd

import common as C
from derivs_engine import Book, Data, Puts, Strategy, Tranche, put_iv, put_px

near = lambda x: int(np.floor(x + 0.5))
D = P = None                                          # shared with the worker processes by fork


# ---------------------------------------------------------------- strategies
class S3(Strategy):
    """Trend-gated, volatility-targeted NIFTY futures (C2)."""
    def __init__(self, look=12, decay=0.94, target=0.10, cap=1.5):
        self.look, self.decay, self.target, self.cap = look, decay, target, cap

    def start(self, b):
        super().start(b)
        r = self.D.mret
        v = np.full(len(r), np.nan)
        v[20] = np.mean(r[1:21] ** 2)
        for i in range(21, len(r)):
            v[i] = self.decay * v[i - 1] + (1 - self.decay) * r[i] ** 2
        self.raw = np.minimum(self.cap, self.target / np.sqrt(v * 252)) / C.NIFTY_LOT           # target in lots, unrounded
        x = C.nifty()[["tri"]].assign(cash=lambda x: C.cash_index().reindex(x.index, method="ffill"))      # reaches back to December 2009
        self.past = x.groupby(x.index.year * 12 + x.index.month - 1).last()
        self.long, self.size = False, np.nan
        self.size = self.raw[np.flatnonzero(self.D.week_end[: self.D.i0 + 1])[-1]]

    def after(self, i):
        D = self.D
        if not (D.week_end[i] or D.month_end[i]):
            return
        if D.week_end[i]:
            self.size = self.raw[i]
        if D.month_end[i]:
            y = int(D.month[i]) - self.look
            self.long = y in self.past.index and D.tri[i] / self.past.tri[y] > D.cashidx[i] / self.past.cash[y]
        cur = self.b.lots("NIFTY")
        if not self.long:
            t = 0
        elif cur == 0 or abs(self.size - cur) >= 1:
            t = near(self.size)
        else:
            t = cur
        self.b.orders["NIFTY"] = t


class Const(Strategy):
    """Constant NIFTY futures exposure as a share of equity, fractional lots, reset at each month-end."""
    def __init__(self, exposure):
        self.x = exposure / C.NIFTY_LOT

    def after(self, i):
        if i == self.D.i0:
            self.b.orders["NIFTY"] = self.x
        elif self.D.month_end[i]:
            drift = self.b.notional("NIFTY") / self.b.E / C.NIFTY_LOT
            self.b.orders["NIFTY"] = self.b.lots("NIFTY") + self.x - drift


class S4(Strategy):
    """Monthly NIFTY 25/10-delta put credit spread (C3, ruling M8)."""
    def __init__(self, ds=0.25, dl=0.10, band=0.05, risk=0.06):
        self.ds, self.dl, self.band, self.risk = ds, dl, band, risk

    def start(self, b):
        super().start(b)
        self.exp = {int(y): int(e) for y, e in self.D.nexp}
        self.ym, self.meta = None, []

    def _greeks(self, i, y, k, p):
        D = self.D
        ex = P.row(y, i)[4]
        T = (ex - D.cal[i]).days / 365
        j = max(0, i - 63)
        r = np.log(D.cashidx[i] / D.cashidx[j]) / ((D.cal[i] - D.cal[j]).days / 365)
        F = D.con["NIFTY", y].get("c", i)
        iv = put_iv(F, k, T, r, p)
        return F, T, r, iv, put_px(F, k, T, r, iv)[1]

    def at_close(self, i):
        D, b = self.D, self.b
        if b.opt:                                                            # exit at the close of the day before expiry
            if i >= D.con["NIFTY", self.ym].e[i - D.con["NIFTY", self.ym].i0] - 1:
                k, c, s, n, _ = P.row(self.ym, i)
                for t in list(b.opt):
                    q = int(np.searchsorted(k, t.strike))
                    if n[q] > 0:
                        b._close(b.opt, t, c[q], "day before expiry")
                    else:
                        b._close(b.opt, t, s[q], "untraded: settlement", slip=2 * b.slip)
                        b.log.append((D.cal[i], f"PE {t.strike:.0f}", "exit leg untraded"))
                b.optdelta = b.optmargin = 0.0
            return
        past = [y for y, e in self.exp.items() if e < i]
        if not past:
            return
        y0 = max(past)
        if D.fno[self.exp[y0] + 1: i].any():                                 # only the first F&O session after expiry
            return
        y = y0 + 1
        k, c, s, n, _ = P.row(y, i)
        ok = (n > 0) & (c > 0) & (k < D.px[i] * 1.02)
        F, T, r, iv, dl = self._greeks(i, y, k[ok], c[ok])
        k, c, dl = k[ok], c[ok], -dl
        pick = lambda x: (lambda e: int(np.nanargmin(e)) if np.isfinite(e).any() else None)(np.where(np.abs(dl - x) <= self.band + 1e-12, np.abs(dl - x), np.nan))
        a, z = pick(self.ds), pick(self.dl)
        why = "no short strike in band" if a is None else "no long strike in band" if z is None else None
        if why is None and k[a] <= k[z]:
            why = "strikes crossed"
        if why is None:
            loss = (k[a] - k[z]) - (c[a] - c[z])
            q = int(np.floor(self.risk / (loss * C.NIFTY_LOT / D.px[i]))) if loss > 0 else 0
            why = None if q > 0 else "no whole spread fits"
        if why:
            b.log.append((D.cal[i], "S4", why))
            return
        self.ym = y
        b.ntid += 1
        u = q * C.NIFTY_LOT * b.E / D.px[i]
        self.maxloss = u * loss
        for side, x in ((1, z), (-1, a)):
            b._open(b.opt, Tranche(sym="NIFTY PE", ym=y, kind="OPT", side=side, lots=q, units=u, px=c[x], tid=b.ntid, how="entry", strike=k[x]))
        self.iv = {}
        v = D.vix[max(0, i - 251): i + 1]
        self.meta.append(dict(trade_id=b.ntid, entry=D.cal[i], fut=F, spot=D.px[i], short=k[a], long=k[z], d_short=dl[a], d_long=dl[z], credit=c[a] - c[z],
                              spreads=q, vix=D.vix[i], vix_high=bool(D.vix[i] > np.nanpercentile(v, 80))))

    def mark_options(self, i):
        b = self.b
        if not b.opt:
            return
        k, c, s, n, _ = P.row(self.ym, i)
        K = np.array([t.strike for t in b.opt])
        q = np.searchsorted(k, K)
        for t, x in zip(b.opt, s[q]):
            if 0 <= x < t.strike:
                b._move(t, x)
        F, T, r, iv, dl = self._greeks(i, self.ym, K, np.array([t.mark for t in b.opt]))
        for j, t in enumerate(b.opt):
            if not np.isnan(iv[j]):
                self.iv[t.strike] = iv[j]
            d = put_px(F, t.strike, T, r, self.iv.get(t.strike, 0.2))[1]
            K[j] = t.side * t.units * d * F
        b.optdelta = K.sum()
        short = max(b.opt, key=lambda t: t.strike)
        b.optmargin = self.maxloss + 0.02 * short.units * self.D.px[i]


class S5(Strategy):
    """Turn-of-month NIFTY futures (C4): 6 lots from the second-last close of the month to the third close of the next."""
    def __init__(self, before=1, after=3, lots=6):
        self.before, self.aft, self.n = before, after, lots

    def at_close(self, i):
        D, b = self.D, self.b
        cur = b.lots("NIFTY")
        if cur and self.until < D.month[i] or cur and self.until == D.month[i] and D.sess_no[i] >= self.aft:
            b.execute({"NIFTY": 0}, "c")
        elif not cur and D.left[i] <= self.before and (D.left[i] == self.before or not D.fno[i - 1]):
            y = int(D.month[i]) + 1                                          # contract expiring next month
            px = D.con["NIFTY", y].get("c", i)
            if not np.isnan(px):
                b.enter("NIFTY", y, self.n, px, "signal")
                self.until = y


class StockPick(Strategy):
    """Shared by S7 and S10: rebalancing of a stock leg at the next session's VWAP."""
    def place(self, i, names, total, keep=()):
        b = self.b
        w = total * b.E / len(names) if len(names) else 0.0
        b.sorders = {k: 0.0 for k in b.stk if k not in names}
        b.sorders.update({k: w for k in names})

    def book_beta(self, i):
        v = {k: self.b.stock_value(k) for k in self.b.stk}
        B = self.D.beta()[i]
        return sum(x * np.nan_to_num(B[self.D.col[k]], nan=1.0) for k, x in v.items())          # Rs of beta-weighted value


class S7(StockPick):
    """Low-volatility 30 on 80% of capital; NIFTY futures short of value x beta while the trend filter is off (E3, E4)."""
    def __init__(self, sma=200, hedge=True, invest=0.80, n=30, buffer=60):
        self.sma, self.hedge, self.invest, self.n, self.buffer = sma, hedge, invest, n, buffer

    def select(self, i):
        D = self.D
        ok = D.eq[i] & (D.age[i] >= 252) & (D.freq[i] >= 0.95) & (D.rank[i] <= 200)
        v = np.where(ok, D.vol(252, 200)[i], np.nan)
        order = [D.ids[j] for j in np.argsort(np.where(np.isnan(v), np.inf, v), kind="stable")[: np.isfinite(v).sum()]]
        pos = {k: r for r, k in enumerate(order, 1)}
        hold = [k for k in self.b.stk if pos.get(k, 1e9) <= self.buffer]
        hold = sorted(hold, key=pos.get)[: self.n]
        return hold + [k for k in order if k not in hold][: self.n - len(hold)]

    def after(self, i):
        D, b = self.D, self.b
        if not D.month_end[i]:
            return
        beta = self.book_beta(i)
        if D.month[i] % 12 + 1 in (3, 9) or i == D.i0:                       # the book starts invested
            names = self.select(i)
            self.place(i, names, self.invest)
            beta = self.invest * b.E * np.nanmean([D.beta()[i, D.col[k]] for k in names])
        off = self.hedge and not D.px[i] > D.sma[self.sma][i]
        b.orders["NIFTY"] = -int(np.floor(max(beta, 0) / (C.NIFTY_LOT * b.E))) if off else 0


class S10(StockPick):
    """Risk-adjusted momentum winners, 65% of capital, against a beta-matched index short (C5)."""
    def __init__(self, n=30, legs=(273, 147), mid=False, invest=0.65):
        self.n, self.legs, self.mid, self.invest = n, legs, mid, invest

    def start(self, b):
        super().start(b)
        self.first_mid = None
        if self.mid:
            x = C.index_close(["NIFTY MIDCAP 50", "CNX MIDCAP 50"])
            col = [c for c in x.columns if "close" in c.lower()][0]
            self.mret = pd.to_numeric(x[col], errors="coerce").reindex(self.D.cal).pct_change(fill_method=None).to_numpy()

    def select(self, i):
        D = self.D
        ok = (D.rank[i] <= 200) & D.eq[i]
        v, z = D.vol()[i], 0
        for far in self.legs:
            x = np.where(ok, D.mom(i, far) / v, np.nan)
            z = z + (x - np.nanmean(x)) / np.nanstd(x) if np.isfinite(x).sum() > self.n else np.nan
        z = np.where(D.first <= i - 273, z, np.nan)
        tie = np.nan_to_num(D.mom(i, 252))
        order = np.lexsort((-tie, np.where(np.isnan(z), np.inf, -z)))[: min(self.n, int(np.isfinite(z).sum()))]
        return [D.ids[j] for j in order]

    def mid_beta(self, i, k):
        r, m = self.D.R[i - 251: i + 1, self.D.col[k]], self.mret[i - 251: i + 1]
        g = ~np.isnan(r) & ~np.isnan(m)
        return np.cov(r[g], m[g])[0, 1] / np.var(m[g], ddof=1) if g.sum() > 200 else 1.0

    def after(self, i):
        D, b = self.D, self.b
        if not D.month_end[i]:
            return
        w = {k: b.stock_value(k) for k in b.stk}
        if D.month[i] % 12 + 1 in (6, 12):
            names = self.select(i)
            if names:
                self.place(i, names, self.invest)
                w = {k: self.invest * b.E / len(names) for k in names}
        sym = "NIFTY"
        if self.mid and D.front("MIDCPNIFTY", i, b.roll):
            sym, self.first_mid = "MIDCPNIFTY", self.first_mid or i
            b.orders["NIFTY"] = 0
        B = {k: self.mid_beta(i, k) if sym == "MIDCPNIFTY" else np.nan_to_num(D.beta()[i, D.col[k]], nan=1.0) for k in w}
        b.orders[sym] = -near(sum(w[k] * B[k] for k in w) / (b.share(sym) * b.E))


class StockFut(Strategy):
    """Shared by S13-S15: the 150 most-traded stock futures, one-lot positions, NIFTY offset of the remaining beta."""
    def sbeta(self, i):
        return 0.6 * self.D.beta()[i] + 0.4

    def universe(self, i):
        D = self.D
        return (D.torank[i] <= 150) & (D.age[i] >= 240) & np.isfinite(D.beta()[i]) if D.fno[i] else np.zeros(len(D.ids), bool)

    def set_book(self, i, target):
        """Queue target {id: lots}, close everything else, hedge the net beta to the nearest NIFTY lot."""
        b, D = self.b, self.D
        for s in b.fut:
            if s in D.col and s not in target:
                b.orders[s] = 0
        b.orders.update(target)
        self.hedge(i, target)

    def hedge(self, i, target):
        b, D, B = self.b, self.D, self.sbeta(i)
        net = sum((b.notional(k) / b.E if b.lots(k) == q else q * b.stock_lot) * np.nan_to_num(B[D.col[k]], nan=1.0) for k, q in target.items())
        b.orders["NIFTY"] = -near(net / C.NIFTY_LOT)


class S13(StockFut):
    """Low-beta minus high-beta stock futures (C6): long 10, short 5."""
    def __init__(self, longs=10, shorts=5, w=252):
        self.nl, self.ns, self.w = longs, shorts, w

    def after(self, i):
        D = self.D
        if not D.month_end[i]:
            return
        B = np.where(self.universe(i), D.beta(self.w, int(self.w * 0.95))[i], np.nan)
        order = np.argsort(np.where(np.isnan(B), np.inf, B), kind="stable")[: int(np.isfinite(B).sum())]
        if len(order) < self.nl + self.ns:
            return
        self.set_book(i, {**{D.ids[j]: 1 for j in order[: self.nl]}, **{D.ids[j]: -1 for j in order[-self.ns:]}})


class S14(StockFut):
    """Volume-shock drift, both sides, 20 trading days, at most 8 open (C7)."""
    def __init__(self, hold=20, size=3.0, volume=3.0, slots=8):
        self.hold, self.size, self.volume, self.slots = hold, size, volume, slots

    def start(self, b):
        super().start(b)
        self.until = {}
        self.z, self.v = self.D.shock()

    def at_close(self, i):
        b, D = self.b, self.D
        held = [k for k in b.fut if k in D.col]
        self.until = {k: self.until.get(k, i + self.hold) for k in held}
        due = {k: 0 for k in held if self.until[k] <= i}
        b.execute(due, "c")                                                  # an untraded contract is tried again next close
        self.until = {k: u for k, u in self.until.items() if k in b.fut}

    def after(self, i):
        b, D = self.b, self.D
        held = {k: b.lots(k) for k in b.fut if k in D.col}
        z, v = self.z[i], self.v[i]
        with np.errstate(invalid="ignore"):
            hit = np.flatnonzero(self.universe(i) & ~D.act[i] & (np.abs(z) >= self.size) & (v >= self.volume))
        new = {}
        for j in sorted(hit, key=lambda j: -v[j]):
            if len(held) + len(new) >= self.slots:
                break
            if D.ids[j] not in held:
                new[D.ids[j]] = 1 if z[j] > 0 else -1
        b.orders.update(new)
        self.hedge(i, {**held, **new})


class S15(StockFut):
    """Long-short momentum in stock futures (C8): 8 and 8, or 4 and 4 when the book's own 126-day volatility is above 12%."""
    def __init__(self, n=8, cut=True):
        self.n, self.cut = n, cut

    def after(self, i):
        D, b = self.D, self.b
        if not D.month_end[i]:
            return
        x = np.where(self.universe(i), D.mom(i, 252) / D.vol()[i], np.nan)
        n = self.n
        if self.cut and len(b.rows) >= 126:
            e = np.r_[C.CAPITAL, [r[2] for r in b.rows]]
            r = (e[1:] / e[:-1] - 1)[-126:] - D.rc[i - 125: i + 1]
            n = self.n // 2 if r.std(ddof=1) * 252 ** 0.5 > 0.12 else self.n
        order = np.argsort(np.where(np.isnan(x), np.inf, -x), kind="stable")[: int(np.isfinite(x).sum())]
        if len(order) >= 2 * n:
            self.set_book(i, {**{D.ids[j]: 1 for j in order[:n]}, **{D.ids[j]: -1 for j in order[-n:]}})


# ---------------------------------------------------------------- jobs
COST = {"base": {}, "slip2": {"slip": 2.0}, "hist_stt": {"hist": True}}
LOTS = {**COST, "lot51": {"stock_lot": 0.051}, "lot79": {"stock_lot": 0.079}}
TRIALS = {
    "S3": (S3, COST, {"n_look9": dict(look=9), "n_look15": dict(look=15), "n_decay97": dict(decay=0.97)}),
    "S4": (S4, COST, {"n_short20": dict(ds=0.20), "n_short30": dict(ds=0.30), "n_long15": dict(dl=0.15)}),
    "S5": (S5, COST, {"n_in1early": dict(before=2), "n_out2": dict(after=2), "n_out4": dict(after=4)}),
    "S7": (S7, {**COST, "pxonly": {"use_div": False}, "n_roll2": {"roll": 2}, "n_vanish0": {"vanish": 0.0}, "n_vanish100": {"vanish": 1.0}},
           {"n_sma150": dict(sma=150), "n_sma250": dict(sma=250), "n_nohedge": dict(hedge=False), "n_nohedge100": dict(hedge=False, invest=1.0)}),
    "S10": (S10, {**COST, "pxonly": {"use_div": False}, "n_vanish0": {"vanish": 0.0}, "n_vanish100": {"vanish": 1.0}}, {"n_top20": dict(n=20), "n_top40": dict(n=40), "n_only12m": dict(legs=(273,))}),
    "S13": (S13, LOTS, {"n_6x3": dict(longs=6, shorts=3), "n_beta126": dict(w=126)}),
    "S14": (S14, LOTS, {"n_hold10": dict(hold=10), "n_hold40": dict(hold=40), "n_size25": dict(size=2.5), "n_size35": dict(size=3.5)}),
    "S15": (S15, LOTS, {"n_6": dict(n=6), "n_10": dict(n=10), "n_nocut": dict(cut=False)}),
}
BASE = ["B_NIFTYconst", "B_DELTA", "B_S10mid"]


def jobs(names):
    out = []
    for t in names:
        if t in TRIALS:
            cls, book, nb = TRIALS[t]
            roll = {"roll": 1} if t == "S7" else {}                          # E4: roll one session before expiry
            out += [(t, m, cls, {}, {**roll, **k}) for m, k in book.items()] + [(t, m, cls, k, roll) for m, k in nb.items()]
    return out


def simulate(cls, sk, bk):
    s, b = cls(**sk), Book(D, **bk)
    return s, b, b.run(s)


def work(job):
    t, m, cls, sk, bk = job
    s, b, r = simulate(cls, sk, bk)
    if t == "B_S10mid":
        r = r[D.cal[s.first_mid + 1]:]
    C.save(t, r.ret, m, **{c: r[c] for c in ("net_exp", "gross_exp", "turnover", "margin", "equity", "stock", "optdelta")})
    tr = pd.DataFrame(b.trades)
    if m == "base":
        if t == "S4":
            tr = tr.merge(pd.DataFrame(s.meta).drop(columns="entry"), on="trade_id", how="left")
        tr.to_parquet(C.OUT / f"trades_{t}.parquet")
        pd.DataFrame(b.log, columns=["date", "symbol", "event"]).to_csv(C.OUT / f"log_{t}.csv", index=False)
    return t, m, float(r.net_exp[C.START:].mean()), len(b.log)


def load_data():
    global D, P
    D = Data()
    D.beta(), D.vol()
    P = Puts(D)
    return D, P


def main(names):
    t0 = time.time()
    load_data()
    D.beta(126, 119), D.vol(252, 200), D.shock()
    print(f"data {time.time() - t0:.0f}s; {len(D.xdiv)} extraordinary dividends adjusted", flush=True)
    todo = jobs(names)
    with mp.get_context("fork").Pool(min(20, max(1, len(todo)))) as pool:
        res = {(t, m): x for t, m, x, _ in pool.imap_unordered(work, todo, chunksize=1)}
    more = []
    for t, src in (("B_NIFTYconst", "S3"), ("B_DELTA", "S4")):
        if (src, "base") in res:
            more += [(t, m, Const, {"exposure": res[src, "base"]}, k) for m, k in COST.items()]
    if "S10" in names:
        more += [("B_S10mid", m, S10, {"mid": True}, k) for m, k in COST.items()]
    if more:
        with mp.get_context("fork").Pool(min(9, len(more))) as pool:
            pool.map(work, more, chunksize=1)
    print(f"done {len(todo) + len(more)} runs in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main(sys.argv[1:] or list(TRIALS))
