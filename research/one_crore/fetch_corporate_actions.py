"""NSE corporate actions (all listed equities, incl. later-delisted): splits, bonuses, rights, demergers, dividends.

  python fetch_corporate_actions.py   -> datasets/nse_reference/corporate_actions.parquet
"""
import datetime as dt
import pathlib
import time

import pandas as pd
import requests

OUT = pathlib.Path("/home/qa/runtime/data/backtest/datasets/nse_reference/corporate_actions.parquet")
PAGE = "https://www.nseindia.com/companies-listing/corporate-filings-actions"


def session():
    s = requests.Session()
    s.headers.update({"User-Agent": "Mozilla/5.0", "Accept": "application/json,text/html",
                      "Accept-Language": "en-US,en;q=0.9", "Referer": PAGE})
    s.get(PAGE, timeout=30)
    return s


def main():
    s, rows = session(), []
    a, end = dt.date(2010, 1, 1), dt.date(2026, 12, 31)
    while a <= end:
        b = min(a + dt.timedelta(days=9), end)
        for k in range(6):
            try:
                r = s.get("https://www.nseindia.com/api/corporates-corporateActions", timeout=60,
                          params=dict(index="equities", from_date=f"{a:%d-%m-%Y}", to_date=f"{b:%d-%m-%Y}"))
                j = r.json()
                break
            except (requests.RequestException, ValueError):
                time.sleep(5 * (k + 1))
                s = session()
        else:
            raise SystemExit(f"failed at {a}")
        rows += j
        if a.day <= 10 and a.month == 1:
            print(a, len(rows), flush=True)
        a = b + dt.timedelta(days=1)
        time.sleep(0.4)
    d = pd.DataFrame(rows)[["symbol", "series", "isin", "exDate", "faceVal", "subject", "comp"]].drop_duplicates()
    d["ex_date"] = pd.to_datetime(d.exDate, format="%d-%b-%Y", errors="coerce")
    d.drop(columns="exDate").to_parquet(OUT, index=False)
    print("DONE", len(d), d.ex_date.min(), d.ex_date.max(), d.groupby(d.ex_date.dt.year).size().to_dict())


if __name__ == "__main__":
    main()
