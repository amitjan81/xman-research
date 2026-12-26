"""Back tester A: every cash-equity and ETF trial and baseline, all modes. `python run_equity.py [TRIAL ...]`

Rules: DESIGN.md v2, ideas_equity.md (E1 E2 E3 E5 E6 E7 E9), ideas_quant.md (C1). Readings of unclear points: CHANGES.md, lines tagged [A].
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
import multiprocessing as mp
import sys
import time

import numpy as np
import pandas as pd

import common as C
import engine as G

WORKERS = 20
SM = EM = CR = None                                       # stock market, ETF markets, cash returns: inherited by forked workers
Q = {3, 6, 9, 12}


# ---------------------------------------------------------------- stock rankings: pool of names, best first
def order(m, i, mask, key):
    """Columns in mask sorted by key (small = good), ties by the higher 12-1 return."""
    j = np.flatnonzero(mask & np.isfinite(key))
    return j[np.lexsort((-np.nan_to_num(m.adj_ret(i, 21, 252)[j], nan=-9), key[j]))]


def top(m, i, held, lo=1, hi=200):
    return (m.elig[i] | (m.any[i] & held)) & (m.rank[i] >= lo) & (m.rank[i] <= hi)


def low_vol(m, i, held, look=252):
    return order(m, i, top(m, i, held), m.vol[look][i])


def lowvol_mom(m, i, held, look=252):
    calm = low_vol(m, i, held, look)[:100]
    mask = np.zeros(len(m.ids), bool)
    mask[calm] = True
    return order(m, i, mask, -m.adj_ret(i, 21, look))


def riskadj_mom(m, i, held, look=252):
    mask, sd, z = top(m, i, held), m.vol[look][i], 0
    a, b = m.adj_ret(i, 21, look // 2) / sd, m.adj_ret(i, 21, look) / sd
    mask = mask & np.isfinite(a) & np.isfinite(b)
    if not mask.any():
        return np.array([], int)
    for x in (a, b):
        z = z + (x - x[mask].mean()) / x[mask].std() / 2
    return order(m, i, mask, -z)


def high52(m, i, held, look=252):
    return order(m, i, top(m, i, held, 101, 500), -(m.adj[i] / m.high[look][i]))


def everything(m, i, held, look=252):
    return order(m, i, top(m, i, held), m.rank[i].astype(float))


def ranked(m, rank, n, keep, months, tf, look=252):
    """Rank-and-buffer book. months: one set of rebalancing months per tranche."""
    me, K = set(m.me.tolist()), len(months)

    def decide(i, s):
        if i not in me:
            return
        on = s.mem.setdefault("on", [False] * K)
        for k in range(K):
            if tf and not m.tf[i]:
                if on[k]:
                    s.target(k, [], 0)
                on[k] = False
                continue
            fresh = not on[k]
            if not fresh and m.days[i].month not in months[k]:
                continue
            held = np.zeros(len(m.ids), bool) if fresh else s.held(k)
            pool = rank(m, i, held, look)
            if not len(pool):
                continue
            stay = pool[:keep][held[pool[:keep]]]
            new = pool[~held[pool] & m.elig[i, pool]][: max(0, n - len(stay))]
            s.target(k, np.r_[stay, new], s.E / K / n)
            s.mem.setdefault("picks", []).append((i, k, m.ids[np.r_[stay, new]]))
            on[k] = True
    return decide, K


def jump_drift(m, hold=60, jump=0.05, vol=3.0, slots=20):
    with np.errstate(invalid="ignore"):
        ev = m.elig & (m.rank <= 500) & (m.ret - m.mkt[:, None] >= jump) & (m.volratio >= vol) & (m.pos >= 0.75) & ~m.lock & m.traded

    def decide(i, s):
        held = s.qty[0] > 0
        due = held & (i + 1 - s.entry[0] >= hold)
        s.exit(0, np.flatnonzero(due))
        j = np.flatnonzero(ev[i] & ~held)
        free = slots - int((held & ~due).sum())
        if len(j) and free > 0:
            j = j[np.argsort(-m.volratio[i, j], kind="stable")][:free]
            s.add(0, j, s.E / slots)
            s.mem.setdefault("picks", []).append((i, 0, m.ids[j]))
    decide.events = ev
    return decide, 1


# ---------------------------------------------------------------- ETF books
N_, J_, A_, U_, L_ = range(5)                             # NIFTY, Junior, gold (Au), US, long gilt


def mix(m, months={3}):
    """S1: 20 NIFTY / 15 Junior / 20 gold / 45 liquid. Trades at the close of the signal day."""
    w, me = np.array([0.20, 0.15, 0.20]), set(m.me.tolist())

    def decide(i, s):
        now = s.qty[0, :3] * np.nan_to_num(m.c[i, :3]) / s.E
        off = max(np.abs(now - w).max(), abs(now.sum() - w.sum()))
        if not s.mem.get("in") or (i in me and (m.days[i].month in months or off >= 0.05)):
            s.target(0, np.arange(3), w * s.E)
            s.mem["in"] = True
    return decide, 1


def me_index(m, i):
    return np.searchsorted(m.me, i)


def place(m, i, s, w):
    """Reset to weights w with the MON100 premium rule: no purchase above 3%, full sale above 10%."""
    v = w * s.E
    p = m.prem[i]
    if not p <= 0.03:
        v[U_] = min(v[U_], s.qty[0, U_] * np.nan_to_num(m.c[i, U_]))
    if p > 0.10:
        v[U_] = 0
    j = np.flatnonzero(v > 0)
    s.target(0, j, v[j])


def trend12(m, look=12, target=0.08, drop=None):
    """S2a: 12-month return above the liquid fund's; inverse 60-day volatility, 8% volatility target, no leverage."""
    use = [k for k in (N_, A_, U_, L_) if k != drop]
    cash = C.cash_index().reindex(m.days, method="ffill").to_numpy()
    r = m.sig[1:] / m.sig[:-1] - 1
    r = np.vstack([np.full(5, np.nan), r])

    def decide(i, s):
        q = me_index(m, i)
        if q >= len(m.me) or m.me[q] != i:
            return
        w = np.zeros(5)
        if q >= look:
            b = m.me[q - look]
            on = [k for k in use if m.sig[i, k] / m.sig[b, k] > cash[i] / cash[b]]
            if on:
                x = np.nan_to_num(r[i - 59: i + 1][:, on])
                sd = np.maximum(x.std(0, ddof=1), 1e-6)
                a = 1 / sd / (1 / sd).sum()
                pv = np.sqrt(a @ np.atleast_2d(np.cov(x.T)) @ a * 252)
                w[on] = a * min(1.0, target / pv)
        s.mem.setdefault("picks", []).append((i, 0, w.copy()))
        if w.any() or (s.qty > 0).any():
            place(m, i, s, w)
    return decide, 1


def ten_months(m, i, n=10):
    """Last n month-end values, or None while an ETF has fewer."""
    q = me_index(m, i)
    if q >= len(m.me) or m.me[q] != i or q < n - 1:
        return None
    return m.sig[m.me[q - n + 1: q + 1]]


def trend10(m, n=10):
    """S2b: 20% each while above the average of the last 10 month-ends; weights reset on a change or in March."""
    def decide(i, s):
        v = ten_months(m, i, n)
        if v is None:
            return
        want = np.nan_to_num(v[-1]) > np.where(np.isnan(v).any(0), np.inf, v.mean(0))
        s.mem.setdefault("picks", []).append((i, 0, want.copy()))
        have = s.held(0)
        p = m.prem[i]
        if p > 0.10 or (not have[U_] and not p <= 0.03):
            want[U_] = False
        if (want != have).any() or m.days[i].month == 3:
            place(m, i, s, want * 0.20)
    return decide, 1


def fixed5(m):
    """Baseline: 20% each, always held once an ETF has the 10 month-ends S2b needs. Reset in March and when one joins."""
    def decide(i, s):
        v = ten_months(m, i)
        if v is None:
            return
        want = ~np.isnan(v).any(0)
        if (want != s.held(0)).any() or m.days[i].month == 3:
            s.target(0, np.flatnonzero(want), 0.20 * s.E)
    return decide, 1


def equal_risk(m):
    """Baseline: NIFTY, gold, gilt by inverse 252-day volatility, fully invested, no signal. Reset in March and when gilt joins."""
    r = np.vstack([np.full(5, np.nan), m.adj[1:] / m.adj[:-1] - 1])

    def decide(i, s):
        v = ten_months(m, i, 12)
        if v is None:
            return
        want = ~np.isnan(v).any(0)
        want[[J_, U_]] = False
        if (want != s.held(0)).any() or m.days[i].month == 3:
            j = np.flatnonzero(want)
            a = 1 / np.nanstd(r[i - 251: i + 1][:, j], axis=0, ddof=1)
            s.target(0, j, s.E * a / a.sum())
    return decide, 1


def hold_nifty(m):
    def decide(i, s):
        if not s.mem.get("in"):
            s.target(0, np.array([N_]), np.array([s.E]))
            s.mem["in"] = True
    return decide, 1


# ---------------------------------------------------------------- the list of runs
def hist_stt(day):
    return 0.00125 if day < pd.Timestamp("2013-06-01") else 0.001


STOCK_MODES = {"base": {}, "slip2": {"slip": 2.0}, "px": {"div": False}, "hist_stt": {"stt": hist_stt}, "loss": {"scrap": 0.0, "exits": False}, "n_scrapfull": {"scrap": 1.0, "exits": False}, "n_half": {"exits": False}}
ETF_MODES = {"base": {}, "slip2": {"slip": 2.0}, "px": {"div": False}, "n_vwapfill": {"mk": "vwap"}, "n_nocap": {"cap": None}}      # base obeys the 1% order cap (pre-final ruling 1)


def shift(months):
    return [{(x % 12) + 1 for x in g} for g in months]


def specs():
    """trial -> (kind, builder kwargs, extra modes)"""
    S = {}

    def stock(name, rank, keep, months, tf, sens=True):
        base = dict(rank=rank, n=30, keep=keep, months=months, tf=tf)
        ex = {}
        if sens:
            ex = {"n_hold20": {**base, "n": 20, "keep": round(keep * 2 / 3)}, "n_hold40": {**base, "n": 40, "keep": round(keep * 4 / 3)},
                  "n_look200": {**base, "look": 200}, "n_look300": {**base, "look": 300}}
            if rank is not high52:                         # S11 trades every month, so it has no other month
                ex.pop("n_look300")
                ex["n_month"] = {**base, "months": shift(months)}
        S[name] = ("ranked", base, ex)
    ms = [{3, 9}]
    stock("S6", low_vol, 60, ms, False)
    stock("B_S6TF", low_vol, 60, ms, True, False)
    stock("S8", lowvol_mom, 50, [Q], True)
    stock("S8u", lowvol_mom, 50, [Q], False)
    stock("S9", riskadj_mom, 60, [{6, 12}, {3, 9}], True)
    stock("S9u", riskadj_mom, 60, [{6, 12}, {3, 9}], False)
    stock("S11", high52, 90, [set(range(1, 13))], True)
    stock("S11u", high52, 90, [set(range(1, 13))], False)
    for nm, tf in (("B_EW200", False), ("B_EW200TF", True)):
        S[nm] = ("ranked", dict(rank=everything, n=200, keep=200, months=ms, tf=tf), {})
    S["S12"] = ("jump", {}, {"n_hold40d": {"hold": 40}, "n_hold80d": {"hold": 80}, "n_jump7": {"jump": 0.07}, "n_vol2": {"vol": 2.0}})
    S["S1"] = ("mix", {}, {"n_sep": {"months": {9}}})
    S["S2a"] = ("trend12", {}, {"n_look9": {"look": 9}, "n_look15": {"look": 15}, "n_vol6": {"target": 0.06}, "n_vol10": {"target": 0.10},
                                **{f"loo_{G.ETFS[k]}": {"drop": k} for k in (N_, A_, U_, L_)}})
    S["S2b"] = ("trend10", {}, {"n_ma8": {"n": 8}, "n_ma12": {"n": 12}})
    S["B_ERC"] = ("equal_risk", {}, {})
    S["B_5ETF"] = ("fixed5", {}, {})
    return S


BUILD = {"ranked": ranked, "jump": jump_drift, "mix": mix, "trend12": trend12, "trend10": trend10, "equal_risk": equal_risk, "fixed5": fixed5}


def jobs(only=None):
    out = []
    for t, (kind, kw, extra) in specs().items():
        if only and t not in only:
            continue
        modes = STOCK_MODES if kind in ("ranked", "jump") else ETF_MODES
        out += [(t, md, kind, kw, o) for md, o in modes.items()]
        out += [(t, md, kind, k2, {}) for md, k2 in extra.items()]
    return out


def start(m):
    return int(np.searchsorted(m.days, C.START) - 1)      # last session of 2010: first signal; first trade in 2011


def run(job):
    t, mode, kind, kw, o = job
    o = dict(o)
    stock = kind in ("ranked", "jump")
    m = SM if stock else EM[o.pop("mk", "open")]
    o.setdefault("cap", 0.01)
    dec, K = BUILD[kind](m, **kw)
    d, tr = G.simulate(m, dec, CR, start(m), K, delay=0 if kind == "mix" else 1, **o)
    van = d.attrs.pop("vanished")
    if mode == "base":
        tr.to_parquet(C.OUT / f"trades_{'final_' if C.FINAL else ''}{t}.parquet", index=False)
    C.save(t, d.ret, mode, exposure=d.exposure, turnover=d.turnover, div=d["div"])
    return t, mode, van if mode == "base" else []


def load():
    global SM, EM, CR
    SM = G.Market(C.load_eq())
    EM = {h: G.EtfMarket(SM.days, h) for h in ("open", "vwap", "raw")}
    CR = C.cash_returns(SM.days).to_numpy()


def main():
    t0 = time.time()
    C.OUT.mkdir(exist_ok=True)
    load()
    t1 = time.time()
    js = jobs(set(sys.argv[1:]))
    with mp.get_context("fork").Pool(WORKERS) as p:
        res = p.map(run, js, chunksize=1)
    van = pd.DataFrame([(t, *v) for t, _, vs in res for v in vs], columns=["trial", "date", "symbol", "weight", "how"])
    van.to_csv(C.OUT / f"vanished_equity{'_final' if C.FINAL else ''}.csv", index=False)
    pd.DataFrame(SM.merge_log, columns=["last_day", "old", "new", "ratio", "parity", "used"]).to_csv(
        C.OUT / f"mergers_equity{'_final' if C.FINAL else ''}.csv", index=False)
    print(f"{len(js)} runs | load {t1 - t0:.0f}s, runs {time.time() - t1:.0f}s | holdings that stopped trading: {len(van)}")


if __name__ == "__main__":
    main()
