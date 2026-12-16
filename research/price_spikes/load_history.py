"""Load Dhan 1-minute candles (dhan_equity_min) into the detector's panel format."""

import json
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path("/home/qa/runtime/data/backtest/datasets/dhan_equity_min")
IST = 19800


def load_symbol(sym: str) -> pd.DataFrame:
    frames = []
    for f in sorted((ROOT / sym).glob("*.json")):
        d = json.loads(f.read_text())
        if not isinstance(d, dict) or not d.get("timestamp"):
            continue
        frames.append(pd.DataFrame({k: d[k] for k in ("open", "high", "low", "close", "volume", "timestamp")}))
    if not frames:
        return pd.DataFrame()
    x = pd.concat(frames).drop_duplicates("timestamp").sort_values("timestamp")
    ts = x.timestamp.to_numpy().astype(np.int64) + IST
    out = pd.DataFrame({
        "symbol": sym,
        "day": pd.to_datetime(ts // 86400, unit="D").strftime("%Y-%m-%d"),
        "mod": ((ts % 86400) // 60).astype(np.int32),
        "o": x.open.to_numpy(), "h": x.high.to_numpy(), "l": x.low.to_numpy(),
        "c": x.close.to_numpy(), "v": x.volume.to_numpy(),
    })
    # a few minutes carry two candles (sub-minute timestamps); keep the last
    out = out.drop_duplicates(["day", "mod"], keep="last")
    return out[(out.c > 0) & (out.h >= out.l)]
