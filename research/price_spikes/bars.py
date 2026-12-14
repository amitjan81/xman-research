"""Build 1-minute bars for SPOT stocks, their near-month futures (FUT1) + NIFTY 50 from the raw tick capture.

Source: /home/qa/data/<YYYY-MM-DD>/ticks.parquet (Kite FULL-mode snapshots) and universe.csv.

Per (token, minute) bar, minute = floor(exch_ts / 60) in IST:
  mid        last valid mid (b1>0, a1>0, a1>=b1) seen in the minute
  spread_bps spread at that last valid quote
  n_quotes   number of snapshots with a valid quote in the minute
  depth5     total bid+ask quantity over 5 levels at that last valid quote
  cum_vol    last cumulative day volume seen
  cum_turn   cumulative turnover since first tick of the day, sum(d volume * ltp)
  ltp        last traded price (NIFTY: index value)

Interval VWAP over any window is then (cum_turn_t - cum_turn_s) / (cum_vol_t - cum_vol_s).
"""

from __future__ import annotations

import sys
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
NIFTY_TOKEN = 256265
IST_OFFSET_S = 19800  # +05:30
COLS = ["exch_ts", "token", "ltp", "volume", "atp", "b1", "a1"] + \
    [f"{s}q{i}" for s in "ba" for i in range(1, 6)]


def universe() -> pd.DataFrame:
    return pd.read_csv(DATA / DAYS[0] / "universe.csv")


def build_day(day: str) -> pd.DataFrame:
    u = universe()
    tokens = set(u.loc[u.role.isin(["SPOT", "FUT1"]), "instrument_token"]) | {NIFTY_TOKEN}
    tbl = pq.read_table(DATA / day / "ticks.parquet", columns=COLS)
    tbl = tbl.filter(pc.is_in(tbl["token"], value_set=pa.array(sorted(tokens))))
    t = tbl.to_pandas()
    # minute of day in IST, 0 = 00:00
    sec_of_day = (t["exch_ts"].to_numpy() + IST_OFFSET_S) % 86400
    t["mod"] = (sec_of_day // 60).astype(np.int32)
    t = t[(t["mod"] >= 9 * 60 + 15) & (t["mod"] <= 15 * 60 + 29)]
    t = t.sort_values(["token", "exch_ts"], kind="stable")

    valid = (t["b1"] > 0) & (t["a1"] > 0) & (t["a1"] >= t["b1"])
    q = t[valid].copy()
    q["mid"] = (q["b1"] + q["a1"]) / 2
    q["spread_bps"] = (q["a1"] - q["b1"]) / q["mid"] * 1e4
    q["depth5"] = q[[f"{s}q{i}" for s in "ba" for i in range(1, 6)]].sum(axis=1)
    qb = q.groupby(["token", "mod"]).agg(
        mid=("mid", "last"), spread_bps=("spread_bps", "last"), n_quotes=("mid", "size"),
        depth5=("depth5", "last"),
    )
    # atp is rounded to 2 decimals, so atp*volume carries an error of up to 0.005*cum_volume
    # rupees -- tens of bps on a 1-minute VWAP for a liquid name. Instead price each
    # snapshot-to-snapshot volume increment at that snapshot's ltp.
    dv = t.groupby("token")["volume"].diff().clip(lower=0).fillna(0)
    t["cum_turn"] = (dv * t["ltp"]).groupby(t["token"]).cumsum()
    tb = t.groupby(["token", "mod"]).agg(
        ltp=("ltp", "last"), cum_vol=("volume", "last"), cum_turn=("cum_turn", "last")
    )
    bars = tb.join(qb, how="left").reset_index()
    bars["day"] = day
    return bars


def main() -> None:
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=5) as ex:
        frames = list(ex.map(build_day, DAYS))
    bars = pd.concat(frames, ignore_index=True)
    bars.to_parquet(OUT / "bars_1m.parquet", index=False)
    print(bars.groupby("day").agg(rows=("token", "size"), tokens=("token", "nunique")))
    sys.exit(0)


if __name__ == "__main__":
    main()
