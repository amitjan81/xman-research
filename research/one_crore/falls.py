"""Broad index (equal weight of size ranks 1-500, daily) and its falls of 10% or more since 2021. Output: out/falls.csv, out/broad_index.csv."""
import numpy as np
import pandas as pd

import common as C
import engine as G


def broad():
    m = G.Market(C.load_eq())
    ok = m.elig & (m.rank <= 500)
    r = np.where(ok[:-1], m.ret[1:], np.nan)                    # yesterday's members, today's return
    return pd.Series(np.r_[0.0, np.nan_to_num(np.nanmean(np.clip(r, -0.9, 3), axis=1))], m.days)


def main():
    x = (1 + broad()).cumprod()
    x.rename("broad").to_csv(C.OUT / "broad_index.csv")
    n, g = C.nifty().tri.reindex(x.index, method="ffill"), C.etf("GOLDBEES").c_adj.reindex(x.index, method="ffill")
    w = x["2020-12-31":]
    out, peak, low = [], w.index[0], None
    for d, v in w.items():
        if v >= w[peak]:
            if low is not None and w[low] / w[peak] <= 0.90:
                out.append((peak, low, d))
            peak, low = d, None
        elif low is None or v < w[low]:
            low = d
    if low is not None and w[low] / w[peak] <= 0.90:
        out.append((peak, low, pd.NaT))
    f = pd.DataFrame(out, columns=["peak", "low", "recovered"])
    f["broad"] = [100 * (w[b] / w[a] - 1) for a, b in zip(f.peak, f.low)]
    f["nifty"] = [100 * (n[b] / n[a] - 1) for a, b in zip(f.peak, f.low)]
    f["gold"] = [100 * (g[b] / g[a] - 1) for a, b in zip(f.peak, f.low)]
    f.round(1).to_csv(C.OUT / "falls.csv", index=False)
    print(f.round(1).to_string())


if __name__ == "__main__":
    main()
