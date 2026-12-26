"""Shared loaders, costs, metrics and result format for every trial (DESIGN.md v2).

HOLDOUT LOCK: every loader cuts data at 2022-12-31 unless ONE_CRORE_FINAL=1 is set. That variable is set once, for the single
final run of all strategies together, from a tagged commit. Never set it while developing.
"""
import os
import pathlib

import numpy as np
import pandas as pd

REF = pathlib.Path("/home/qa/runtime/data/backtest/datasets/nse_reference")
PANEL = REF / "panel"
OUT = pathlib.Path(__file__).parent / "out"
FINAL = os.environ.get("ONE_CRORE_FINAL") == "1"
END = pd.Timestamp("2026-12-24") if FINAL else pd.Timestamp("2022-12-31")
START = pd.Timestamp("2011-01-01")                     # 2010 is warm-up only
CAPITAL = 1e7
NIFTY_LOT, STOCK_LOT = 0.165, 0.0635                   # one lot as a share of current equity
PERIODS = {"build": ("2011-01-01", "2018-12-31"), "check": ("2019-01-01", "2022-12-31"), "final": ("2023-01-01", "2026-12-24"),
           "rank": ("2019-01-01", "2026-12-24"), "all": ("2011-01-01", "2026-12-24"), "pre_final": ("2011-01-01", "2022-12-31")}


# ---------------------------------------------------------------- data
def _cut(d, col="date"):
    return d[d[col] <= END]


def load_eq(columns=None):
    cols = None if columns is None else sorted(set(columns) | {"date", "id"})
    return _cut(pd.read_parquet(PANEL / "eq.parquet", columns=cols))


def load_fut():
    return _cut(pd.read_parquet(PANEL / "fut.parquet"))


def load_nopt():
    return _cut(pd.read_parquet(PANEL / "nopt.parquet"))


def load_actions():
    return _cut(pd.read_parquet(PANEL / "actions.parquet"), "xd")


def nifty():
    """px (price index), tri (total return), div_yield."""
    return pd.read_parquet(REF / "nifty.parquet")[:END]


def cash_index():
    """Liquid-fund NAV less 0.2% a year, by calendar day."""
    c = pd.read_parquet(REF / "cash.parquet").cash[:END]
    return c * np.exp(-0.002 * np.arange(len(c)) / 365.25)


def cash_returns(days):
    c = cash_index().reindex(days, method="ffill")
    return c.pct_change().fillna(0.0)


def calendar():
    """Sessions on which both the cash bhavcopy and the NIFTY index exist."""
    d = load_eq(["date"]).date.unique()
    return pd.DatetimeIndex(sorted(set(d) & set(nifty().index)))


def mon100_nav():
    return pd.read_parquet(REF / "mon100_nav.parquet").nav[:END]


def vix():
    v = pd.read_csv(REF / "yahoo/INDIAVIX.csv", parse_dates=["date"]).set_index("date").close
    return v[:END]


def index_close(names):
    """Close and dividend yield of an index under its successive official names."""
    x = pd.read_parquet(REF / "index_daily.parquet")
    x["date"] = pd.to_datetime(x.date)
    x = x[x["index"].isin([n.upper() for n in names])]
    return _cut(x.drop_duplicates("date").set_index("date").sort_index().reset_index()).set_index("date")


ETF_NAMES = {"MON100": ["N100", "MON100"], "LTGILTBEES": ["RRSLGETF", "NETFLTGILT", "LTGILTBEES"]}   # same fund, renamed


def etf(symbol):
    """Split-adjusted ETF bars by symbol from the NSE cash file: o, h, l, c, value, ret, f. ETF ISINs change, so symbol is the key."""
    x = load_eq(["symbol", "o", "h", "l", "c", "value", "vol"])
    x = x[x.symbol.isin(ETF_NAMES.get(symbol, [symbol]))].drop_duplicates("date").set_index("date").sort_index()
    r = x.o / x.c.shift(1)
    fr = np.array([0.001, 0.01, 0.1, 0.2, 0.5])
    k = np.abs(np.log(r.to_numpy()[:, None] / fr))
    f = np.where(np.nanmin(np.where(np.isnan(k), 9, k), axis=1) < 0.12, fr[np.argmin(np.where(np.isnan(k), 9, k), axis=1)], 1.0)
    x["f"] = f
    x["ret"] = x.c / (x.c.shift(1) * x.f) - 1
    adj = x.f[::-1].cumprod()[::-1].shift(-1).fillna(1.0)     # multiplier onto the latest unit basis
    for c in ("o", "h", "l", "c"):
        x[f"{c}_adj"] = x[c] * adj
    return x


# ---------------------------------------------------------------- costs (fractions of traded value, today's rates)
def stock_cost(value, buy, rank, slip_mult=1.0, scrips=0, stt=0.001):
    """Rs cost of a delivery trade. rank = liquidity rank (1-100: 10 bps, 101-200: 15, 201+: 30)."""
    slip = np.where(np.asarray(rank) <= 100, 10e-4, np.where(np.asarray(rank) <= 200, 15e-4, 30e-4)) * slip_mult
    fees = 0.0000307 + 0.000001
    return value * (stt + fees * 1.18 + slip + (0.00015 if buy else 0.0)) + (0 if buy else 15.34 * scrips)


def etf_cost(value, buy, slip_mult=1.0, equity=True):
    return value * (0.0000317 * 1.18 + 7e-4 * slip_mult + (0.00015 if buy else (0.00001 if equity else 0.0))) + (0 if buy else 15.34)


def fut_cost(value, buy, slip_mult=1.0, stock=False, orders=1, stt=0.0005):
    slip = (4e-4 if stock else 1e-4) * slip_mult
    return value * ((0.0000173 + 0.000001) * 1.18 + slip + (0.00002 if buy else stt)) + 23.6 * orders


def opt_cost(premium, units, buy, slip_mult=1.0, orders=1, stt=0.0015):
    """premium = points per unit; units = quantity."""
    v = premium * units
    return v * (0.0003503 * 1.18 + 0.000001 + (0.00003 if buy else stt)) + max(1.0, 0.01 * premium) * slip_mult * units + 23.6 * orders


# ---------------------------------------------------------------- results
def save(trial, ret, mode="base", **extra):
    """Daily NET return of the whole Rs 1 crore book, cash interest included. extra: aligned Series (exposure, turnover, margin...)."""
    d = pd.DataFrame({"ret": ret})
    d = d[START:]
    d["cash"] = cash_returns(d.index)
    for k, v in extra.items():
        d[k] = v
    p = OUT / ("nav_final" if FINAL else "nav_dev")
    p.mkdir(parents=True, exist_ok=True)
    d.to_parquet(p / f"{trial}__{mode}.parquet")
    return d


def monthly_excess(d):
    g = d.groupby(d.index.to_period("M"))
    return g.ret.apply(lambda x: (1 + x).prod() - 1) - g.cash.apply(lambda x: (1 + x).prod() - 1)


def maxdd(ret):
    n = (1 + ret).cumprod()
    return float((n / np.maximum(n.cummax(), 1.0) - 1).min())


def metrics(d, period="all"):
    a, b = PERIODS[period]
    d = d[a:b]
    if len(d) < 200:
        return {}
    yrs = (d.index[-1] - d.index[0]).days / 365.25
    cagr, cc = (1 + d.ret).prod() ** (1 / yrs) - 1, (1 + d.cash).prod() ** (1 / yrs) - 1
    m = monthly_excess(d)
    dd = maxdd(d.ret)
    return {"cagr": cagr, "cash": cc, "excess": cagr - cc, "vol": m.std() * 12 ** .5, "sharpe": m.mean() / m.std() * 12 ** .5 if m.std() else np.nan,
            "t": m.mean() / m.std() * len(m) ** .5 if m.std() else np.nan, "maxdd": dd, "calmar": (cagr - cc) / -dd if dd else np.nan,
            "worst_month": m.min(), "months": len(m)}
