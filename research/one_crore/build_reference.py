"""Cash index, NIFTY total return, MON100 NAV. Output: datasets/nse_reference/{cash,nifty,mon100_nav}.parquet + checks."""
import pathlib

import numpy as np
import pandas as pd
import requests

R = pathlib.Path("/home/qa/runtime/data/backtest/datasets/nse_reference")
NIFTY_NAMES = ["S&P CNX NIFTY", "CNX NIFTY", "NIFTY 50"]   # successive official names of the same index


def nav(code):
    j = requests.get(f"https://api.mfapi.in/mf/{code}", headers={"User-Agent": "Mozilla/5.0"}, timeout=60).json()
    d = pd.DataFrame(j["data"])
    d["date"] = pd.to_datetime(d.date, format="%d-%m-%Y")
    s = d.set_index("date").nav.astype(float).sort_index()
    return s[s > 0], j["meta"]["scheme_name"]


def ann(s, a, b):
    s = s[a:b].dropna()
    return (s.iloc[-1] / s.iloc[0]) ** (365.25 / (s.index[-1] - s.index[0]).days) - 1


def main():
    ix = pd.read_parquet(R / "index_daily.parquet")
    ix["date"] = pd.to_datetime(ix.date)
    one = ix[ix["index"] == "NIFTY 1D RATE INDEX"].drop_duplicates("date").set_index("date").close.sort_index()
    cash, name = nav(103347)          # one liquid fund throughout: the splice to the 1D rate failed its 0.5-point check
    for p, q in (("2016-06-23", "2018-12-31"), ("2019-01-01", "2026-12-24")):
        print(f"cash {name} {p}..{q}: {ann(cash, p, q):.2%} vs NIFTY 1D rate {ann(one, p, q):.2%}")
    cash = cash / cash.iloc[0]
    cash = cash.resample("D").ffill()["2009-12-01":]
    cash.rename("cash").to_frame().to_parquet(R / "cash.parquet")
    print("cash return by year:", {y: f"{g.iloc[-1] / g.iloc[0] - 1:.1%}" for y, g in cash.groupby(cash.index.year)})
    n = ix[ix["index"].isin(NIFTY_NAMES)].drop_duplicates("date").set_index("date").sort_index()
    y = pd.read_csv(R / "yahoo/NSEI.csv", parse_dates=["date"]).set_index("date").close
    j = pd.concat([n.close, y], axis=1, keys=["nse", "yh"], sort=True).dropna()
    print("NSE vs Yahoo NIFTY: median |diff| bps", round(1e4 * (j.nse / j.yh - 1).abs().median(), 2), "max", round(1e4 * (j.nse / j.yh - 1).abs().max(), 1))
    first = n.index[0]
    px = n.close.combine_first(y["2009-12-01":])            # Yahoo before 2012-02-21 and on days NSE has no index file
    px = px[px.index.isin(y.index) | px.index.isin(n.index)]
    dy = n.div_yield.reindex(px.index).ffill().bfill()
    tri = (1 + px.pct_change().fillna(0) + dy.shift(1).fillna(dy.iloc[0]) / 100 / 252).cumprod()
    pd.DataFrame({"px": px, "div_yield": dy, "tri": tri}).to_parquet(R / "nifty.parquet")
    e = pd.read_csv(R / "yahoo/NIFTYBEES.NS.csv", parse_dates=["date"]).set_index("date").adjclose
    for p, q in (("2012-03-01", "2018-12-31"), ("2019-01-01", "2026-12-24"), ("2012-03-01", "2026-12-24")):
        print(f"TRI {p}..{q}: {ann(tri, p, q):.2%}  NIFTYBEES adj {ann(e, p, q):.2%}  price {ann(px, p, q):.2%}")
    gaps = pd.bdate_range(first, "2026-12-24").difference(n.index)
    print("weekday gaps in NSE index files:", len(gaps), "of which NIFTY traded on Yahoo:", len(gaps.intersection(y.index)), list(gaps.intersection(y.index).astype(str))[:12])
    m, name = nav(114984)
    m.rename("nav").to_frame().to_parquet(R / "mon100_nav.parquet")
    print(name, len(m), m.index[0].date(), m.index[-1].date())


if __name__ == "__main__":
    main()
