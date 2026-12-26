"""NSE cash bhavcopies and corporate actions for 1999-06 to 2009-12: the sealed test period of the drawdown study (DRAWDOWN.md)."""
import datetime as dt
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests

from fetch_bhavcopy import get
from fetch_corporate_actions import OUT, session


def main():
    a, b = dt.date(1999, 6, 1), dt.date(2009, 12, 31)
    days = [a + dt.timedelta(i) for i in range((b - a).days + 1)]
    days = [d for d in days if d.weekday() < 5]                    # weekend sessions are rare and probing them annoys the server
    with ThreadPoolExecutor(2) as ex:
        r = pd.Series([x.split()[0] for x in ex.map(lambda d: get(("cm", d)), days)])
    print("files", r.value_counts().to_dict(), flush=True)
    s, rows, x = session(), [], a
    while x <= b:
        y = min(x + dt.timedelta(days=9), b)
        for k in range(6):
            try:
                rows += s.get("https://www.nseindia.com/api/corporates-corporateActions", timeout=60,
                              params=dict(index="equities", from_date=f"{x:%d-%m-%Y}", to_date=f"{y:%d-%m-%Y}")).json()
                break
            except (requests.RequestException, ValueError):
                time.sleep(5 * (k + 1))
                s = session()
        else:
            raise SystemExit(f"failed at {x}")
        x = y + dt.timedelta(days=1)
        time.sleep(0.5)
    d = pd.DataFrame(rows)[["symbol", "series", "isin", "exDate", "faceVal", "subject", "comp"]].drop_duplicates()
    d["ex_date"] = pd.to_datetime(d.exDate, format="%d-%b-%Y", errors="coerce")
    d.drop(columns="exDate").to_parquet(OUT.with_name("corporate_actions_old.parquet"), index=False)
    print("actions by year", d.groupby(d.ex_date.dt.year).size().to_dict())


if __name__ == "__main__":
    main()
