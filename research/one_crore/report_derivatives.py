"""Tables for the derivatives trials from the saved NAVs. python report_derivatives.py [mode]"""
import sys

import pandas as pd

import common as C

NAMES = ["S3", "B_NIFTYconst", "S4", "B_DELTA", "S5", "S7", "S10", "B_S10mid", "S13", "S14", "S15"]
NAV = C.OUT / ("nav_final" if C.FINAL else "nav_dev")
PER = ["build", "check", "pre_final"] + (["final", "rank", "all"] if C.FINAL else [])


def nav(t, m="base"):
    return pd.read_parquet(NAV / f"{t}__{m}.parquet")


def table(m="base"):
    out = []
    for t in NAMES:
        if not (NAV / f"{t}__{m}.parquet").exists():
            continue
        d = nav(t, m)
        for p in PER:
            x = C.metrics(d, p)
            if not x:
                continue
            a, b = C.PERIODS[p]
            q = d[a:b]
            slip = C.metrics(nav(t, "slip2"), p)["excess"]
            out.append([t, p, 100 * x["cagr"], 100 * x["excess"], 100 * x["vol"], x["sharpe"], x["t"], 100 * x["maxdd"], x["calmar"], 100 * q.net_exp.mean(),
                        100 * q.gross_exp.mean(), 100 * q.margin.max(), q.turnover.mean() * 252, 100 * slip])
    return pd.DataFrame(out, columns=["trial", "period", "cagr", "excess", "vol", "sharpe", "t", "maxdd", "calmar", "net%", "gross%", "pkmargin%", "turn/yr", "slip2 exc"])


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    print(table(*sys.argv[1:]).round(2).to_string(index=False))
