"""NIFTY weekly iron condor backtest on ranjab's option data (rules + Fable review in LEARNINGS.md).

Primary (owner's rules): open the first full regular session after each weekly expiry at the 09:20
bar (bars labelled by start minute; spot and options alike): sell ATM +/- 300, buy ATM +/- 700.
Stop the whole condor at the first minute close where cost to close (incl. exit slippage) >= 2 x
net credit, exit at that minute's closes; else settle at intrinsic on NSE's official close.

Sensitivities (not primary): 2-minute confirmation, fresh-prints-only trigger, next-minute fill,
stop-exit slippage 1/2/3 pts per leg, no stop (hold to expiry).

  python ic_backtest.py            -> out/trades.csv, out/overlap.csv
"""

from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path("/home/ranjab/niftyoption/data")
OUT = Path(__file__).parent / "out"
NEAR, FAR, STEP = 300, 700, 50
ENTRY_T = pd.Timedelta(hours=9, minutes=20)
SLIP = 0.5            # points per leg per transaction (primary)
LOT = 75              # fixed lot for converting Rs costs to points
KAGGLE_END = pd.Timestamp("2024-10-31")
FRESH_MIN = 5         # a leg whose last traded print is older than this is 'stale'
LEGS = ("sc", "lc", "sp", "lp")


# ----------------------------------------------------------------------------- data
def official_close():
    d = pd.read_csv(ROOT / "kite/nifty_1d.csv", parse_dates=["timestamp"])
    return d.set_index("timestamp").close


def kite_spot_2020_2024():
    k = pd.read_csv(ROOT / "kite/nifty_1m_2020_2024.csv", parse_dates=["timestamp"])
    return k.drop_duplicates("timestamp", keep="last").set_index("timestamp").close.sort_index()


def kaggle_chain(spot):
    parts = []
    for y in range(2020, 2025):
        t = pq.read_table(ROOT / f"kaggle_2020_2024/nifty_options/year={y}/data_0.parquet",
                          columns=["ts", "expiry", "strike", "option_type", "close", "volume"]).to_pandas()
        t["expiry"] = pd.to_datetime(t.expiry)
        # NSE moved the 2023-06-29 (Bakri Id) expiry to 06-28; the source labels that week's rows 06-29
        t.loc[t.expiry == pd.Timestamp("2023-06-29"), "expiry"] = pd.Timestamp("2023-06-28")
        day = t.ts.dt.normalize()
        front = t[t.expiry >= day].groupby(day[t.expiry >= day]).expiry.min()
        t = t[t.expiry == day.map(front)]
        t = t[(t.strike - t.ts.map(spot)).abs() <= 1500]
        parts.append(t)
    return pd.concat(parts, ignore_index=True)


def corrected_chain(after=KAGGLE_END, upto=None):
    parts, spots = [], []
    for f in sorted((ROOT / "corrected").glob("expiry_date=*")):
        e = pd.Timestamp(f.name.split("=")[1])
        if e <= after or (upto is not None and e > upto):
            continue
        t = pd.read_parquet(f / "data_0.parquet", columns=["timestamp", "strike_price", "option_type", "ltp",
                                                           "volume", "underlying_spot_price"])
        t = t.rename(columns={"timestamp": "ts", "strike_price": "strike", "ltp": "close"})
        t["expiry"] = e
        spots.append(t.groupby("ts").underlying_spot_price.median())
        parts.append(t.drop(columns="underlying_spot_price"))
    ch = pd.concat(parts, ignore_index=True)
    day = ch.ts.dt.normalize()
    front = ch[ch.expiry >= day].groupby(day[ch.expiry >= day]).expiry.min()
    ch = ch[ch.expiry == day.map(front)]
    spot = pd.concat(spots)
    return ch, spot[~spot.index.duplicated(keep="last")].sort_index()


# ----------------------------------------------------------------------------- costs
def cost_pts(day, sold, bought, n_orders, long_itm_exercised):
    late = day >= pd.Timestamp("2024-10-01")
    stt = 0.001 if late else 0.000625
    exch = 0.00035 if late else 0.0005
    brk = 20 * n_orders / LOT
    return ((brk + exch * (sold + bought)) * 1.18 + stt * sold + 0.00003 * bought
            + 0.00125 * long_itm_exercised + 0.000001 * (sold + bought))


# ----------------------------------------------------------------------------- calendar
def cycles(ch, spot, first_prev=None):
    """(expiry, entry_day): entry = first full regular session (has a 09:20 bar and >= 300 bars) after
    the previous front expiry. Expiries come from the listed contracts."""
    bars = spot.groupby(spot.index.normalize()).size()
    has920 = pd.Series(spot.index.normalize(), index=spot.index)[spot.index.time == time(9, 20)].unique()
    full = sorted(set(bars[bars >= 300].index) & set(has920))
    exps = sorted(ch.expiry.unique())
    if first_prev is not None:
        exps = [first_prev] + exps
    out = []
    for prev, e in zip(exps[:-1], exps[1:]):
        nxt = [d for d in full if prev < d <= e]
        out.append((pd.Timestamp(e), pd.Timestamp(nxt[0]) if nxt else None, pd.Timestamp(prev)))
    return out


# ----------------------------------------------------------------------------- one cycle
def leg_series(z, K, ot):
    s = z[(z.strike == K) & (z.option_type == ot)].sort_values("ts").drop_duplicates("ts", keep="last")
    return s.set_index("ts")


def run_cycle(ch, spot, settle, expiry, entry_day, prev, source, t_override=None):
    rec = {"entry_day": entry_day.date() if entry_day is not None else None, "expiry": expiry.date(),
           "source": source, "gap_days": (expiry - prev).days}
    if entry_day is None:
        return {**rec, "status": "no full session before expiry"}
    t_entry = entry_day + ENTRY_T if t_override is None else t_override
    s0 = spot.get(t_entry, np.nan)
    if np.isnan(s0):
        return {**rec, "status": "no spot at 09:20"}
    atm = STEP * round(s0 / STEP)
    strikes = {"sc": (atm + NEAR, "CE"), "lc": (atm + FAR, "CE"), "sp": (atm - NEAR, "PE"), "lp": (atm - FAR, "PE"),
               "ac": (atm, "CE"), "ap": (atm, "PE")}
    z = ch[(ch.expiry == expiry) & (ch.ts >= entry_day)]
    S = {k: leg_series(z, K, ot) for k, (K, ot) in strikes.items()}
    rec.update(spot=s0, atm=atm, dist_pct=100 * NEAR / s0)
    t915 = entry_day + pd.Timedelta(hours=9, minutes=15)
    if t_override is not None:
        t915 = max(t915, t_entry - pd.Timedelta(minutes=FRESH_MIN))
        rec["entry_ts"] = t_entry
    for k, s in S.items():
        win = s[(s.index >= t915) & (s.index <= t_entry)]
        traded = win[win.volume > 0]
        if not traded.empty:
            rec[f"{k}_in"], rec[f"{k}_age"] = traded.close.iloc[-1], (t_entry - traded.index[-1]).seconds / 60
        elif not win.empty:
            rec[f"{k}_in"], rec[f"{k}_age"] = win.close.iloc[-1], np.nan  # quoted row, no trade
        else:
            nxt = s[(s.index > t_entry) & (s.index <= t_entry + pd.Timedelta(minutes=FRESH_MIN if t_override is None else 0))]
            if nxt.empty:
                if k in LEGS:
                    return {**rec, "status": f"no price for {k} at entry"}
                rec[f"{k}_in"] = np.nan
                continue
            rec[f"{k}_in"], rec[f"{k}_age"] = nxt.close.iloc[0], -(nxt.index[0] - t_entry).seconds / 60
    rec["straddle"] = rec.get("ac_in", np.nan) + rec.get("ap_in", np.nan)
    rec["dist_straddles"] = NEAR / rec["straddle"] if rec["straddle"] > 0 else np.nan
    credit = rec["sc_in"] + rec["sp_in"] - rec["lc_in"] - rec["lp_in"] - 4 * SLIP
    rec.update(credit=credit, credit_pct_width=100 * credit / (FAR - NEAR), max_risk=(FAR - NEAR) - credit)
    if credit <= 0:
        return {**rec, "status": "non-positive credit"}
    rec["status"] = "ok"

    grid = spot[(spot.index > t_entry) & (spot.index <= expiry + pd.Timedelta(hours=23))].index
    P, AGE = {}, {}
    for k in LEGS:
        s = S[k]
        px = s.close.reindex(s.index.union(grid)).ffill().reindex(grid).fillna(rec[f"{k}_in"])
        tt = pd.Series(s.index[s.volume > 0], index=s.index[s.volume > 0])
        last = tt.reindex(tt.index.union(grid)).ffill().reindex(grid)
        P[k], AGE[k] = px, (grid.to_series() - last).dt.total_seconds() / 60
    P, AGE = pd.DataFrame(P), pd.DataFrame(AGE)
    ctc0 = P.sc + P.sp - P.lc - P.lp
    sp_grid = spot.reindex(grid)
    fresh = (AGE.max(axis=1) <= FRESH_MIN)
    hit = ctc0 >= 2 * (credit + 4 * SLIP)   # raw premiums: cost to close >= 2 x raw credit
    rec["mae_pts"] = float(credit - (ctc0 + 4 * SLIP).max())
    rec["max_up"], rec["max_dn"] = float(sp_grid.max() - s0), float(sp_grid.min() - s0)

    # expiry settlement (also the no-stop counterfactual)
    S_T = settle.get(expiry, np.nan)
    if np.isnan(S_T):
        lastday = sp_grid[sp_grid.index.normalize() == expiry]
        S_T = lastday.between_time("15:00", "15:29").mean() if not lastday.empty else np.nan
        rec["settle_src"] = "30-min mean"
    else:
        rec["settle_src"] = "official"
    if np.isnan(S_T):
        return {**rec, "status": "no settlement"}
    intr = {"sc": max(S_T - (atm + NEAR), 0), "lc": max(S_T - (atm + FAR), 0),
            "sp": max((atm - NEAR) - S_T, 0), "lp": max((atm - FAR) - S_T, 0)}
    exp_gross = credit - (intr["sc"] + intr["sp"] - intr["lc"] - intr["lp"])
    exp_cost = cost_pts(entry_day, rec["sc_in"] + rec["sp_in"], rec["lc_in"] + rec["lp_in"], 4, intr["lc"] + intr["lp"])
    rec["settle"] = S_T
    rec["nostop_net"] = exp_gross - exp_cost
    rec["settle_near_short"] = min(abs(S_T - (atm + NEAR)), abs(S_T - (atm - NEAR))) <= 50

    def stop_exit(mask, nextmin=False, slip=SLIP):
        if not mask.any():
            return None
        i = int(np.argmax(mask.to_numpy()))
        j = min(i + 1, len(grid) - 1) if nextmin else i
        row = P.iloc[j]
        gross = credit - (ctc0.iloc[j] + 4 * slip)
        sold = rec["sc_in"] + rec["sp_in"] + row.lc + row.lp
        bought = rec["lc_in"] + rec["lp_in"] + row.sc + row.sp
        return grid[i], grid[j], gross - cost_pts(entry_day, sold, bought, 8, 0)

    prim = stop_exit(hit)
    if prim is None:
        rec.update(exit="expiry", exit_ts=expiry + pd.Timedelta(hours=15, minutes=30), exit_spot=S_T,
                   gross_pnl=exp_gross, net_pnl=exp_gross - exp_cost)
    else:
        t, _, net = prim
        i = grid.get_loc(t)
        rec.update(exit="stop", exit_ts=t, exit_spot=sp_grid.iloc[i], net_pnl=net,
                   stop_gap=bool(t.time() == time(9, 15) and t.normalize() > entry_day),
                   stop_stale=bool(AGE.iloc[i].max() > FRESH_MIN),
                   stop_side="call" if sp_grid.iloc[i] > s0 else "put",
                   stop_ages=";".join(f"{k}:{AGE.iloc[i][k]:.0f}" for k in LEGS))
    rec["days_held"] = int(np.busday_count(entry_day.date(), pd.Timestamp(rec["exit_ts"]).date())) + 1
    for lab, m, nm, sl in (("confirm2", hit & hit.shift(1, fill_value=False), False, SLIP),
                           ("fresh", hit & fresh, False, SLIP), ("nextmin", hit, True, SLIP),
                           ("slip1", hit, False, 1.0), ("slip2", hit, False, 2.0), ("slip3", hit, False, 3.0)):
        r = stop_exit(m, nm, sl)
        rec[f"{lab}_net"] = rec["nostop_net"] if r is None else r[2]
    return rec


def delayed(ch, spot, settle, e, d, prev, source):
    """Sensitivity for cycles the primary skips: enter at the first minute (from 09:20, any full day
    before expiry, until 15:00) at which all four legs have traded in the previous 5 minutes."""
    days = sorted(set(spot.index.normalize()) & set(pd.date_range(d if d is not None else prev + pd.Timedelta(days=1), e - pd.Timedelta(days=1))))
    for day in days:
        for m in pd.date_range(day + ENTRY_T, day + pd.Timedelta(hours=15), freq="1min"):
            if m not in spot.index:
                continue
            r = run_cycle(ch, spot, settle, e, day, prev, source, t_override=m)
            if r["status"] == "ok":
                return r
            if not r["status"].startswith("no price"):
                break
    return None


def run_source(ch, spot, settle, source, only=None, first_prev=None):
    res = []
    for e, d, prev in cycles(ch, spot, first_prev):
        if only is not None and e not in only:
            continue
        r = run_cycle(ch, spot, settle, e, d, prev, source)
        if r["status"] != "ok" and only is None:
            dr = delayed(ch, spot, settle, e, d, prev, source)
            r["delayed"] = dr
        res.append(r)
    return res


def main():
    OUT.mkdir(exist_ok=True)
    settle = official_close()
    kspot = kite_spot_2020_2024()
    kch = kaggle_chain(kspot)
    res = run_source(kch, kspot, settle, "kaggle")
    cch, cspot = corrected_chain()
    res += run_source(cch, cspot, settle, "corrected", first_prev=KAGGLE_END)
    dl = [r.pop("delayed", None) for r in res]
    tr = pd.DataFrame(res)
    tr.to_csv(OUT / "trades.csv", index=False)
    skipped = tr[tr.status != "ok"][["entry_day", "expiry", "status"]].reset_index(drop=True)
    dd = pd.DataFrame([x if x else {} for x, r in zip(dl, res) if r["status"] != "ok"])
    pd.concat([skipped, dd.add_prefix("delayed_")], axis=1).to_csv(OUT / "skipped_delayed.csv", index=False)
    # stitch check: Oct 2024 expiries on both sources
    och, ospot = corrected_chain(after=pd.Timestamp("2024-09-26"), upto=KAGGLE_END)
    ov_exp = set(och.expiry.unique())
    a = pd.DataFrame(run_source(och, ospot, settle, "corrected", ov_exp, pd.Timestamp("2024-09-26")))
    b = tr[pd.to_datetime(tr.expiry).isin(ov_exp)]
    pd.concat([a, b]).sort_values(["expiry", "source"]).to_csv(OUT / "overlap.csv", index=False)
    ok = tr[tr.status == "ok"]
    gaps = tr.gap_days.value_counts().sort_index().to_dict()
    print(f"cycles {len(tr)}, traded {len(ok)}; skipped: {tr[tr.status != 'ok'].status.value_counts().to_dict()}; "
          f"days between expiries: {gaps}")


if __name__ == "__main__":
    main()
