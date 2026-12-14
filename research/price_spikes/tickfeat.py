"""Per-minute order-flow features from raw ticks, for the universe stocks and their FUT1.

Per (token, day, minute):
  ofi       sum of L1 order-flow imbalance events (Cont, Kukanov, Stoikov 2014):
            e_n = bq_n 1{b_n >= b_{n-1}} - bq_{n-1} 1{b_n <= b_{n-1}}
                - aq_n 1{a_n <= a_{n-1}} + aq_{n-1} 1{a_n >= a_{n-1}}
  l1depth   mean (bq1 + aq1) / 2 over valid quotes in the minute (to normalise ofi)
  imb5      5-level book imbalance (sum bq - sum aq) / (sum bq + sum aq) at the last valid quote
  n_ticks   snapshots in the minute
Only snapshots with a valid two-sided L1 quote are used; the first valid quote of each
token-day contributes no event.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

DATA = Path("/home/qa/data")
OUT = Path(__file__).parent / "out"
DAYS = ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"]
IST = 19800
OPEN, CLOSE = 9 * 60 + 15, 15 * 60 + 29


def tokens() -> list[int]:
    uni = pd.read_csv(OUT / "universe.csv")
    uni = uni[uni.keep]
    u = pd.read_csv(DATA / DAYS[0] / "universe.csv")
    fut = u[u.role == "FUT1"].set_index("underlying")["instrument_token"]
    return sorted(set(uni.token) | set(uni.symbol.map(fut)))


def one_day(day: str) -> pd.DataFrame:
    cols = ["exch_ts", "token", "b1", "a1", "bq1", "aq1"] + [f"{s}q{i}" for s in "ba" for i in range(2, 6)]
    t = pq.read_table(DATA / day / "ticks.parquet", columns=cols)
    t = t.filter(pc.is_in(t["token"], value_set=pa.array(tokens()))).to_pandas()
    t["mod"] = ((t.exch_ts + IST) % 86400 // 60).astype(np.int32)
    t = t[(t["mod"] >= OPEN) & (t["mod"] <= CLOSE) & (t.b1 > 0) & (t.a1 > 0) & (t.a1 >= t.b1)]
    t = t.sort_values(["token", "exch_ts"], kind="stable")
    g = t.groupby("token")
    pb, pa_, pbq, paq = g.b1.shift(), g.a1.shift(), g.bq1.shift(), g.aq1.shift()
    e = (t.bq1 * (t.b1 >= pb) - pbq * (t.b1 <= pb) - t.aq1 * (t.a1 <= pa_) + paq * (t.a1 >= pa_))
    t["ofi"] = e.where(pb.notna(), 0.0)
    bq = t[["bq1"] + [f"bq{i}" for i in range(2, 6)]].sum(axis=1)
    aq = t[["aq1"] + [f"aq{i}" for i in range(2, 6)]].sum(axis=1)
    t["imb5"] = (bq - aq) / (bq + aq).where(bq + aq > 0)
    t["l1depth"] = (t.bq1 + t.aq1) / 2
    m = t.groupby(["token", "mod"]).agg(ofi=("ofi", "sum"), l1depth=("l1depth", "mean"),
                                         imb5=("imb5", "last"), n_ticks=("ofi", "size")).reset_index()
    m["day"] = day
    return m


def main() -> None:
    with ProcessPoolExecutor(max_workers=5) as ex:
        df = pd.concat(ex.map(one_day, DAYS), ignore_index=True)
    df.to_parquet(OUT / "tickfeat_1m.parquet", index=False)
    print(df.groupby("day").agg(rows=("token", "size"), tokens=("token", "nunique")))


if __name__ == "__main__":
    main()
