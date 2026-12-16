"""Open interest vs price spikes.

OI arrives about once a minute per contract (median gap 60 s), so 1-minute bars lose nothing.
OI per stock = FUT1 + FUT2 open interest (last value in the minute, carried forward).
Changes are scaled by the stock's median |5-min OI change| on earlier days (causal), so
oi_z5 = 1 means a typical 5-minute OI change for that stock.

Tests:
  A. onset:     do OI changes in the minutes before a spike flag it (model-1 rows)?
  B. direction: does the pre-spike price/OI regime predict the spike's direction?
  C. outcome:   does OI change during the spike separate continuing from reverting?
  D. profile:   average OI change around spike start vs normal minutes.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from model import OUT, auc, cv_logit, lift, RNG
from tickfeat import DATA, DAYS, IST, OPEN, CLOSE


def fut_map() -> pd.DataFrame:
    uni = pd.read_csv(OUT / "universe.csv")
    uni = uni[uni.keep]
    u = pd.read_csv(DATA / DAYS[0] / "universe.csv")
    f = u[u.role.isin(["FUT1", "FUT2"]) & u.underlying.isin(uni.symbol)][["instrument_token", "underlying"]]
    return f.merge(uni[["token", "symbol"]], left_on="underlying", right_on="symbol")[["instrument_token", "token"]]


def one_day(day: str) -> pd.DataFrame:
    fm = fut_map()
    t = pq.read_table(DATA / day / "ticks.parquet", columns=["exch_ts", "token", "oi"])
    t = t.filter(pc.is_in(t["token"], value_set=pa.array(fm.instrument_token.tolist()))).to_pandas()
    t = t[t.oi > 0]
    t["mod"] = ((t.exch_ts + IST) % 86400 // 60).astype(np.int32)
    t = t[(t["mod"] >= OPEN) & (t["mod"] <= CLOSE)].sort_values(["token", "exch_ts"], kind="stable")
    m = t.groupby(["token", "mod"]).oi.last().unstack("mod").reindex(columns=range(OPEN, CLOSE + 1)).ffill(axis=1)
    m = m.stack().rename("oi").reset_index().rename(columns={"token": "instrument_token"})
    m = m.dropna(subset=["oi"]).merge(fm, on="instrument_token")
    m = m.groupby(["token", "mod"]).oi.agg(["sum", "count"]).reset_index()
    m = m[m["count"] == m.groupby("token")["count"].transform("max")]  # both contracts seen
    m = m.rename(columns={"sum": "oi"})[["token", "mod", "oi"]]
    m["day"] = day
    return m


def oi_panel() -> pd.DataFrame:
    with ProcessPoolExecutor(max_workers=5) as ex:
        o = pd.concat(ex.map(one_day, DAYS), ignore_index=True)
    o = o.sort_values(["token", "day", "mod"]).reset_index(drop=True)
    lo = np.log(o.oi)
    grp = lo.groupby([o.token, o.day])
    for k in (1, 3, 5, 15):
        o[f"doi{k}"] = lo - grp.shift(k)
    # causal scale: mean |5-min change| over earlier days (the median is 0 for thinly updated OI);
    # 12-07 (no earlier day) uses the stock's all-day mean - descriptive tests only, model-1 drops 12-07
    dm = o.groupby(["token", "day"]).doi5.apply(lambda x: x.abs().mean()).rename("dm").reset_index()
    dm["scale"] = dm.groupby("token").dm.transform(lambda x: x.expanding().mean().shift())
    dm["scale"] = dm.scale.fillna(dm.groupby("token").dm.transform("mean"))
    o = o.merge(dm[["token", "day", "scale"]], on=["token", "day"])
    for k in (1, 3, 5, 15):
        o[f"oi_z{k}"] = o[f"doi{k}"] / (o.scale * np.sqrt(k / 5))
    return o


def boot_auc(y, s, n=1000):
    a = [auc(y[i], s[i]) for i in (RNG.integers(0, len(y), len(y)) for _ in range(n))]
    return np.nanpercentile(a, [2.5, 97.5])


def main() -> None:
    o = oi_panel()
    print(f"OI panel: {o.token.nunique()} stocks; mean 5-min |OI change| "
          f"{o.groupby('token').doi5.apply(lambda x: x.abs().mean()).median() * 1e4:.1f} bps of OI")
    key = ["token", "day", "mod"]
    oz = o.set_index(key)
    bars = pd.read_parquet(OUT / "bars_1m.parquet", columns=["token", "day", "mod", "mid"]).set_index(key)

    # ---------- A. onset
    m1 = pd.read_parquet(OUT / "model1_rows.parquet").merge(
        o[key + ["oi_z1", "oi_z3", "oi_z5", "oi_z15"]], on=key, how="left")
    m1 = m1.dropna(subset=["oi_z5", "oi_z15"]).reset_index(drop=True)
    for k in (1, 3, 5, 15):
        m1[f"abs_oi_z{k}"] = m1[f"oi_z{k}"].abs()
    y = m1.y.to_numpy()
    print(f"\n=== A. ONSET (model-1 rows {len(m1):,}, positives {y.sum():,}) ===")
    for c in ["oi_z1", "oi_z3", "oi_z5", "oi_z15", "abs_oi_z1", "abs_oi_z3", "abs_oi_z5", "abs_oi_z15"]:
        s = m1[c].clip(*m1[c].quantile([.005, .995])).to_numpy()
        lo, hi = boot_auc(y, s, 300)
        print(f"  {c:11s} AUC {auc(y, s):.3f}  [{lo:.3f}, {hi:.3f}]")
    base = [c for c in pd.read_parquet(OUT / "model1_rows.parquet").columns if c not in ("token", "day", "mod", "y")]
    oi_f = ["oi_z5", "oi_z15", "abs_oi_z1", "abs_oi_z5", "abs_oi_z15"]
    for c in base + oi_f:
        m1[c] = m1[c].clip(*m1[c].quantile([.005, .995]))
    for name, fs in (("existing model", base), ("existing + OI", base + oi_f), ("OI only + time of day", oi_f + ["tod", "tod2"])):
        s = cv_logit(m1, fs, 10.0)
        print(f"  {name:22s} OOF AUC {auc(y, s):.3f}  lift@1% {lift(y, s, .01):.1f}x")

    # ---------- spikes
    sc = pd.read_csv(OUT / "spikes_scored.csv")
    at = lambda idx, t, d, m, c: idx[c].get((t, d, m), np.nan)  # noqa: E731
    rows = []
    for _, ev in sc.iterrows():
        s = np.sign(ev.r_bps)
        if np.isnan(ev.onset_mod):
            continue
        t, d, st = ev.token, ev.day, int(ev.start_mod)
        D = int(max(ev.onset_mod, ev.first_confirmed_mod)) if not np.isnan(ev.first_confirmed_mod) else int(ev.onset_mod)
        sc_ = at(oz, t, d, st, "scale")
        oi = lambda m: at(oz, t, d, m, "oi")  # noqa: E731
        px = lambda m: at(bars, t, d, m, "mid")  # noqa: E731
        rows.append({
            "token": t, "day": d, "dir": s, "outcome": ev.outcome, "W": ev.W,
            "pre_oi": np.log(oi(st) / oi(st - 15)) / sc_ / np.sqrt(3),
            "pre_px": np.log(px(st) / px(st - 15)),
            "win_oi": np.log(oi(D) / oi(st)) / sc_ / np.sqrt(max(D - st, 1) / 5),
            "post_oi": np.log(oi(min(D + 15, CLOSE)) / oi(D)) / sc_ / np.sqrt(3),
        })
    sp = pd.DataFrame(rows).replace([np.inf, -np.inf], np.nan)

    # ---------- B. direction
    b = sp.dropna(subset=["pre_oi", "pre_px"])
    b = b[b.pre_px != 0]
    regime = np.where(b.pre_px > 0, np.where(b.pre_oi > 0, "long build-up", "short covering"),
                      np.where(b.pre_oi > 0, "short build-up", "long unwinding"))
    tab = pd.crosstab(regime, b.dir.map({1: "up spike", -1: "down spike"}))
    tab["% up"] = (100 * tab["up spike"] / tab.sum(axis=1)).round(0)
    print(f"\n=== B. DIRECTION: 15-min regime before the spike vs spike direction ({len(b)} spikes) ===")
    print(tab.to_string())
    yd = (b.dir > 0).astype(int).to_numpy()
    for name, s in (("pre price trend", b.pre_px), ("pre OI change", b.pre_oi),
                    ("OI x trend (build-up signed)", np.sign(b.pre_px) * b.pre_oi.clip(lower=0))):
        lo, hi = boot_auc(yd, s.to_numpy())
        print(f"  AUC for up vs down, {name:28s} {auc(yd, s.to_numpy()):.3f} [{lo:.3f}, {hi:.3f}]")

    # ---------- C. outcome
    c = sp[sp.outcome.isin(["continuing", "reverting"])].dropna(subset=["win_oi"])
    regime = np.where(c.dir > 0, np.where(c.win_oi > 0, "up + OI rising (long build-up)", "up + OI falling (short covering)"),
                      np.where(c.win_oi > 0, "down + OI rising (short build-up)", "down + OI falling (long unwinding)"))
    tab = pd.crosstab(regime, c.outcome)
    tab["% continue"] = (100 * tab.continuing / tab.sum(axis=1)).round(0)
    print(f"\n=== C. OUTCOME: OI change during the spike ({len(c)} spikes) ===")
    print(tab.to_string())
    yc = (c.outcome == "continuing").astype(int).to_numpy()
    for name, s in (("OI change in spike", c.win_oi), ("|OI change| in spike", c.win_oi.abs())):
        lo, hi = boot_auc(yc, s.to_numpy())
        print(f"  AUC continuing vs reverting, {name:22s} {auc(yc, s.to_numpy()):.3f} [{lo:.3f}, {hi:.3f}]")
    pc_ = sp.dropna(subset=["post_oi"])
    print("  median OI z in the 15 min after decision bar, by outcome:")
    print(pc_.groupby("outcome").post_oi.median().round(2).to_string())

    # ---------- D. profile
    prof = []
    for _, ev in sc.iterrows():
        for h in range(-15, 31):
            v = at(oz, ev.token, ev.day, int(ev.start_mod) + h, "oi_z1")
            prof.append((h, v, abs(v)))
    pf = pd.DataFrame(prof, columns=["h", "z", "absz"]).groupby("h").agg(mean_z=("z", "mean"), mean_absz=("absz", "mean"))
    norm = o.oi_z1.abs().mean()
    print(f"\n=== D. PROFILE: mean |1-min OI z| around spike start (normal minute = {norm:.2f}) ===")
    print(pf.loc[[-15, -10, -5, -3, -2, -1, 0, 1, 2, 3, 5, 10, 15, 30]].round(2).T.to_string())
    sp.to_csv(OUT / "oi_spikes.csv", index=False)


if __name__ == "__main__":
    main()
