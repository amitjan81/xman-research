"""Fetch 1-minute Dhan candles for the 98-stock spike universe + NIFTY (or, with `holdout`,
the 120 F&O stocks outside it — the untouched holdout H1), 2018-01-01 -> 2026-12-11.

Additive and idempotent: writes one JSON per (symbol, chunk) into the shared dhan_equity_min
dataset and skips files already there. Chunk boundaries up to 2026-08-24 match the existing
fetch (.scratch/fetch_min.py) so its files are reused.
"""

import json
import pathlib
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

sys.path.insert(0, "/home/qa/xman/backtest/src")
from xman_backtest.dhan.auth import DhanCredentials, TokenProvider  # noqa: E402
from xman_backtest.dhan.client import DhanClient  # noqa: E402

OUT = pathlib.Path("/home/qa/runtime/data/backtest/datasets/dhan_equity_min")
SM = "/home/qa/runtime/data/backtest/dhan_raw/scrip_master/api-scrip-master-2026-08-25.csv"
END = "2026-12-11"
MEMBERSHIP = "/home/qa/runtime/data/backtest/datasets/nse_fo_membership/membership.json"


def chunks():
    out, d0 = [], pd.Timestamp("2018-01-01")
    for stop in (pd.Timestamp("2026-08-24"), pd.Timestamp(END)):
        while d0 <= stop:
            d1 = min(d0 + pd.Timedelta(days=84), stop)
            out.append((d0.date().isoformat(), d1.date().isoformat()))
            d0 = d1 + pd.Timedelta(days=1)
    return out


def main():
    sm = pd.read_csv(SM, low_memory=False)
    eq = sm[(sm.SEM_INSTRUMENT_NAME == "EQUITY") & (sm.SEM_EXM_EXCH_ID == "NSE") & (sm.SEM_SERIES == "EQ")]
    sid = dict(zip(eq.SEM_TRADING_SYMBOL, eq.SEM_SMST_SECURITY_ID))
    uni = pd.read_csv(pathlib.Path(__file__).parent / "out" / "universe.csv")
    mode = sys.argv[1] if len(sys.argv) > 1 else "core"
    holdout = mode != "core"
    if mode == "h3":  # stocks in F&O at some point 2018+ (point-in-time membership) but not in today's 218
        mem = json.loads(pathlib.Path(MEMBERSHIP).read_text())
        ever = set().union(*(set(v[1]) for k, v in mem.items() if k >= "2018-01"))
        names = sorted(ever - set(uni.symbol))
    else:  # holdout = the 120 F&O stocks outside the 98
        names = sorted(uni[~uni.keep].symbol if holdout else uni[uni.keep].symbol)
    missing = [s for s in names if s not in sid]
    if missing:
        print("no scrip-master id:", missing, flush=True)
    targets = [(s, str(sid[s]), "NSE_EQ", "EQUITY") for s in names if s in sid]
    if not holdout:
        targets.append(("NIFTY_INDEX", "13", "IDX_I", "INDEX"))
    jobs = []
    for s, i, seg, typ in targets:
        (OUT / s).mkdir(parents=True, exist_ok=True)
        for f, t in chunks():
            p = OUT / s / f"{f}_{t}.json"
            if not p.is_file():
                jobs.append((i, seg, typ, f, t, p))
    print(f"targets {len(targets)}  jobs {len(jobs)}", flush=True)
    cl = DhanClient(TokenProvider(DhanCredentials.from_env_file()))
    st = {"ok": 0, "err": 0, "t0": time.time()}
    lock = threading.Lock()

    def go(job):
        i, seg, typ, f, t, p = job
        try:
            d = cl.intraday(security_id=i, exchange_segment=seg, instrument_type=typ, from_date=f, to_date=t)
            p.write_text(json.dumps(d))
            k = "ok"
        except Exception as e:  # noqa: BLE001
            k = "err"
            print(f"  ERR {p.parent.name} {f}: {str(e)[:80]}", flush=True)
        with lock:
            st[k] += 1
            n = st["ok"] + st["err"]
            if n % 100 == 0:
                print(f"  {n}/{len(jobs)} ok={st['ok']} err={st['err']} {n / (time.time() - st['t0']) * 60:.0f}/min", flush=True)

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(go, jobs))
    print(f"DONE ok={st['ok']} err={st['err']}", flush=True)


if __name__ == "__main__":
    main()
