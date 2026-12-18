"""Trend / crash-week defence test (pre-registration + Fable round-1 amendments in LEARNINGS.md).

Re-runs every primary cycle of ic_backtest.py (out/trades.csv) under the baseline V0 (owner's rules)
and the pre-registered variants, on identical entries, prices, costs and settlement; plus the 9
delayed early-2020 cycles (COVID weeks) reported separately. Each variant is also run with a
next-minute stop fill and with 2-pt stop-exit slippage (robustness).

  python trend_defense.py   -> out/trend_defense.csv   (one row per cycle x variant x fill mode)
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

import ic_backtest as ic

SLIP = ic.SLIP


@dataclass(frozen=True)
class Variant:
    name: str
    near: int = 300
    far: int = 700
    stop: str = "prem"          # prem (whole condor, 2x raw credit) | side | spot
    exit_before: bool = False   # close 15:15 on the last traded session before expiry
    trend: str = ""             # "" | skip | skew
    tail: bool = False          # extra long PE at ATM - 700 - straddle, held to expiry


VARIANTS = [
    Variant("V0"),
    Variant("V1_side", stop="side"),
    Variant("V2_spot", stop="spot"),
    Variant("V3_w500", far=500),
    Variant("V4_w600", far=600),
    Variant("V5_skip", trend="skip"),
    Variant("V6_skew", trend="skew"),
    Variant("V7_preexp", exit_before=True),
    Variant("V8_tail", tail=True),
]
FILLS = {"base": (False, SLIP), "nextmin": (True, SLIP), "slip2": (False, 2.0)}


def entry_price(s, t915, t_entry):
    win = s[(s.index >= t915) & (s.index <= t_entry)]
    traded = win[win.volume > 0]
    if not traded.empty:
        return traded.close.iloc[-1]
    if not win.empty:
        return win.close.iloc[-1]
    nxt = s[(s.index > t_entry) & (s.index <= t_entry + pd.Timedelta(minutes=ic.FRESH_MIN))]
    return nxt.close.iloc[0] if not nxt.empty else np.nan


def trend_signal(daily, entry_day):
    """5-session move to the prior official close (known before the 09:15 open)."""
    prior = daily[daily.index < entry_day]
    return float(prior.iloc[-1] - prior.iloc[-6]) if len(prior) >= 6 else np.nan


def run_variant(v, z, spot, settle, expiry, entry_day, t_entry, straddle, sig, nextmin=False, slip_x=SLIP):
    s0 = spot.get(t_entry, np.nan)
    atm = ic.STEP * round(s0 / ic.STEP)
    fired = bool(not np.isnan(sig) and abs(sig) >= straddle)
    rec = {"variant": v.name, "trend_fired": fired}
    if v.trend == "skip" and fired:
        return {**rec, "status": "ok", "net": 0.0, "exit": "skipped", "width": v.far - v.near, "credit": 0.0,
                "held_exp": False, "tail_px": 0.0, "n_stale": 0}
    c = atm + (int(np.sign(sig)) * 100 if v.trend == "skew" and fired else 0)
    legs = {"sc": (c + v.near, "CE", -1), "lc": (c + v.far, "CE", 1),
            "sp": (c - v.near, "PE", -1), "lp": (c - v.far, "PE", 1)}
    if v.tail:
        legs["hp"] = (ic.STEP * round((atm - 700 - straddle) / ic.STEP), "PE", 1)
    t915 = max(entry_day + pd.Timedelta(hours=9, minutes=15), t_entry - pd.Timedelta(minutes=ic.FRESH_MIN))
    S, px0 = {}, {}
    for k, (K, ot, _) in legs.items():
        S[k] = ic.leg_series(z, K, ot)
        px0[k] = entry_price(S[k], t915, t_entry)
        if np.isnan(px0[k]):
            return {**rec, "status": f"no price {k}"}
    raw = {"call": px0["sc"] - px0["lc"], "put": px0["sp"] - px0["lp"]}
    C = raw["call"] + raw["put"]                       # raw condor credit (stop trigger basis, as V0)
    credit = C - 4 * SLIP
    rec.update(credit=credit, width=v.far - v.near, centre=c, tail_px=px0.get("hp", 0.0))
    if credit <= 0:
        return {**rec, "status": "non-positive credit"}

    end = expiry + pd.Timedelta(hours=23)
    held = True
    if v.exit_before:
        days = sorted({d for d in spot.index.normalize() if entry_day <= d < expiry})
        if days:
            end, held = days[-1] + pd.Timedelta(hours=15, minutes=15), False
    grid = spot[(spot.index > t_entry) & (spot.index <= end)].index
    if not len(grid):
        return {**rec, "status": "empty grid"}
    P = pd.DataFrame({k: S[k].close.reindex(S[k].index.union(grid)).ffill().reindex(grid).fillna(px0[k])
                      for k in legs})
    AGE = {}
    for k in legs:
        tt = pd.Series(S[k].index[S[k].volume > 0], index=S[k].index[S[k].volume > 0])
        last = tt.reindex(tt.index.union(grid)).ffill().reindex(grid)
        AGE[k] = (grid.to_series() - last).dt.total_seconds() / 60
    sp = spot.reindex(grid)
    val = {"call": P.sc - P.lc, "put": P.sp - P.lp}

    def first(mask):
        return int(np.argmax(mask.to_numpy())) if mask.any() else None

    trig = {"call": None, "put": None}                 # grid index of the trigger minute per side
    if v.stop == "prem":
        i = first(val["call"] + val["put"] >= 2 * C)
        trig = dict.fromkeys(trig, i)
    elif v.stop == "side":
        for s in trig:
            trig[s] = first(val[s] - raw[s] >= C)      # this side alone has lost the whole credit
    elif v.stop == "spot":
        i = first((sp >= c + v.near) | (sp <= c - v.near))
        trig = dict.fromkeys(trig, i)

    S_T = settle.get(expiry, np.nan)
    if held and np.isnan(S_T):
        return {**rec, "status": "no settlement"}
    gross = sold = bought = exercised = 0.0
    n_orders, n_stale, exit_ts = len(legs), 0, []
    for k, (K, ot, sgn) in legs.items():
        side = "call" if k in ("sc", "lc") else "put"
        i = None if k == "hp" else trig[side]          # tail put rides to expiry whatever happens
        if i is not None:
            j, sl = (min(i + 1, len(grid) - 1) if nextmin else i), slip_x
            exit_ts.append(grid[i])
        elif not held:
            j, sl = len(grid) - 1, SLIP                # scheduled pre-expiry exit
        else:
            j = None
        e = px0[k]
        if j is not None:                              # closed by order
            xp = P[k].iloc[j]
            gross += (e - xp if sgn < 0 else xp - e) - SLIP - sl
            n_orders += 1
            sold += e if sgn < 0 else xp
            bought += xp if sgn < 0 else e
            n_stale += int(i is not None and AGE[k].iloc[j] > ic.FRESH_MIN)
        else:                                          # settled at intrinsic on the official close
            intr = max(S_T - K, 0) if ot == "CE" else max(K - S_T, 0)
            gross += (e - intr if sgn < 0 else intr - e) - SLIP
            sold += e if sgn < 0 else 0
            bought += e if sgn > 0 else 0
            exercised += intr if sgn > 0 else 0
    net = gross - ic.cost_pts(entry_day, sold, bought, n_orders, exercised)
    # expiry-day ELM applies to short legs open on expiry day (the long tail put adds none)
    both_closed = all(i is not None for i in trig.values())
    open_to_expiry = (held and not both_closed) or any(t.normalize() >= expiry for t in exit_ts)
    rec.update(status="ok", net=net, n_stale=n_stale, held_exp=bool(open_to_expiry),
               exit="stop" if exit_ts else ("expiry" if held else "pre-expiry"),
               exit_ts=min(exit_ts) if exit_ts else grid[-1],
               sides_stopped=",".join(s for s, i in trig.items() if i is not None))
    return rec


def week_label(spot, settle, expiry, t_entry, straddle):
    """Outcome label from V0's strikes (attribution only)."""
    s0 = spot.get(t_entry)
    atm = ic.STEP * round(s0 / ic.STEP)
    path = spot[(spot.index > t_entry) & (spot.index <= expiry + pd.Timedelta(hours=23))]
    S_T = settle.get(expiry, np.nan)
    hi, lo = path.max(), path.min()
    if S_T >= atm + 300 or S_T <= atm - 300:
        lab = "trend"
    elif hi >= atm + 300 or lo <= atm - 300:
        lab = "touch"
    else:
        lab = "range"
    severe = abs(S_T - s0) >= 2 * straddle or max(hi - s0, s0 - lo) >= 600
    return {"week": lab, "severe": bool(severe), "move": S_T - s0, "max_up": hi - s0, "max_dn": lo - s0}


def run_cycles(cyc, settle, chains, sample):
    rows = []
    for e, d, t_entry, straddle, source in cyc:
        groups, spot = chains[source]
        z = groups.get(e)
        z = z[z.ts >= d]
        sig = trend_signal(settle, d)
        lab = week_label(spot, settle, e, t_entry, straddle)
        base = {"sample": sample, "expiry": e.date(), "entry_day": d.date(), "source": source,
                "spot": spot.get(t_entry), "straddle": straddle, "trend_sig": sig, **lab}
        v0 = {}
        for v in VARIANTS:
            for fill, (nm, sl) in FILLS.items():
                r = run_variant(v, z, spot, settle, e, d, t_entry, straddle, sig, nm, sl)
                if v.name == "V0":
                    v0[fill] = r
                fb = r["status"] != "ok"
                if fb:                                 # unpriceable variant leg -> V0 trade (paired)
                    r = {**v0[fill], "variant": v.name, "fallback_reason": r["status"]}
                rows.append({**base, **r, "fill": fill, "fallback": fb})
    return rows


def main():
    tr = pd.read_csv(ic.OUT / "trades.csv", parse_dates=["entry_day", "expiry"])
    ok = tr[tr.status == "ok"]
    settle = ic.official_close()
    kspot = ic.kite_spot_2020_2024()
    kch = ic.kaggle_chain(kspot)
    cch, cspot = ic.corrected_chain()
    chains = {"kaggle": (dict(tuple(kch.groupby("expiry"))), kspot),
              "corrected": (dict(tuple(cch.groupby("expiry"))), cspot)}
    cyc = [(r.expiry, r.entry_day, r.entry_day + ic.ENTRY_T, r.straddle, r.source) for r in ok.itertuples()]
    rows = run_cycles(cyc, settle, chains, "primary")
    dl = pd.read_csv(ic.OUT / "skipped_delayed.csv", parse_dates=["delayed_entry_day", "delayed_expiry",
                                                                   "delayed_entry_ts"])
    dl = dl[dl.delayed_status == "ok"]
    dcyc = [(r.delayed_expiry, r.delayed_entry_day, r.delayed_entry_ts, r.delayed_straddle, r.delayed_source)
            for r in dl.itertuples()]
    rows += run_cycles(dcyc, settle, chains, "covid_delayed")
    out = pd.DataFrame(rows)
    out.to_csv(ic.OUT / "trend_defense.csv", index=False)
    v0 = out[(out["sample"] == "primary") & (out.variant == "V0") & (out.fill == "base")].set_index("expiry").net
    chk = ok.set_index(ok.expiry.dt.date).net_pnl
    print("V0 vs ic_backtest: max |diff| =", round(float((v0 - chk.reindex(v0.index)).abs().max()), 4))
    b = out[out.fill == "base"]
    print(b.groupby(["sample", "variant"]).agg(n=("net", "size"), mean=("net", "mean"), total=("net", "sum"),
                                                fallback=("fallback", "sum")).round(1))


if __name__ == "__main__":
    main()
