"""One row per trial for evaluate.py: out/kills.csv (trial, killed, reason). Run after both run_*.py and kills_derivatives.py."""
import pandas as pd

import common as C
import engine as G
import report_equity as E
from evaluate import FAMILY


def main():
    rows = E.kills()
    gap = E.events(G.Market(C.load_eq()))
    rows.append(("S12", bool(gap <= 0), f"events less matched stocks, 2011-2018: {gap:+.2%}"))
    d = pd.read_csv(C.OUT / "kills_derivatives.csv")
    d = d[d.counts.astype(str) == "True"]
    for t, g in d.groupby("trial"):
        bad = g[g.killed.astype(str) == "True"]
        rows.append((t, len(bad) > 0, " | ".join((bad if len(bad) else g).test)))
    x = pd.DataFrame(rows, columns=["trial", "killed", "reason"])
    assert not x.trial.duplicated().any() and set(x.trial) == set(FAMILY), set(FAMILY) ^ set(x.trial)
    x.to_csv(C.OUT / "kills.csv", index=False)
    print(x.assign(reason=x.reason.str[:110]).to_string(index=False))


if __name__ == "__main__":
    main()
