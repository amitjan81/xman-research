"""Download NSE daily bhavcopies (cash and F&O): every listed instrument, including later-delisted names.

Resumable: existing files are skipped; holidays are recorded as misses. Gentle rate (3 workers).
  python fetch_bhavcopy.py [start YYYY-MM-DD] [end YYYY-MM-DD]
"""
import datetime as dt
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests

ROOT = pathlib.Path("/home/qa/runtime/data/backtest/datasets/nse_bhavcopy")
BASE = "https://nsearchives.nseindia.com/content"
UDIFF = dt.date(2024, 7, 8)        # NSE switched to the UDiFF format
H = {"User-Agent": "Mozilla/5.0"}


def urls(kind, d):
    mon, stamp = d.strftime("%b").upper(), d.strftime("%d%b%Y").upper()
    seg, folder = ("cm", "EQUITIES") if kind == "cm" else ("fo", "DERIVATIVES")
    old = f"{BASE}/historical/{folder}/{d.year}/{mon}/{seg}{stamp}bhav.csv.zip"
    new = f"{BASE}/{seg}/BhavCopy_NSE_{seg.upper()}_0_0_0_{d:%Y%m%d}_F_0000.csv.zip"
    return [new, old] if d >= UDIFF else [old, new]


def get(job):
    kind, d = job
    out = ROOT / kind / str(d.year) / f"{d}.zip"
    miss = out.with_suffix(".miss")
    if out.exists() or miss.exists():
        return "have"
    out.parent.mkdir(parents=True, exist_ok=True)
    codes = []
    for u in urls(kind, d):
        for attempt in range(4):
            try:
                r = requests.get(u, headers=H, timeout=30)
            except requests.RequestException:
                time.sleep(3 * (attempt + 1))
                continue
            codes.append(r.status_code)
            if r.status_code == 200 and r.content[:2] == b"PK":
                tmp = out.with_suffix(".part")
                tmp.write_bytes(r.content)
                tmp.rename(out)
                time.sleep(0.25)
                return "ok"
            if r.status_code == 404:
                break
            time.sleep(5 * (attempt + 1))
    if codes and all(c == 404 for c in codes):
        miss.write_text("404")
        return "miss"
    return f"error {d} {kind} {codes}"


def main():
    a = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date(2010, 1, 1)
    b = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.date(2026, 12, 24)
    days = [a + dt.timedelta(i) for i in range((b - a).days + 1)]
    jobs = [(k, d) for d in reversed(days) for k in ("cm", "fo")]  # weekends too: Budget and Muhurat sessions
    tally = {}
    with ThreadPoolExecutor(3) as ex:
        for i, r in enumerate(ex.map(get, jobs), 1):
            key = r.split()[0]
            tally[key] = tally.get(key, 0) + 1
            if key == "error":
                print(r, flush=True)
            if i % 500 == 0:
                print(i, len(jobs), tally, flush=True)
    print("DONE", tally)


if __name__ == "__main__":
    main()
