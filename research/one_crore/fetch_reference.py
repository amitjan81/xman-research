"""Daily reference series: Yahoo (indices, ETFs, VIX) and NSE all-index daily closes with dividend yield.

  python fetch_reference.py   -> datasets/nse_reference/{yahoo/*.csv, index_daily.parquet}
"""
import datetime as dt
import pathlib
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import requests

ROOT = pathlib.Path("/home/qa/runtime/data/backtest/datasets/nse_reference")
H = {"User-Agent": "Mozilla/5.0"}
YAHOO = ["^NSEI", "^NSEBANK", "^INDIAVIX", "NIFTYBEES.NS", "JUNIORBEES.NS", "BANKBEES.NS", "GOLDBEES.NS", "SILVERBEES.NS",
         "LIQUIDBEES.NS", "LTGILTBEES.NS", "MON100.NS", "MOM100.NS", "^GSPC", "^NDX", "INR=X", "GC=F"]


def yahoo(sym):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{requests.utils.quote(sym)}"
    r = requests.get(u, headers=H, timeout=30, params=dict(period1=946684800, period2=1798300000, interval="1d", events="div,split"))
    x = r.json()["chart"]["result"][0]
    q = x["indicators"]["quote"][0]
    d = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close", "volume")})
    d["adjclose"] = x["indicators"].get("adjclose", [{"adjclose": q["close"]}])[0]["adjclose"]
    tz = x["meta"]["gmtoffset"]
    d.insert(0, "date", [dt.datetime.fromtimestamp(t + tz, dt.timezone.utc).date() for t in x["timestamp"]])
    return d.dropna(subset=["close"]).drop_duplicates("date", keep="last")


def index_day(d):
    """All NSE index closes for one day, as published that day (so factor indices are live, not back-filled)."""
    f = ROOT / "index_daily" / f"{d}.csv"
    if f.exists():
        return "have"
    for k in range(4):
        try:
            r = requests.get(f"https://nsearchives.nseindia.com/content/indices/ind_close_all_{d:%d%m%Y}.csv", headers=H, timeout=30)
        except requests.RequestException:
            time.sleep(3 * (k + 1))
            continue
        if r.status_code == 200 and r.text.startswith("Index Name"):
            f.write_text(r.text)
            return "ok"
        if r.status_code == 404:
            return "miss"
        time.sleep(5 * (k + 1))
    return "error"


def main():
    for sub in ("yahoo", "index_daily"):
        (ROOT / sub).mkdir(parents=True, exist_ok=True)
    for s in YAHOO:
        try:
            d = yahoo(s)
            d.to_csv(ROOT / "yahoo" / f"{s.replace('^', '').replace('=', '_')}.csv", index=False)
            print("yahoo", s, len(d), d.date.min(), d.date.max(), flush=True)
        except Exception as e:  # noqa: BLE001
            print("yahoo", s, "FAILED", repr(e)[:150], flush=True)
    days = [dt.date(2012, 1, 1) + dt.timedelta(i) for i in range((dt.date(2026, 12, 24) - dt.date(2012, 1, 1)).days + 1)]
    days = [d for d in days if d.weekday() < 5]
    with ThreadPoolExecutor(3) as ex:
        res = list(ex.map(index_day, days))
    print("index files", pd.Series(res).value_counts().to_dict())
    rows = []
    for f in sorted((ROOT / "index_daily").glob("*.csv")):
        x = pd.read_csv(f, dtype=str)
        x.columns = [c.strip() for c in x.columns]
        rows.append(pd.DataFrame({"date": f.stem, "index": x["Index Name"].str.strip().str.upper(),
                                  "close": pd.to_numeric(x["Closing Index Value"], errors="coerce"),
                                  "div_yield": pd.to_numeric(x["Div Yield"], errors="coerce")}))
    a = pd.concat(rows).dropna(subset=["close"])
    a.to_parquet(ROOT / "index_daily.parquet", index=False)
    g = a.groupby("index").date.agg(["min", "max", "size"])
    print(g[g.index.str.contains("50$|MOMENTUM|LOW|QUALITY|1D RATE|10 YR|MIDCAP 150|SMALLCAP 250|NIFTY 500")].to_string())


if __name__ == "__main__":
    main()
