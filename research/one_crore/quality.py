"""Price-path quality score for the 52-week-high strategy (QUALITY.md v2).   ONE_CRORE_FINAL=1 ./capped.sh 20G python quality.py"""
import multiprocessing as mp
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import pandas as pd

import common as C
import engine as G
import run_equity as Q

C.CAPITAL = 15e5
C.PERIODS |= {"six": ("2021-01-01", "2026-12-24"), "h1": ("2021-01-01", "2023-12-31"), "h2": ("2024-01-01", "2026-12-24"), "oct": ("2024-10-01", "2026-12-24")}
WORKERS, RUNS = 10, 1000
M = CR = I0 = SPECIAL = None
X = np.arange(252) - 125.5


def measures(m, i, j):
    """Raw measures for columns j at close i; small = good. Last row flags names with too little history."""
    a = np.log(m.adj[i - 252: i + 1, j])
    r = np.diff(a, axis=0)
    y = a[1:] - a[1:].mean(0)
    slope = X @ y / (X @ X)
    r2 = np.clip(slope ** 2 * (X @ X) / (y ** 2).sum(0), 0, 1)
    top = -np.sort(-r, axis=0)
    m1 = lambda z: np.sign(z.sum(0)) * ((z < 0).mean(0) - (z > 0).mean(0))
    return {"M1": m1(r), "M2": top[:5].sum(0) / np.where(r > 0, r, 0).sum(0), "M3": -r2 * np.sign(slope),
            "M4": (-np.sort(-(np.exp(r[-21:]) - 1), axis=0))[:5].mean(0), "M1skip": m1(r[:-21])}, m.traded[i - 251: i + 1, j].sum(0) < 200


def quality_order(m, i, p, kind, rng=None):
    """Pool p (best on closeness first) -> best quality first."""
    if kind == "rand":
        return rng.permutation(p)
    rev = kind.startswith("rev:")
    k = kind[4:] if rev else kind
    q, thin = measures(m, i, p)
    rk = {x: pd.Series(np.where(thin, np.inf, v)).rank().to_numpy() for x, v in q.items()}
    s = sum(rk[x] for x in ("M1", "M2", "M3", "M4")) / 4 if k == "V1" else rk["M1" if k == "V2" else k]
    mom = np.nan_to_num(m.adj_ret(i, 21, 252)[p], nan=-9)
    return p[np.lexsort((-mom, -s if rev else s))]


def book(m, kind, read=20, seed=None):
    per = m.days.to_period("M")
    pos = pd.Series(1, m.days).groupby(per).cumsum().to_numpy()
    size = pd.Series(1, m.days).groupby(per).transform("size").to_numpy()
    sig = set(m.me.tolist()) if read == 20 else set(np.flatnonzero(pos == np.minimum(read, size)).tolist())
    sig = {i for i in sig if i > I0} | {I0}
    rng, held_back, picks = np.random.default_rng(seed), {}, []

    def decide(i, s):
        if "o" in held_back:                                      # yesterday's trade day was special: send the orders now
            s.sell[:], s.buy[:] = (x / m.f[i] for x in held_back.pop("o"))
        if i in sig:
            held = s.held(0) if i > I0 else np.zeros(len(m.ids), bool)
            pool = Q.high52(m, i, held)
            if kind == "base":
                stay = pool[:90][held[pool[:90]]]
                new = pool[~held[pool] & m.elig[i, pool]][: max(0, 30 - len(stay))]
            else:
                o = quality_order(m, i, pool[:90], kind, rng)
                stay = o[:60][held[o[:60]]]
                new = o[~held[o] & m.elig[i, o]][: max(0, 30 - len(stay))]
            s.target(0, np.r_[stay, new], s.E / 30)
            picks.append((i, set(np.r_[stay, new].tolist())))
        if i + 1 in SPECIAL and ((s.sell > 0).any() or (s.buy > 0).any()):
            held_back["o"] = s.sell.copy(), s.buy.copy()
            s.sell[:], s.buy[:] = 0, 0
    return decide, picks


def martin(d):
    n = (1 + d.ret).cumprod()
    dd = n / np.maximum(n.cummax(), 1) - 1
    return C.metrics(d, "six")["excess"] / np.sqrt((dd ** 2).mean())


def run(job):
    kind, read, slip, seed = job
    dec, picks = book(M, kind, read, seed)
    d, tr = G.simulate(M, dec, CR, I0, 1, slip=slip)
    d["cash"] = C.cash_returns(d.index)
    a = C.metrics(d, "six")
    out = {"kind": kind, "read": read, "slip": slip, "seed": seed, "cagr": a["cagr"], "sharpe": a["sharpe"], "worst_fall": a["maxdd"], "martin": martin(d), "exposure": d.exposure.mean(),
           "turnover": d.turnover.sum() / 5.98, "h1": C.metrics(d, "h1")["cagr"], "h2": C.metrics(d, "h2")["cagr"], "oct": C.metrics(d, "oct")["cagr"], "orders": len(tr) / 5.98,
           "cost": tr.cost.sum() / (1 + d.ret).cumprod().mean() / C.CAPITAL / 5.98}
    return out, ((d, tr, picks) if seed is None and read == 20 and slip == 1.0 else None)


def after_tax(d, tr):
    """FIFO lots; 20.8% short, 13% long above Rs 1.25 lakh a year, dividends 31.2%, losses carried forward; paid each 31 March; everything sold at the end."""
    E = C.CAPITAL * (1 + d.ret).cumprod()
    lots, g = {}, []
    for t in tr.itertuples():
        u = t.qty * t.adj
        if t.side in ("buy", "convert_in"):
            lots.setdefault(t.id, []).append([u, (t.value + t.cost) / u, t.date])
            continue
        p, left = (t.value - t.cost) / u, u
        while left > 1e-9 * u and lots.get(t.id):
            b = lots[t.id][0]
            x = min(left, b[0])
            g.append((t.date, x * (p - b[1]), (t.date - b[2]).days > 365))
            b[0], left = b[0] - x, left - x
            if b[0] <= 1e-9 * u:
                lots[t.id].pop(0)
    col = {k: n for n, k in enumerate(M.ids)}
    end = d.index[-1]
    g += [(end, b[0] * (M.adj[-1, col[k]] - b[1]), (end - b[2]).days > 365) for k, v in lots.items() for b in v]
    g = pd.DataFrame(g, columns=["date", "gain", "long"])
    fy = lambda x: x.year + (x.month > 3)
    g["fy"] = [fy(x) for x in g.date]
    div = (d["div"] * E.shift(1).fillna(C.CAPITAL)).groupby([fy(x) for x in d.index]).sum()
    k, cs, cl = 1.0, 0.0, 0.0
    for y in range(2021, 2028):
        s, l = (g[(g.fy == y) & (g.long == b)].gain.sum() for b in (False, True))
        s, l = s + cs, l + cl
        cs = cl = 0.0
        if s < 0:
            l, s = l + s, 0.0
            if l < 0:
                cs, l = l, 0.0
        elif l < 0:
            cl, l = l, 0.0
        tax = 0.208 * s + 0.13 * max(l - 125000 / k, 0) + 0.312 * div.get(y, 0)
        k *= 1 - tax / E[: f"{y}-03-31"].iloc[-1]
    return (E.iloc[-1] * k / C.CAPITAL) ** (365.25 / (end - pd.Timestamp("2020-12-31")).days) - 1


def main():
    global M, CR, I0, SPECIAL
    eq = C.load_eq()
    tot = eq[~eq.fund].groupby("date").value.sum()
    M = G.Market(eq)
    del eq
    CR = C.cash_returns(M.days).to_numpy()
    I0 = int(np.searchsorted(M.days, pd.Timestamp("2021-01-01")) - 1)
    ratio = tot / tot.rolling(20).median().shift(1)
    SPECIAL = set(np.flatnonzero((ratio.reindex(M.days) < 0.4).to_numpy() & (np.arange(len(M.days)) > I0)).tolist())
    print("special sessions:", [str(M.days[i].date()) for i in sorted(SPECIAL)])
    kinds = ["base", "V1", "V2", "rev:V1", "rev:V2"]
    show = ["M2", "M3", "M4", "M1skip"]
    js = [(k, 20, s, None) for k in kinds + show for s in (1.0, 2.0)] + [(k, r, 1.0, None) for k in kinds for r in range(1, 20)] + [("rand", 20, 1.0, s) for s in range(2 * RUNS)]
    with mp.get_context("fork").Pool(WORKERS, maxtasksperchild=100) as p:
        res = p.map(run, js, chunksize=5)
    T = pd.DataFrame([r[0] for r in res])
    T.to_csv(C.OUT / "quality_runs.csv", index=False)
    keep = {r[0]["kind"]: r[1] for r in res if r[1] is not None}
    # engine check: the base decision equals the frozen rule's own code when no trade day is moved
    main1 = T[(T.read == 20) & (T.slip == 1.0) & (T.kind != "rand")].set_index("kind")
    dbl, med = T[(T.read == 20) & (T.slip == 2.0)].set_index("kind"), T[(T.slip == 1.0) & (T.kind != "rand")].groupby("kind").sharpe.median()
    R = T[T.kind == "rand"]
    base = dict(keep["base"][2])
    main1["after_tax"] = [after_tax(*keep[k][:2]) for k in main1.index]
    main1["shared_names"] = [np.mean([len(v & base[i]) for i, v in keep[k][2]]) for k in main1.index]
    main1["sharpe_2x_slip"], main1["sharpe_median_day"] = dbl.sharpe, med
    for k, rs in (("V1", R[R.seed < RUNS]), ("V2", R[R.seed >= RUNS])):
        for c in ("sharpe", "martin", "cagr"):
            main1.loc[k, f"pct_{c}"] = 100 * (rs[c] < main1.at[k, c]).mean()
    b, rows = main1.loc["base"], []
    for k in ("V1", "V2"):
        x, r = main1.loc[k], main1.loc[f"rev:{k}"]
        t = {"a": x.sharpe > b.sharpe, "b": x.worst_fall >= b.worst_fall, "c": x.pct_sharpe >= 97.5, "d": x.h1 > r.h1 and x.h2 > r.h2, "e": x.sharpe_2x_slip > b.sharpe_2x_slip, "f": x.sharpe_median_day > b.sharpe_median_day}
        rows.append({"version": k, **t, "PASS": all(t.values())})
    P = pd.DataFrame(rows)
    P.to_csv(C.OUT / "quality_pass.csv", index=False)
    main1.drop(columns=["read", "slip", "seed"]).to_csv(C.OUT / "quality_results.csv")
    pd.set_option("display.width", 250)
    print(main1.drop(columns=["read", "slip", "seed"]).astype(float).round(3).to_string())
    print("random picks, median and 95% range:", R[["cagr", "sharpe", "worst_fall", "martin"]].quantile([.025, .5, .975]).round(3).to_string())
    print(P.to_string())
    y = pd.DataFrame({k: (1 + keep[k][0].ret).groupby(keep[k][0].index.year).prod() - 1 for k in kinds})
    print((100 * y).round(1).to_string())
    # trades: win rate, collapses
    for k in kinds:
        d, tr, _ = keep[k]
        z = []
        for (n), g in tr.groupby("id"):
            pos = bought = sold = 0.0
            for t in g.itertuples():
                u = t.qty * t.adj
                if t.side in ("buy", "convert_in"):
                    pos, bought = pos + u, bought + t.value
                else:
                    pos, sold = pos - u, sold + t.value
                    if pos < 1e-6 * u:
                        z.append((g.symbol.iloc[-1], t.date.date(), sold / bought - 1))
                        pos = bought = sold = 0.0
        z = pd.DataFrame(z, columns=["symbol", "exit", "gain"])
        print(k, "round trips", len(z), "win", round((z.gain > 0).mean(), 3), "avg win", round(z.gain[z.gain > 0].mean(), 3), "avg loss", round(z.gain[z.gain <= 0].mean(), 3), "losses over 30%:", int((z.gain < -0.3).sum()),
              "over 50%:", int((z.gain < -0.5).sum()), z.nsmallest(3, "gain").round(2).values.tolist())
    pd.to_pickle({k: (v[0], [(str(M.days[i].date()), [M.sym[j] for j in sorted(s)]) for i, s in v[2]][-1]) for k, v in keep.items()}, "/tmp/claude-1003/s/528999478032/scratchpad/quality.pkl")


if __name__ == "__main__":
    main()
