"""Terms for listed companies that disappeared: share swaps and cash exits (Fable pre-final ruling 3). Both engines import this file.

Checked on the web on 2026-12-26: IWEL 632 for 10 after the bonus, GSPL 10 for 13, CIGNITITEC 1 for 1 (after Coforge's split), JBCHEPHARM 51 for 100.
The other ratios are from public scheme terms as remembered; every swap must also pass a 30% price-parity check or it is refused.
"""
MERGED = [("SATYAMCOMP", "TECHM", 2 / 17), ("STER", "SSLT", 3 / 5), ("RANBAXY", "SUNPHARMA", 0.8), ("INGVYSYABK", "KOTAKBANK", 0.725),
          ("CMC", "TCS", 79 / 100), ("CAIRN", "VEDL", 1.0, 40.0), ("ABIRLANUVO", "GRASIM", 1.5), ("BHARATFIN", "INDUSINDBK", 0.639),
          ("GRUH", "BANDHANBNK", 0.568), ("CAPF", "IDFCFIRSTB", 13.9), ("MONSANTO", "BAYERCROP", 2 / 3), ("MINDTREE", "LTIM", 0.73),
          ("GSKCONS", "HINDUNILVR", 4.39), ("SBBJ", "SBIN", 2.8), ("SBT", "SBIN", 2.2), ("DENABANK", "BANKBARODA", 0.11),
          ("VIJAYABANK", "BANKBARODA", 0.402), ("CORPBANK", "UNIONBANK", 0.33), ("ANDHRABANK", "UNIONBANK", 0.325), ("ALBK", "INDIANB", 0.115),
          ("SYNDIBANK", "CANBK", 0.158), ("ORIENTBANK", "PNB", 1.15), ("SHASUNPHAR", "STAR", 5 / 16), ("WYETH", "PFIZER", 0.7),
          ("JSWISPAT", "JSWSTEEL", 1 / 72), ("TATASTLBSL", "TATASTEEL", 1 / 15), ("SHRIRAMCIT", "SHRIRAMFIN", 1.55), ("ADVANTA", "UPL", 1.0, 30.0),
          ("KALINDEE", "TEXRAIL", 1.0), ("GEOMETRIC", "HCLTECH", 10 / 43, 68.0), ("INDIABULLS", "IBULHSGFIN", 1.0), ("DALMIABHA", "DALBHARAT", 2.0),
          ("DISHMAN", "DCAL", 1.0), ("GUJRATGAS", "GUJGASLTD", 1.0),
          # after the holdout date, untested here by design
          ("HDFC", "HDFCBANK", 1.68), ("IDFC", "IDFCFIRSTB", 1.55), ("EQUITAS", "EQUITASBNK", 2.31), ("INOXLEISUR", "PVRINOX", 0.3),
          ("UJJIVAN", "UJJIVANSFB", 11.6), ("TATASTLLP", "TATASTEEL", 6.7), ("TINPLATE", "TATASTEEL", 3.3), ("TATAMETALI", "TATASTEEL", 7.9),
          ("TATACOFFEE", "TATACONSUM", 0.3), ("ISEC", "ICICIBANK", 0.67), ("TV18BRDCST", "NETWORK18", 1.72), ("JSWISPL", "JSWSTEEL", 1 / 22), ("PEL", "PIRAMALFIN", 1.0),
          # added before the final run from a names-only list of liquid stocks that stop trading (no return read)
          ("JSLHISAR", "JSL", 0.39), ("ISMTLTD", "KIRLFER", 0.17), ("TATAMTRDVR", "TATAMOTORS", 0.7), ("TCNSBRANDS", "ABFRL", 11 / 6),
          ("IWEL", "INOXWIND", 63.2), ("MANGCHEFER", "PARADEEP", 1.87), ("GSPL", "GUJGASLTD", 10 / 13), ("CIGNITITEC", "COFORGE", 1.0),
          ("JBCHEPHARM", "TORNTPHARM", 0.51)]


# Cash delistings: rupees per share, or None = the last traded price because the offer price could not be found.
CASH_EXIT = {
    "PATNI": 520.0,       # iGATE delisting offer, April 2012: globenewswire.com/news-release/2012/04/09/472677
    "UTVSOF": 1100.0,     # Walt Disney, February 2012: business-standard.com/article/markets/disney-to-buy-utv-scrip-at-or-below-rs-1-100-apiece-112020300009_1.html
    "HEXAWARE": 475.0,    # Baring, September 2020: business-standard.com/article/companies/baring-to-take-hexaware-private-accepts-exit-price-of-rs-475-per-share-120092301090_1.html
    "ESSAROIL": 262.80,   # Oil Bidco, December 2015 (the later top-up is ignored): business-standard.com/article/companies/essar-oil-completes-largest-delisting-115123000303_1.html
    "ALFALAVAL": 4000.0,  # April 2012: business-standard.com/article/companies/alfa-laval-becomes-latest-mnc-to-delist-from-indian-bourses-112041100161_1.html
    "RELMEDIA": 61.0,     # Reliance MediaWorks: indiantelevision.com/?p=127515
    "NIRMA": None,        # promoter delisting; offer price not confirmed
}
# No documented cash terms, so the half-price rule stays: UPERGANGES and NAGARFERT (share schemes with successors we cannot price), DHANI.
