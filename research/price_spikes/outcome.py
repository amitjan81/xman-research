"""Quality score and post-spike outcome class for the confirmed spikes (owner-agreed 2026-12-14).

Quality (no look-ahead past the spike): geometric mean of percentile ranks of
  surprise    max |L| over the episode
  tradable    |r| / (stock-day median spread + CHARGES_BPS)        (round-trip cost)
  prominence  |r| / high-low range of the minute mids over the PRIOR_RANGE bars before start_mod
Tiers: A top 25%, B middle 50%, C bottom 25%.

Outcome, measured on the stock mid from the spike's visibility (end of bar onset_mod), h = 1..30:
  R(h) = (ln mid(onset+h) - ln mid(start_mod)) / r     (1.0 = the spike's own move, 0 = all given back)
  continuing  max R >= 1.5 and R(30) >= 1.0 and min R > 0.3
  reverting   min R <= 0.3 and R(30) < 1.0
  holding     0.5 <= R(15), R(30) <= 1.5
  mixed       otherwise;  censored if onset + 30 runs past the 15:29 bar
Excursions from visibility, in bps net of cost: best follow = max sign*(lm(t) - lm(onset)),
best fade = max of the opposite, each minus the round-trip cost.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

import audit

OUT = Path(__file__).parent / "out"
H, PRIOR_RANGE, CHARGES_BPS, LAST_BAR = 30, 30, 3.0, 15 * 60 + 29
EX_PER_CLASS = 5


def main() -> None:
    e = pd.read_csv(OUT / "spikes.csv")
    b = pd.read_parquet(OUT / "bars_1m.parquet").set_index(["token", "day", "mod"]).sort_index()
    rows = []
    for _, ev in e.iterrows():
        g = b.loc[(ev.token, ev.day)]
        mid = g["mid"].reindex(range(ev.start_mod - PRIOR_RANGE, LAST_BAR + 1)).ffill()
        lm = np.log(mid)
        sprd = g["spread_bps"].median()
        cost = sprd + CHARGES_BPS
        r = ev.r_bps / 1e4
        prior = mid.loc[ev.start_mod - PRIOR_RANGE: ev.start_mod]
        rng = np.log(prior.max() / prior.min()) * 1e4
        out = {"cost_bps": cost, "tradable": abs(ev.r_bps) / cost,
               "prominence": abs(ev.r_bps) / rng if rng > 0 else np.nan, "prior_range_bps": rng}
        end = ev.onset_mod + H
        fwd = lm.loc[ev.onset_mod + 1: min(end, LAST_BAR)]
        R = (fwd - lm.loc[ev.start_mod]) / r
        sgn = np.sign(r)
        pnl = sgn * (fwd - lm.loc[ev.onset_mod]) * 1e4
        out.update(best_follow_net=pnl.max() - cost, best_fade_net=(-pnl).max() - cost,
                   R5=R.get(ev.onset_mod + 5, np.nan), R15=R.get(ev.onset_mod + 15, np.nan),
                   R30=R.get(end, np.nan), R_max=R.max(), R_min=R.min())
        if end > LAST_BAR:
            cls = "censored"
        elif out["R_max"] >= 1.5 and out["R30"] >= 1.0 and out["R_min"] > 0.3:
            cls = "continuing"
        elif out["R_min"] <= 0.3 and out["R30"] < 1.0:
            cls = "reverting"
        elif 0.5 <= out["R15"] <= 1.5 and 0.5 <= out["R30"] <= 1.5:
            cls = "holding"
        else:
            cls = "mixed"
        out["outcome"] = cls
        hit_rev = R[R <= 0.3]
        hit_ext = R[R >= 1.5]
        out["min_to_revert"] = hit_rev.index[0] - ev.onset_mod if len(hit_rev) else np.nan
        out["min_to_extend"] = hit_ext.index[0] - ev.onset_mod if len(hit_ext) else np.nan
        rows.append(out)
    e = pd.concat([e, pd.DataFrame(rows, index=e.index)], axis=1)
    e["surprise"] = e.max_absL
    pr = e[["surprise", "tradable", "prominence"]].rank(pct=True)
    e["quality"] = np.exp(np.log(pr).mean(axis=1))
    q = e.quality.rank(pct=True)
    e["tier"] = np.select([q > 0.75, q > 0.25], ["A", "B"], "C")
    e.to_csv(OUT / "spikes_scored.csv", index=False)
    report(e)
    examples(e)


def report(e: pd.DataFrame) -> None:
    pd.set_option("display.width", 200)
    print("outcome counts:", e.outcome.value_counts().to_dict())
    cols = ["r_bps", "surprise", "tradable", "prominence", "quality", "best_follow_net", "best_fade_net"]
    t = e.assign(r_bps=e.r_bps.abs()).groupby("outcome")[cols].median().round(2)
    t.insert(0, "n", e.outcome.value_counts())
    print("\nmedians by outcome:\n", t.to_string())
    print("\ntier x outcome:\n", pd.crosstab(e.tier, e.outcome, margins=True).to_string())
    for c in ["direction", "W", "persistence"]:
        print(f"\n{c} x outcome (row %):\n",
              (pd.crosstab(e[c], e.outcome, normalize="index") * 100).round(0).to_string())
    print("\nminutes to revert (reverting): ", e.loc[e.outcome == "reverting", "min_to_revert"].describe()[["50%", "25%", "75%"]].to_dict())
    print("minutes to extend (continuing):", e.loc[e.outcome == "continuing", "min_to_extend"].describe()[["50%", "25%", "75%"]].to_dict())
    print("\ntop 10 by quality:\n", e.nlargest(10, "quality")[["symbol", "day", "onset", "r_bps", "surprise", "tradable", "prominence", "outcome"]].round(2).to_string())
    print("\nbottom 10 by quality:\n", e.nsmallest(10, "quality")[["symbol", "day", "onset", "r_bps", "surprise", "tradable", "prominence", "outcome"]].round(2).to_string())


def examples(e: pd.DataFrame) -> None:
    audit.PRE, audit.POST = 10, H
    b, _ = audit.series()
    u = pd.read_csv(audit.DATA / "2026-12-07" / "universe.csv")
    fut = u[u.role == "FUT1"].set_index("underlying")["instrument_token"]
    blocks = []
    for cls in ["continuing", "holding", "reverting", "mixed"]:
        sub = e[e.outcome == cls].nlargest(EX_PER_CLASS, "quality").copy()
        sub["fut_token"] = sub.symbol.map(fut)
        panels = "".join(audit.panel(b, ev, i + 1) for i, (_, ev) in enumerate(sub.iterrows()))
        blocks.append(f'<div style="font:600 13px system-ui;margin:10px 0 4px">{cls} '
                      f'(top {len(sub)} by quality of {(e.outcome == cls).sum()})</div><div class="g">{panels}</div>')
    head = ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>Spike outcomes</title><style>'
            'body{font-family:system-ui,sans-serif;margin:12px;background:#fff}'
            '.g{display:grid;grid-template-columns:repeat(5,300px);gap:4px}</style></head><body>'
            '<div style="font-size:13px">Stock mid (blue), 1m VWAP (orange dashed), future mid (green); '
            'bps from move start; shaded = spike window; -10 to +30 minutes around onset.</div>')
    f = OUT / "outcome_examples.html"
    f.write_text(head + "".join(blocks) + "</body></html>")
    subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                    f"--screenshot={OUT / 'outcome_examples.png'}", "--window-size=1560,900", f.as_uri()],
                   capture_output=True, timeout=60)


if __name__ == "__main__":
    main()
