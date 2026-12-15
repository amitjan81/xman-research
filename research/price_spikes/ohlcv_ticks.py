"""1-minute OHLCV from the 5-day tick capture, traded prices only (no quotes).

A trade snapshot is one where cumulative volume rose; it is placed in the minute of its
last-trade time (ltt). O/H/L/C come from those snapshots' ltp, V from the volume increments.
Snapshots are ~1 s apart, so a trade printed and overwritten within a second is missed.
NIFTY (no volume) uses every snapshot's ltp by exchange time.
Output: out/ohlcv_ticks_1m.parquet  symbol, day, mod, o, h, l, c, v
"""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from tickfeat import CLOSE, DATA, DAYS, IST, OPEN, OUT

NIFTY = 256265


def one_day(day: str) -> pd.DataFrame:
    uni = pd.read_csv(OUT / "universe.csv")
    sym = dict(zip(uni[uni.keep].token, uni[uni.keep].symbol)) | {NIFTY: "NIFTY_INDEX"}
    t = pq.read_table(DATA / day / "ticks.parquet", columns=["exch_ts", "ltt", "token", "ltp", "volume"])
    t = t.filter(pc.is_in(t["token"], value_set=pa.array(list(sym)))).to_pandas()
    t = t.sort_values(["token", "exch_ts"], kind="stable")
    dv = t.groupby("token").volume.diff()
    idx = t.token == NIFTY
    tr = t[(dv > 0) | (idx & (t.ltp > 0))].copy()
    tr["dv"] = dv.loc[tr.index].fillna(0).clip(lower=0)
    ts = np.where(tr.token == NIFTY, tr.exch_ts, tr.ltt)
    tr["mod"] = ((ts + IST) % 86400 // 60).astype(np.int32)
    tr = tr[(tr["mod"] >= OPEN) & (tr["mod"] <= CLOSE)]
    b = tr.groupby(["token", "mod"]).agg(o=("ltp", "first"), h=("ltp", "max"), l=("ltp", "min"),
                                          c=("ltp", "last"), v=("dv", "sum")).reset_index()
    b["symbol"] = b.token.map(sym)
    b["day"] = day
    return b.drop(columns="token")


def main() -> None:
    with ProcessPoolExecutor(max_workers=5) as ex:
        df = pd.concat(ex.map(one_day, DAYS), ignore_index=True)
    df.to_parquet(OUT / "ohlcv_ticks_1m.parquet", index=False)
    print(df.groupby("day").agg(rows=("symbol", "size"), symbols=("symbol", "nunique")).to_string())


if __name__ == "__main__":
    main()
