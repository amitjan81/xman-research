"""Restate v2 and C-narrow on point-in-time F&O member months (Fable review 3)."""

import pandas as pd

from c_eval import sample as c_sample, week_t
from membership import is_member
from spikes_ohlcv import OUT
from v2_eval import apply, base

V2 = "pnl_kinf_teod"
C = "pnl_c_kinf_teod_g1"


def tag(x):
    x = x.copy()
    x["member"] = [is_member(s, d) for s, d in zip(x.symbol, x.day)]
    x["wk"] = pd.to_datetime(x.day).dt.to_period("W")
    return x


def line(x, col):
    if len(x) < 10:
        return f"n {len(x)}"
    m, t, nd = week_t(x, col)
    return f"n {len(x):>5} days {nd:>4} daily@12 {m:6.1f} t {t:5.2f}"


def main():
    rows = []
    for u in ("core", "holdout"):
        raw = pd.read_parquet(OUT / f"v2_{u}.parquet")
        v2 = tag(apply(base(raw), 1.5, None))
        c = tag(c_sample(raw))
        for per, f in (("2018-22", lambda d: d.y <= 2022), ("2023-26", lambda d: d.y >= 2023), ("all", lambda d: d.y > 0)):
            if u == "holdout" and per != "all":
                continue
            for nm, d, col in (("v2 all", v2, V2), ("v2 down", v2[v2.r_bps < 0], V2), ("v2 up", v2[v2.r_bps > 0], V2),
                               ("C-narrow", c, C)):
                d = d[f(d)]
                rows.append((u, per, nm, f"{100 * (1 - d.member.mean()):.0f}%", line(d[d.member], col), line(d[~d.member], col)))
    print(pd.DataFrame(rows, columns=["universe", "period", "test", "non-member share", "MEMBER months", "non-member months"])
          .to_string(index=False))


if __name__ == "__main__":
    main()
