"""Loss analysis of the finalists (read-only on the final run). Tables go to out/loss_*.csv; findings are in LEARNINGS.md.

    ONE_CRORE_FINAL=1 python losses.py            # everything (LOSS_CACHE=<folder> keeps the market matrices between runs)
Nothing here feeds back into the strategies: the untouched data is spent, so every idea that comes out of this is a hypothesis.
Method: rebuild daily holdings from the fills, give each name its daily contribution (rupee profit / last night's equity) and
check that contributions + cash interest add up to the saved daily return. Everything else is a sum over that table.
"""
import os
import pathlib
import pickle

os.environ["ONE_CRORE_FINAL"] = "1"
import numpy as np
import pandas as pd

import common as C
import engine as G
import run_equity as R

NAV = C.OUT / "nav_final"
CACHE = pathlib.Path(os.environ.get("LOSS_CACHE", "/tmp")) / "loss_market.pkl"
IND = pd.read_csv(C.OUT / "industry_map_2026-12.csv").set_index("Symbol").Industry


def market():
    """The stock market matrices of the final run, cached outside the repo."""
    if CACHE.exists():
        return pickle.load(open(CACHE, "rb"))
    m = G.Market(C.load_eq())
    m.cost = None
    pickle.dump(m, open(CACHE, "wb"), protocol=5)
    return m


def nav(t, mode="base"):
    return pd.read_parquet(NAV / f"{t}__{mode}.parquet")


def attribution(m, t):
    """-> contrib (T x N, share of last night's equity, costs included), weight (T x N at the close), qty, residual against the saved return."""
    tr = pd.read_parquet(C.OUT / f"trades_final_{t}.parquet")
    d = nav(t)
    T, N = len(m.days), len(m.ids)
    E = pd.Series(C.CAPITAL * (1 + d.ret).cumprod(), d.index).reindex(m.days)
    E = E.where(E.index >= d.index[0]).fillna(C.CAPITAL).to_numpy()
    col = {x: j for j, x in enumerate(m.ids)}
    tr["i"], tr["j"] = m.days.get_indexer(tr.date), tr.id.map(col).astype(int)
    by = {i: g for i, g in tr.groupby("i")}
    q, con, wt, cost = np.zeros(N), np.zeros((T, N)), np.zeros((T, N), np.float32), np.zeros(T)
    for i in range(1, T):
        prev = q * np.nan_to_num(m.c[i - 1])
        q = q / m.f[i]
        g = by.get(i)
        flow = np.zeros(N)
        base = q * m.div[i]
        if g is not None:
            inn = {a: v for a, v in zip(g.index - 1, g.value) if g.side[a + 1] == "convert_in"}      # a merger's value step belongs to the old name
            for a, j, sd, qq, p, co in zip(g.index, g.j, g.side, g.qty, g.price, g.cost):
                p = inn[a] / qq + m.merge[j][2] if sd == "convert_out" else p
                s = 1 if sd in ("buy", "convert_in") else -1
                q[j] += s * qq
                flow[j] -= s * qq * p + co
                cost[i] += co / E[i - 1]
            q[np.abs(q * np.nan_to_num(m.c[i])) < 1.5] = 0
        now = q * np.nan_to_num(m.c[i])
        con[i] = (now - prev + base + flow) / E[i - 1]
        wt[i] = now / E[i]
    k = m.days.get_indexer(d.index)
    cash = np.r_[np.nan, 1 - wt.sum(1)[:-1]] * C.cash_returns(m.days).to_numpy()
    res = pd.Series(con.sum(1)[k] + cash[k] - d.ret.to_numpy(), d.index)
    return dict(con=con, wt=wt, tr=tr, E=E, cost=cost, res=res, nav=d)


# ---------------------------------------------------------------- round trips
def month_index():
    """NIFTY, mid-cap 100, small-cap 100 (longest price histories), sector and style indices, gold and VIX on one calendar."""
    g = lambda *n: C.index_close(list(n)).close
    x = {"nifty": C.nifty().px, "mid": g("CNX MIDCAP", "NIFTY FREE FLOAT MIDCAP 100", "NIFTY MIDCAP 100"),
         "small": g("CNX SMALLCAP", "NIFTY FREE FLOAT SMALLCAP 100", "NIFTY SMALLCAP 100"), "bank": g("CNX BANK", "NIFTY BANK"), "it": g("CNX IT", "NIFTY IT"),
         "pse": g("CNX PSE", "NIFTY PSE"), "mom30": g("NIFTY200 MOMENTUM 30"), "mid150": g("NIFTY MIDCAP 150"), "sc250": g("NIFTY SMALLCAP 250")}
    e = C.etf("GOLDBEES")
    x["gold"] = (1 + e.ret.fillna(0)).cumprod()
    x["vix"] = C.vix()
    return pd.DataFrame(x)


def total_return_index(m):
    """Cumulative total return of every name (T x N), flat after the last trade."""
    return np.cumprod(1 + np.nan_to_num(m.ret), axis=0)


def why(m, t, i, j, tf, extra=None):
    """Reason for a sale decided at the close of session i."""
    if tf and not m.tf[i]:
        return "filter off"
    if t == "S8":
        if not m.any[i, j]:
            return "lost eligibility"
        if m.rank[i, j] > 200:
            return "left top 200 by traded value"
        return "momentum rank below 50" if j in extra[i] else "no longer among 100 calmest"
    if not m.any[i, j]:
        return "lost eligibility"
    if m.rank[i, j] <= 100:
        return "grew out of size band"
    if m.rank[i, j] > 500:
        return "shrank out of size band"
    return "fell away from its high"


def add_benchmarks(m, idx):
    """Equal-weight returns of the two hunting grounds: top 200 and size ranks 101-500 (last night's ranks, no costs)."""
    ret = np.where(np.isfinite(m.ret), m.ret, 0.0)
    for nm, lo, hi in (("ew200", 1, 200), ("ew101_500", 101, 500)):
        k = m.elig & (m.rank >= lo) & (m.rank <= hi)
        r = np.r_[0.0, [(ret[i][k[i - 1]].mean() if k[i - 1].any() else 0.0) for i in range(1, len(m.days))]]
        idx = idx.join(pd.Series(np.cumprod(1 + r), m.days, name=nm), how="outer")
    return idx.reindex(m.days).ffill()


def drawdowns(ret, n=5):
    """The n deepest non-overlapping peak-to-trough falls: (peak, trough, recovery or NaT, depth)."""
    v = (1 + ret).cumprod()
    v = pd.concat([pd.Series([1.0], [ret.index[0] - pd.Timedelta(days=1)]), v])
    u = v / v.cummax() - 1
    out, spell = [], (u == 0).cumsum()
    for _, g in u.groupby(spell):
        if g.min() < 0:
            after = v.index[v.index.get_loc(g.index[-1]) + 1:]
            out.append((g.index[0], g.idxmin(), after[0] if len(after) else pd.NaT, g.min()))
    return sorted(out, key=lambda x: x[3])[:n]


def spells(m, ret_idx):
    """Month-end filter states -> list of (off decision day index, on decision day index or None)."""
    out, off = [], None
    for i in m.me:
        if m.days[i] < pd.Timestamp("2010-12-31"):
            continue
        if not m.tf[i] and off is None:
            off = i
        elif m.tf[i] and off is not None:
            out.append((off, i))
            off = None
    return out + ([(off, None)] if off is not None else [])


def drawdown_table(m, t, a, idx):
    rows, d = [], a["nav"]
    for pk, tr, rec, dep in drawdowns(d.ret):
        i0, i1 = m.days.searchsorted(pk, side="right"), m.days.get_loc(tr)
        w = slice(i0, i1 + 1)
        x = pd.Series(a["con"][w].sum(0), m.sym)
        by = x.groupby(pd.Series(m.sym).map(IND).fillna("not in map").to_numpy()).sum().sort_values()
        ch = lambda c: idx[c].iloc[i1] / idx[c].iloc[i0 - 1] - 1
        held = (a["wt"][w] > 0).any(0)
        rows.append(dict(trial=t, peak=pk.date(), trough=tr.date(), recovered=rec.date() if pd.notna(rec) else "not yet", depth=dep, sessions_down=i1 - i0 + 1,
                         sessions_to_recover=(m.days.get_loc(rec) - i1) if pd.notna(rec) else np.nan, **{c: ch(c) for c in ("nifty", "mid", "small", "ew200", "ew101_500", "gold")},
                         vix_from=idx.vix.iloc[i0 - 1], vix_to=idx.vix.iloc[i1], vix_max=idx.vix.iloc[w].max(), avg_invested=d.exposure.iloc[d.index.get_indexer([m.days[i0]])[0]:d.index.get_indexer([tr])[0] + 1].mean(),
                         names_held=int(held.sum()), share_losing=float((x.to_numpy()[held] < 0).mean()), costs=-a["cost"][w].sum(), top5_loss=x.nsmallest(5).sum(), total_contrib=x.sum(),
                         worst_day=d.ret.loc[m.days[i0]:tr].min(), worst_date=d.ret.loc[m.days[i0]:tr].idxmin().date(),
                         stocks="; ".join(f"{k} {v * 100:.1f}" for k, v in x.nsmallest(7).items()), industries="; ".join(f"{k} {v * 100:.1f}" for k, v in by.head(5).items())))
    return pd.DataFrame(rows)


def filter_table(m, idx):
    """Each spell out of the market, from the first session after the switch-off signal to the session of the next entry (both sides trade one day after the signal)."""
    pairs = {"S8": "S8u", "B_EW200TF": "B_EW200", "S9": "S9u", "S11": "S11u", "B_S6TF": "S6"}
    R_ = {k: nav(k).ret.reindex(m.days).fillna(0) for p in pairs.items() for k in p}
    rows = []
    for off, on in spells(m, None):
        e = on + 1 if on is not None else len(m.days) - 1
        w = slice(off + 1, e + 1)
        g = lambda k: (1 + R_[k].iloc[w]).prod() - 1
        n = idx.nifty
        rows.append(dict(off_signal=m.days[off].date(), on_signal=m.days[on].date() if on else "still off", sessions=e - off, nifty_off=n.iloc[off], nifty_on=n.iloc[e], nifty=n.iloc[e] / n.iloc[off] - 1,
                         mid=idx.mid.iloc[e] / idx.mid.iloc[off] - 1, nifty_low=n.iloc[w].min() / n.iloc[off] - 1, off_from_high=n.iloc[off] / n.iloc[max(0, off - 251):off + 1].max() - 1,
                         **{f"{k}_saved": (1 + g(k)) / (1 + g(u)) - 1 for k, u in pairs.items()}, S8=g("S8"), S8u=g("S8u")))
    return pd.DataFrame(rows), R_


def decisions(m, t):
    """Replay the frozen rule in memory (nothing saved) to learn what was ordered and when. -> {month-end index: set of target columns}. Checked against the saved returns."""
    m.cost = lambda v, buy, rk, slip, stt: C.stock_cost(v, buy, rk, slip, 1, stt)
    kw = R.specs()[t][1]
    dec, K = R.ranked(m, **kw)
    got, col = {}, {x: j for j, x in enumerate(m.ids)}

    def spy(i, s):
        n = len(s.mem.get("picks", []))
        was = s.mem.get("on", [False])[0]
        dec(i, s)
        p = s.mem.get("picks", [])
        if len(p) > n:
            got[i] = {col[x] for x in p[-1][2]}
        elif was and not s.mem["on"][0]:
            got[i] = set()
    d, _ = G.simulate(m, spy, C.cash_returns(m.days).to_numpy(), R.start(m), K, cap=0.01)
    gap = (d.ret - nav(t).ret).abs().max()
    m.cost = None
    assert gap < 1e-9, gap
    return got


def episodes(m, t, a, idx):
    """One row per name and holding spell (first buy to last sale). pnl = share-of-equity contribution, ret = money profit / money bought."""
    tr, con, wt, days = a["tr"], a["con"], a["wt"], m.days
    tri = total_return_index(m)
    bench = idx["ew101_500" if t == "S11u" else "ew200"].reindex(days).ffill().to_numpy()
    mid = idx.mid.reindex(days).ffill().to_numpy()
    nif = idx.nifty.reindex(days).ffill().to_numpy()
    calm, rows, T = {}, [], len(days)
    if t == "S8":
        for i in m.me:
            calm[i] = set(R.low_vol(m, i, np.ones(len(m.ids), bool))[:100].tolist())
    book = np.cumprod(1 + a["nav"].ret.reindex(days).fillna(0).to_numpy())
    cash = np.cumprod(1 + C.cash_returns(days).to_numpy())
    me, plan = np.asarray(m.me), decisions(m, t)
    for j, g in tr.groupby("j"):
        w = wt[:, j] > 0
        on = np.flatnonzero(w & ~np.r_[False, w[:-1]])
        for s in on:
            off = np.flatnonzero(~w[s:])
            e = s + off[0] if len(off) else T - 1
            live = not len(off)
            x = g[(g.i >= s) & (g.i <= e)]
            buys, sells = x[x.side.isin(["buy", "convert_in"])], x[~x.side.isin(["buy", "convert_in"])]
            last = sells.side.iloc[-1] if len(sells) and not live else "open"
            fin = sells[sells.i > sells.i.max() - 15] if len(sells) else sells
            left = [i for i in plan if s <= i < e and j not in plan[i]]
            dec = (min(left) if left and left[0] >= s else me[me < e].max()) if not live else -1
            how = {"open": "still held", "convert_out": "merger", "vanished": "delisted for cash"}.get(last) or why(m, t, dec, j, t == "S8", calm)
            pnl = con[s:e + 1, j].sum()
            rupees = (con[s:e + 1, j] * a["E"][s - 1:e]).sum()
            z = min(e + 60, T - 1)
            after = tri[z, j] / tri[e, j] - 1 if e + 60 < T and not live and last == "sell" else np.nan
            pk = bench[max(0, s - 251):s + 1].max()
            hold = tri[e, j] / tri[s, j] - 1
            path = tri[s:e + 1, j]
            worst_day = np.nanmin(np.r_[0, np.nan_to_num(m.ret[s + 1:e + 1, j])])
            rows.append(dict(symbol=m.sym[j], id=m.ids[j], buy=days[s], sell=days[e], decided=days[dec] if dec >= 0 else pd.NaT, sessions=e - s, reason=how, pnl_pts=pnl * 100,
                             rupees=rupees, ret=rupees / buys.value.sum(), stock_ret=hold, nifty_ret=nif[e] / nif[s] - 1,
                             bench_ret=bench[e] / bench[s] - 1, mid_ret=mid[e] / mid[s] - 1, entry_vs_bench_high=bench[s] / pk - 1,
                             bench_low_in_hold=bench[s:e + 1].min() / bench[s] - 1, worst_day=worst_day, sell_delay=e - dec if dec >= 0 else np.nan, locked_days=int((m.lock[s:e + 1, j] & m.traded[s:e + 1, j]).sum()), giveback=path[-1] / path.max() - 1,
                             after60=after, after60_cash=cash[z] / cash[e] - 1 if np.isfinite(after) else np.nan, after60_book=book[z] / book[e] - 1 if np.isfinite(after) else np.nan,
                             after60_bench=bench[z] / bench[e] - 1 if np.isfinite(after) else np.nan))
    r = pd.DataFrame(rows).sort_values(["buy", "symbol"]).reset_index(drop=True)
    r["industry"] = r.symbol.map(IND).fillna("not in today's map")
    r["ex_market"] = r.stock_ret - r.bench_ret
    return r


def summary(r):
    d = r[r.reason != "still held"]
    w, l = d[d.pnl_pts > 0], d[d.pnl_pts <= 0]
    n5 = max(1, round(0.05 * len(d)))
    return dict(trades=len(d), open=len(r) - len(d), win_rate=len(w) / len(d), avg_win=w.ret.mean(), avg_loss=l.ret.mean(), med_ret=d.ret.median(), hold_win=w.sessions.median(),
                hold_loss=l.sessions.median(), gross_win=w.pnl_pts.sum(), gross_loss=l.pnl_pts.sum(), worst5pct_share_of_loss=d.pnl_pts.nsmallest(n5).sum() / l.pnl_pts.sum(),
                best5pct_share_of_profit=d.pnl_pts.nlargest(n5).sum() / w.pnl_pts.sum(), best5pct_over_net=d.pnl_pts.nlargest(n5).sum() / d.pnl_pts.sum(), worst_ret=d.ret.min(), best_ret=d.ret.max(),
                loss_share_explained_by_hunting_ground=(l.pnl_pts * (l.bench_ret / l.stock_ret).clip(0, 1)).sum() / l.pnl_pts.sum())


SPAN = {"2011-18": ("2011-01-01", "2018-12-31"), "2019-22": ("2019-01-01", "2022-12-31"), "2023-Sep24": ("2023-01-01", "2024-09-26"), "Sep24-Dec26": ("2024-09-27", "2026-12-24"),
        "2023-26": ("2023-01-01", "2026-12-24"), "all": ("2011-01-01", "2026-12-24")}
PSU = set("BEL HAL RECLTD PFC NTPC POWERGRID ONGC OIL GAIL IOC BPCL HINDPETRO COALINDIA NMDC SAIL NATIONALUM HINDCOPPER BHEL CONCOR IRCTC IRFC RVNL IRCON NHPC SJVN SBIN BANKBARODA PNB CANBK UNIONBANK INDIANB "
          "BANKINDIA IOB CENTRALBK UCOBANK MAHABANK LICI GICRE NIACL HUDCO BDL MAZDOCK COCHINSHIP GRSE NBCC ENGINERSIN MRPL CHENNPETRO IREDA NLCINDIA RITES BEML MIDHANI FACT RCF NFL MOIL SCI ITDC".split())


def causes(r, t):
    """Losing trades, one cause each (in this order): stock collapse (20 points or more behind its hunting ground), bought near a market top (hunting ground within 3% of
    its one-year high at entry, then down 10% or more), other filter exits, other rank exits. Then what the stock did in the 60 sessions after the sale."""
    d = r[~r.reason.isin(["still held", "merger", "delisted for cash"])]
    l = d[d.pnl_pts <= 0].copy()
    l["cause"] = np.select([l.stock_ret - l.bench_ret <= -0.20, (l.entry_vs_bench_high > -0.03) & (l.bench_low_in_hold <= -0.10), l.reason == "filter off"],
                           ["stock-specific collapse", "bought near a market top", "filter switched off (other)"], "rank slipped (other)")
    g = l.groupby("cause").agg(trades=("ret", "size"), loss_pts=("pnl_pts", "sum"), avg_ret=("ret", "mean"), after60=("after60", "mean"), after60_median=("after60", "median"), cash60=("after60_cash", "mean"), book60=("after60_book", "mean"))
    g["share_of_loss"] = g.loss_pts / l.pnl_pts.sum()
    g.insert(0, "trial", t)
    rows = []
    for nm, x, alt in (("all filter exits against cash", d[d.reason == "filter off"], "after60_cash"), ("all other exits against the book", d[d.reason != "filter off"], "after60_book"),
                       ("losing filter exits against cash", l[l.reason == "filter off"], "after60_cash"), ("losing other exits against the book", l[l.reason != "filter off"], "after60_book")):
        x = x.dropna(subset=["after60"])
        if len(x):
            k = (x.after60 - x[alt]).groupby(pd.to_datetime(x.sell).dt.to_period("M")).mean()
            rows.append(dict(trial=t, group=nm, trades=len(x), sale_months=len(k), stock_after60=x.after60.mean(), alternative60=x[alt].mean(), mean_gap_by_month=k.mean(), t_by_month=k.mean() / k.std() * len(k) ** .5, share_exits_that_saved=(x.after60 < x[alt]).mean()))
    return g.reset_index(), pd.DataFrame(rows)


def attribution_table(m, t, a):
    rows, day = [], m.days
    ind, psu = pd.Series(m.sym).map(IND).fillna("not in map").to_numpy(), np.array([s in PSU for s in m.sym])
    wp, rk = np.vstack([np.zeros(len(m.ids)), a["wt"][:-1]]), np.vstack([m.rank[:1], m.rank[:-1]])
    for p, (x, y) in SPAN.items():
        k = (day >= x) & (day <= y)
        c, w, r = a["con"][k] * 100, wp[k], rk[k]
        add = lambda kind, key, mask: rows.append(dict(trial=t, span=p, kind=kind, key=key, points=c[mask].sum() if mask.ndim == 2 else c[:, mask].sum(), share_of_invested=(w[mask].sum() if mask.ndim == 2 else w[:, mask].sum()) / w.sum()))
        for i in np.unique(ind):
            add("industry", i, ind == i)
        add("owner", "state-owned", psu)
        for lo, hi, nm in ((0, 50, "traded rank 1-50"), (50, 100, "traded rank 51-100"), (100, 200, "traded rank 101-200"), (200, 1e5, "traded rank above 200")):
            add("size", nm, (r > lo) & (r <= hi))
        n = pd.Series(c.sum(0), m.sym).groupby(level=0).sum()
        for q, v in n[n != 0].items():
            rows.append(dict(trial=t, span=p, kind="name", key=q, points=v))
    return pd.DataFrame(rows)


def decomposition(idx):
    """Annual log-return steps from NIFTY to S8: breadth (equal-weight top 200 against NIFTY), filter, selection."""
    N = {k: np.log1p(nav(k).ret) for k in ("S8", "S8u", "B_EW200", "B_EW200TF", "S11u")}
    N["nifty"] = np.log1p(idx.nifty.pct_change().reindex(N["S8"].index).fillna(0))
    N["mid"] = np.log1p(idx.mid.pct_change().reindex(N["S8"].index).fillna(0))
    rows = []
    for p, (x, y) in SPAN.items():
        q = {k: v[x:y] for k, v in N.items()}
        yr = (q["S8"].index[-1] - q["S8"].index[0]).days / 365.25
        z = {k: v.sum() / yr * 100 for k, v in q.items()}
        rows.append(dict(span=p, nifty_price=z["nifty"], breadth=z["B_EW200"] - z["nifty"], filter_on_ew200=z["B_EW200TF"] - z["B_EW200"], selection=z["S8"] - z["B_EW200TF"], S8=z["S8"], S8_unfiltered=z["S8u"], filter_on_S8=z["S8"] - z["S8u"], midcap_index=z["mid"]))
    return pd.DataFrame(rows)


def years(idx):
    x = pd.DataFrame({k: nav(k).ret for k in ("S8", "S8u", "S11u", "S11", "S2b", "S1", "S7", "B_EW200TF", "B_EW200")})
    x = x.join(idx[["nifty", "mid", "small", "gold"]].pct_change()).join(nav("S8").cash).fillna(0)
    return (1 + x).groupby(x.index.year).prod() - 1


def split_by_filter(m, ret):
    """Return of each of the worst five falls while invested before the switch-off, while out, and after re-entry."""
    out = pd.Series(False, m.days)
    for off, on in spells(m, None):
        out.iloc[off + 2:(on + 1 if on is not None else len(m.days))] = True          # the sale day itself still carries the stocks
    rows = []
    for pk, tr, _, dep in drawdowns(ret):
        w = ret[pk + pd.Timedelta(days=1):tr]
        o = out.reindex(w.index).to_numpy()
        first = np.argmax(o) if o.any() else len(w)
        g = lambda k: (1 + w[k]).prod() - 1
        pos = np.arange(len(w))
        rows.append(dict(peak=pk.date(), trough=tr.date(), depth=dep, before_first_switch_off=g(pos < first), in_cash=g(o), after_re_entry=g((pos > first) & ~o)))
    return pd.DataFrame(rows)


def fills(m, t, a, eq):
    """Fills that a real order might not have got: thin special sessions, a large part of the day's volume, near-locked days, and held names with one-day moves beyond 25%."""
    tr = a["tr"][a["tr"].side.isin(["buy", "sell"])]
    x = tr.merge(eq[["date", "id", "series", "h", "l", "c", "value"]].rename(columns={"value": "day_value"}), on=["date", "id"], how="left")
    tot = eq.groupby("date").value.sum()
    thin = (tot / tot.rolling(20).median().shift(1)).rename("session_vs_normal")
    x = x.merge(thin, left_on="date", right_index=True)
    x["share_of_day"] = x.value / x.day_value
    x["flag"] = np.select([(x.price > x.h * 1.0005) | (x.price < x.l * 0.9995), x.session_vs_normal < 0.35, x.share_of_day > 0.10, x.h / x.l < 1.005], ["price outside the day range", "special short session", "over 10% of the day's value", "nearly locked"], "")
    f = x[x.flag != ""][["date", "symbol", "side", "value", "price", "series", "session_vs_normal", "share_of_day", "flag"]]
    i, j = np.where((a["wt"][:-1] > 0) & (np.abs(np.nan_to_num(m.ret[1:])) > 0.25))
    g = pd.DataFrame({"date": m.days[i + 1], "symbol": m.sym[j], "one_day_move": m.ret[i + 1, j], "flag": "one-day move beyond 25% while held"})
    f = pd.concat([f, g])
    f.insert(0, "trial", t)
    return f


def etf_books(idx):
    """S2b and S1: contribution of each ETF, worst falls, and S2b's round trips. S7: worst falls only."""
    E_, dd, con_all, ep = G.ETFS, [], [], []
    px = {s: C.etf(s) for s in E_}
    for t in ("S2b", "S1", "S7"):
        d = nav(t)
        con = pd.DataFrame(0.0, d.index, E_)
        if t != "S7":
            tr = pd.read_parquet(C.OUT / f"trades_final_{t}.parquet")
            e0 = np.r_[C.CAPITAL, (C.CAPITAL * (1 + d.ret).cumprod()).to_numpy()[:-1]]
            for s in E_:
                x = px[s].reindex(d.index)
                c, f, by, q, prev = x.c.ffill().to_numpy(), x.f.fillna(1).to_numpy(), dict(list(tr[tr.symbol == s].groupby("date"))), 0.0, 0.0
                held = np.zeros(len(d), bool)
                for i, day in enumerate(d.index):
                    q, fl = q / f[i], 0.0
                    if day in by:
                        for sd, qq, p, co in by[day][["side", "qty", "price", "cost"]].itertuples(index=False):
                            z = 1 if sd == "buy" else -1
                            q += z * qq
                            fl -= z * qq * p + co
                    now = q * np.nan_to_num(c[i])
                    con.loc[day, s] = (now - prev + fl) / e0[i]
                    prev, held[i] = now, now > 100
                if t == "S2b":
                    r = x.ret.fillna(0)
                    for b in np.flatnonzero(held & ~np.r_[False, held[:-1]]):
                        e = np.flatnonzero(~held[b:])
                        z = b + e[0] if len(e) else len(d) - 1
                        ep.append(dict(etf=s, buy=d.index[b].date(), sell=d.index[z].date() if len(e) else "open", sessions=z - b, points=con[s].iloc[b:z + 1].sum() * 100, after60=(1 + r.iloc[z + 1:z + 61]).prod() - 1 if len(e) and z + 61 < len(d) else np.nan))
            con_all += [dict(trial=t, span=p, **(con[x:y].sum() * 100).round(2).to_dict()) for p, (x, y) in SPAN.items()]
        for pk, tr_, rec, dep in drawdowns(d.ret):
            ch = {c: idx[c][:tr_].iloc[-1] / idx[c][:pk].iloc[-1] - 1 for c in ("nifty", "mid", "gold")}
            w = (con[pk + pd.Timedelta(days=1):tr_].sum() * 100).round(2).to_dict() if t != "S7" else {"avg_net_exposure": d.net_exp[pk:tr_].mean()}
            dd.append(dict(trial=t, peak=pk.date(), trough=tr_.date(), recovered=rec.date() if pd.notna(rec) else "not yet", depth=dep, **ch, **w))
    return pd.DataFrame(dd), pd.DataFrame(con_all), pd.DataFrame(ep)


def save(x, name, index=False):
    x.round(5).to_csv(C.OUT / f"loss_{name}.csv", index=index)


if __name__ == "__main__":
    m = market()
    idx = add_benchmarks(m, month_index())
    out, dd, cs, ex, at, fl = {}, [], [], [], [], []
    eq = C.load_eq(["symbol", "series", "h", "l", "c", "value"])
    for t in ("S8", "S11u"):
        a = attribution(m, t)
        assert a["res"].abs().max() < 1e-8, "contributions do not add up to the saved return"
        r = episodes(m, t, a, idx)
        save(r, f"trades_{t}")
        out[t] = summary(r)
        dd.append(drawdown_table(m, t, a, idx))
        c, e = causes(r, t)
        cs.append(c), ex.append(e), at.append(attribution_table(m, t, a)), fl.append(fills(m, t, a, eq))
    at.append(attribution_table(m, "B_EW200TF", attribution(m, "B_EW200TF")))
    save(pd.DataFrame(out), "trade_summary", True)
    save(pd.concat(dd), "drawdowns"), save(pd.concat(cs), "causes"), save(pd.concat(ex), "exits"), save(pd.concat(at), "attribution"), save(pd.concat(fl), "fill_checks")
    save(split_by_filter(m, nav("S8").ret), "S8_falls_by_filter_state")
    save(filter_table(m, idx)[0], "filter_spells"), save(decomposition(idx), "decomposition"), save(years(idx), "years", True)
    o, c, ep = etf_books(idx)
    save(o, "drawdowns_other"), save(c, "etf_contributions"), save(ep, "trades_S2b")
    print("written:", ", ".join(sorted(p.name for p in C.OUT.glob("loss_*.csv"))))
