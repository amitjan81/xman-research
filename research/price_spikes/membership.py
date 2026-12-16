"""Point-in-time NSE F&O membership (monthly, 2016-01 -> 2026-08; later months carry 2026-08 forward).

is_member(symbol, day) -> bool. Old tickers are mapped to today's (renames/demergers).
"""

import json
from functools import lru_cache

MEMBERSHIP = "/home/qa/runtime/data/backtest/datasets/nse_fo_membership/membership.json"
ALIASES = {  # today's ticker -> earlier tickers of the same listed entity
    "SHRIRAMFIN": ["SRTRANSFIN"], "ETERNAL": ["ZOMATO"], "ZYDUSLIFE": ["CADILAHC"], "UNITDSPR": ["MCDOWELL-N"],
    "TATACONSUM": ["TATAGLOBAL"], "PVRINOX": ["PVR"], "MOTHERSON": ["MOTHERSUMI"], "INDUSTOWER": ["INFRATEL"],
    "LTF": ["L&TFH"], "IDFCFIRSTB": ["IDFCBANK"], "COFORGE": ["NIITTECH"], "DALBHARAT": ["DALMIABHA"],
    "GMRAIRPORT": ["GMRINFRA"], "SAMMAANCAP": ["IBULHSGFIN"], "ARE&M": ["AMARAJABAT"], "LTIM": ["LTI"],
    "KPITTECH": ["KPIT"], "ABREL": ["CENTURYTEX"],
}


@lru_cache(maxsize=1)
def _table():
    m = json.load(open(MEMBERSHIP))
    months = {k: set(v[1]) for k, v in m.items()}
    return months, max(months)


def is_member(symbol: str, day: str) -> bool:
    months, last = _table()
    names = months.get(day[:7]) or months[last]
    return symbol in names or any(a in names for a in ALIASES.get(symbol, []))
