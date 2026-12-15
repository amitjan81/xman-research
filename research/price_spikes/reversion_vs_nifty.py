"""Reversion of confirmed spikes, split by whether the spike was in sync with NIFTY.

Sync during the spike window uses market_share = beta * NIFTY move / stock move (5-min beta):
  against NIFTY  share < 0       (NIFTY moved the other way)
  independent    0 <= share < 0.25
  with NIFTY     share >= 0.25
Reverted = less than 30% of the move left (measured from the move start).
NIFTY after the spike (spike end -> close, signed by spike direction) is ex-post context only.
"""

import numpy as np
import pandas as pd

OUT = "out"
CLOSE = 15 * 60 + 29
NIFTY = 256265

s = pd.read_csv(f"{OUT}/spikes_scored.csv")
b = pd.read_parquet(f"{OUT}/bars_1m.parquet", columns=["token", "day", "mod", "mid", "ltp"])
b = b[b["mod"] <= CLOSE]
b["px"] = b.mid.where(b.token != NIFTY, b.ltp)
b = b.dropna(subset=["px"])
b["lm"] = np.log(b.px)
bi = b.set_index(["token", "day", "mod"]).lm
close = b.sort_values("mod").groupby(["token", "day"]).lm.last()
paths = {k: v.set_index("mod").lm for k, v in b.groupby(["token", "day"])}

rows = []
for _, e in s.iterrows():
    t, d, st, W = e.token, e.day, int(e.start_mod), int(e.W)
    r = e.r_bps / 1e4
    l0 = bi.get((t, d, st))
    on = int(e.onset_mod) if not np.isnan(e.onset_mod) else st
    p = paths[(t, d)]
    after = p[p.index > on]
    n0, n1, nc = bi.get((NIFTY, d, st + W)), bi.get((NIFTY, d, on)), close.get((NIFTY, d))
    R = lambda m: (p.get(min(on + m, CLOSE), np.nan) - l0) / r  # noqa: E731
    rows.append({
        "symbol": e.symbol, "day": d, "start": st, "dir": np.sign(r), "r_bps": e.r_bps,
        "market_share": e.market_share,
        "nifty_win_bps": (n0 - bi.get((NIFTY, d, st))) * 1e4 if n0 is not None else np.nan,
        "nifty_after_dir_bps": np.sign(r) * (nc - n1) * 1e4,
        "R30": R(30), "R60": R(60), "R_eod": (close[(t, d)] - l0) / r,
        "R_min": ((after - l0) / r).min() if len(after) else np.nan,
    })
x = pd.DataFrame(rows)
x["sync"] = pd.cut(x.market_share, [-np.inf, 0, 0.25, np.inf], right=False,
                   labels=["against NIFTY", "independent", "with NIFTY"])
x["nifty_after"] = np.where(x.nifty_after_dir_bps > 10, "NIFTY then moved WITH spike",
                   np.where(x.nifty_after_dir_bps < -10, "NIFTY then moved AGAINST spike", "NIFTY then flat (±10 bps)"))
for c in ["R30", "R60", "R_eod", "R_min"]:
    x[f"rev_{c}"] = x[c] <= 0.3
x["full_rev_eod"] = x.R_eod <= 0


def ci(p, n):
    h = 1.96 * np.sqrt(p * (1 - p) / n)
    return f"{100 * p:.0f}% ({100 * max(p - h, 0):.0f}-{100 * min(p + h, 1):.0f})"


def table(by):
    out = []
    for k, g in x.groupby(by, observed=True):
        out.append({by: k, "n": len(g),
                    "revert by 30m": ci(g.rev_R30.mean(), len(g)),
                    "revert by 60m": ci(g.rev_R60.mean(), len(g)),
                    "revert by close": ci(g.rev_R_eod.mean(), len(g)),
                    "full revert by close": ci(g.full_rev_eod.mean(), len(g)),
                    "revert at any time": ci(g.rev_R_min.mean(), len(g))})
    out.append({by: "ALL", "n": len(x), "revert by 30m": ci(x.rev_R30.mean(), len(x)),
                "revert by 60m": ci(x.rev_R60.mean(), len(x)), "revert by close": ci(x.rev_R_eod.mean(), len(x)),
                "full revert by close": ci(x.full_rev_eod.mean(), len(x)),
                "revert at any time": ci(x.rev_R_min.mean(), len(x))})
    return pd.DataFrame(out).set_index(by)


pd.set_option("display.width", 200)
print("=== by sync with NIFTY during the spike (known at the time) ===")
print(table("sync").to_string())
print("\n=== by what NIFTY did AFTER the spike, to the close (hindsight) ===")
print(table("nifty_after").to_string())
print("\n=== independent/against spikes only, by NIFTY afterwards ===")
xa = x[x.sync != "with NIFTY"]
print(xa.groupby("nifty_after").agg(n=("rev_R_eod", "size"), revert_by_close=("rev_R_eod", "mean")).round(2).to_string())
x.to_csv(f"{OUT}/reversion_vs_nifty.csv", index=False)
