"""Clean daily panels from NSE bhavcopies. Output in datasets/nse_reference/panel/:

  eq.parquet    date, id (ISIN[:9]), symbol, series, isin, o, h, l, c, vol, value, f (price factor), div, ret (total), ret_px (price only)
  fut.parquet   date, symbol, kind (IDX/STK), expiry, o, h, l, c, settle, contracts, oi
  nopt.parquet  NIFTY index options: date, expiry, strike, cp, o, h, l, c, settle, contracts, oi
  actions.parquet / flags.csv / coverage.csv

f_t = multiplier taking the previous close to the ex-date basis (1:1 bonus -> 0.5). ret_t = (c_t + div_t) / (c_prev * f_t) - 1.
"""
import pathlib
import re
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

D = pathlib.Path("/home/qa/runtime/data/backtest/datasets")
RAW, REF = D / "nse_bhavcopy", D / "nse_reference"
OUT = REF / "panel"
SERIES = {"EQ", "BE", "BZ"}
# splits missing from the feed whose ISIN did not change in the files; each checked against the overnight price ratio
MANUAL = [("KRBL", "2010-02-10", 0.1), ("STRTECH", "2010-03-09", 0.2), ("ENGINERSIN", "2010-05-06", 1 / 6), ("TATATEA", "2010-06-30", 0.1),
          ("ICIL", "2016-11-11", 0.2), ("KARURVYSYA", "2016-11-17", 0.2), ("ALANKIT", "2016-12-15", 0.5), ("JSWSTEEL", "2017-01-04", 0.1)]


def read(f):
    z = zipfile.ZipFile(f)
    d = pd.read_csv(z.open(z.namelist()[0]), low_memory=False)
    d.columns = [str(c).strip() for c in d.columns]
    return d


def cm(f):
    d, day = read(f), pd.Timestamp(f.stem)
    if "TckrSymb" in d:
        x = d[["TckrSymb", "SctySrs", "ISIN", "OpnPric", "HghPric", "LwPric", "ClsPric", "TtlTradgVol", "TtlTrfVal"]].copy()
    else:
        if "ISIN" not in d:
            d["ISIN"] = None
        x = d[["SYMBOL", "SERIES", "ISIN", "OPEN", "HIGH", "LOW", "CLOSE", "TOTTRDQTY", "TOTTRDVAL"]].copy()
    x.columns = ["symbol", "series", "isin", "o", "h", "l", "c", "vol", "value"]
    x["series"] = x.series.astype(str).str.strip()
    x["symbol"] = x.symbol.astype(str).str.strip()
    x = x[x.series.isin(SERIES)]
    x.insert(0, "date", day)
    return x


def fo(f):
    d, day = read(f), pd.Timestamp(f.stem)
    if "TckrSymb" in d:
        d = d.rename(columns={"TckrSymb": "symbol", "FinInstrmTp": "inst", "XpryDt": "expiry", "StrkPric": "strike", "OptnTp": "cp", "OpnPric": "o",
                              "HghPric": "h", "LwPric": "l", "ClsPric": "c", "SttlmPric": "settle", "OpnIntrst": "oi"})
        d["contracts"] = d.TtlTradgVol / d.NewBrdLotQty.replace(0, np.nan)
        d["inst"] = d.inst.map({"IDF": "FUTIDX", "STF": "FUTSTK", "IDO": "OPTIDX", "STO": "OPTSTK"})
        d["expiry"] = pd.to_datetime(d.expiry)
    else:
        d = d.rename(columns={"SYMBOL": "symbol", "INSTRUMENT": "inst", "EXPIRY_DT": "expiry", "STRIKE_PR": "strike", "OPTION_TYP": "cp", "OPEN": "o", "HIGH": "h",
                              "LOW": "l", "CLOSE": "c", "SETTLE_PR": "settle", "OPEN_INT": "oi", "CONTRACTS": "contracts"})
        d["expiry"] = pd.to_datetime(d.expiry, format="mixed", dayfirst=True)
    d["inst"], d["symbol"] = d.inst.astype(str).str.strip(), d.symbol.astype(str).str.strip()
    d.insert(0, "date", day)
    base = ["date", "symbol", "expiry", "o", "h", "l", "c", "settle", "contracts", "oi"]
    fut = d[d.inst.str.startswith("FUT")][["inst", *base]].copy()
    fut["kind"] = fut.pop("inst").str[3:]
    opt = d[(d.inst == "OPTIDX") & (d.symbol == "NIFTY")][["date", "expiry", "strike", "cp", "o", "h", "l", "c", "settle", "contracts", "oi"]].copy()
    opt["cp"] = opt.cp.astype(str).str.strip().str[0]
    return fut, opt, {"date": day, "rows": len(d), "fut_symbols": fut.symbol.nunique(), "stk_fut": fut[fut.kind == "STK"].symbol.nunique(), "nifty_opts": len(opt)}


NUM = r"(\d+(?:\.\d+)?)"


def parse_action(subject, face):
    """-> (price factor, cash dividend, rights (new, held, premium+face), kind). Several actions in one line all count."""
    s = " ".join(str(subject).lower().replace("rs.", "rs ").replace("re.", "re ").replace("/-", " ").split())
    f, div, rights, kinds = 1.0, 0.0, None, []
    m = re.search(rf"bonus\D*?{NUM}\s*:\s*{NUM}", s)
    if m and not re.search(r"\bdeb|preference|ncrps|ncd", s):
        a, b = float(m[1]), float(m[2])
        f *= b / (a + b)
        kinds.append("bonus")
    if re.search(r"split|sub-?division|consolidation", s):
        t = s[re.search(r"split|sub-?division|consolidation", s).start():]
        m = re.search(rf"{NUM}.*?to\D*?{NUM}", t)
        if m and float(m[1]) > 0:
            f *= float(m[2]) / float(m[1])
            kinds.append("split")
        else:
            kinds.append("split?")
    m = re.search(rf"rights?\D*?{NUM}\s*:\s*{NUM}(?:.*?prem\w*\s*(?:of\s*)?(?:rs|re)?\s*{NUM})?", s)
    if m:
        rights = (float(m[1]), float(m[2]), float(m[3]) if m[3] else np.nan)
        kinds.append("rights")
    if "demerger" in s or "spin" in s or "scheme of arrangement" in s:
        kinds.append("demerger")
    if "dividend" in s:
        t = s[s.index("dividend"):]
        amt = [float(x) for x in re.findall(rf"(?:rs|re)\s*-?\s*{NUM}(?!\s*:)", re.split(r"split|bonus|rights|sub-?division", t)[0])]
        amt = amt or [float(x) for x in re.findall(rf"dividend\s*-?\s*{NUM}\s*(?:rs|re)?\s*per s", t)]
        pct = [float(x) for x in re.findall(rf"{NUM}\s*%", t)]
        if amt:
            div = sum(amt)
        elif pct and face == face:
            div = sum(pct) / 100 * face
        kinds.append("dividend" if div else "dividend?")
    return f, div, rights, "+".join(kinds)


def actions(eq):
    ca = pd.read_parquet(REF / "corporate_actions.parquet").dropna(subset=["ex_date"])
    ca = ca[ca.series.isin(SERIES)]
    ca["face"] = pd.to_numeric(ca.faceVal, errors="coerce")
    p = [parse_action(s, f) for s, f in zip(ca.subject, ca.face)]
    ca[["f", "div", "rights", "kind"]] = pd.DataFrame(p, index=ca.index)
    ca = ca[ca.kind != ""]
    sym_id = eq.groupby("symbol").id.agg(lambda x: x.iloc[-1]).to_dict()
    known = set(eq.id)
    ca["id"] = [i[:9] if isinstance(i, str) and i[:9] in known else sym_id.get(s) for i, s in zip(ca["isin"], ca.symbol)]
    ca = ca.dropna(subset=["id"])
    ca["id"] = ca["id"].astype(str)
    ca = ca.drop_duplicates(["id", "ex_date", "f", "div", "kind"])
    return ca


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cf, ff = sorted((RAW / "cm").glob("*/*.zip")), sorted((RAW / "fo").glob("*/*.zip"))
    with ProcessPoolExecutor(16) as ex:
        eq = pd.concat(ex.map(cm, cf, chunksize=20), ignore_index=True)
        res = list(ex.map(fo, ff, chunksize=10))
    fut = pd.concat([r[0] for r in res], ignore_index=True)
    opt = pd.concat([r[1] for r in res], ignore_index=True)
    fut.to_parquet(OUT / "fut.parquet", index=False)
    opt.to_parquet(OUT / "nopt.parquet", index=False)
    # identity: first 9 ISIN characters; files without an ISIN borrow the symbol's nearest later one
    isin = eq["isin"].where(eq["isin"].astype(str).str.match(r"^IN[E9F0-9]"))
    eq["isin"] = isin.groupby(eq.symbol).bfill().groupby(eq.symbol).ffill()
    # funds share their first 9 characters across schemes, so they keep the full ISIN
    i = eq["isin"].astype(object)
    eq["id"] = i.str[:9].where(~i.astype(str).str.startswith("INF"), i).fillna("SYM_" + eq.symbol).astype(str)
    eq = eq.sort_values(["id", "date", "value"]).drop_duplicates(["id", "date"], keep="last").reset_index(drop=True)
    ca = actions(eq)
    # snap ex-dates to the stock's next traded session, then combine same-day actions
    d = eq[["id", "date", "o", "c", "isin"]].copy()
    d["prev"], d["prev_date"] = d.groupby("id").c.shift(1), d.groupby("id").date.shift(1)
    ca["ex_date"], d["date"] = ca.ex_date.astype("datetime64[ns]"), d.date.astype("datetime64[ns]")
    d["id"], ca["id"] = d["id"].astype(object), ca["id"].astype(object)
    ca = pd.merge_asof(ca.sort_values("ex_date"), d.rename(columns={"date": "xd"}).sort_values("xd"), left_on="ex_date", right_on="xd", by="id",
                       direction="forward", tolerance=pd.Timedelta(days=30), suffixes=("", "_eq")).dropna(subset=["xd", "prev"])
    r = ca.rights.notna()
    a, b, prem = (np.array([x[k] for x in ca.rights[r]]) for k in range(3))
    cost = np.where(np.isnan(prem), np.nan, prem + ca.face[r].fillna(0).to_numpy())
    prev = ca.prev[r].to_numpy()
    terp = (b * prev + a * np.minimum(cost, prev)) / (a + b) / prev
    ca.loc[r, "f"] = ca.f[r].to_numpy() * np.where(np.isnan(terp), 1.0, terp)
    g = ca.groupby(["id", "xd"]).agg(f=("f", "prod"), div=("div", "sum"), kind=("kind", lambda x: "+".join(sorted(set(x)))), subject=("subject", " | ".join),
                                      prev=("prev", "first"), o=("o", "first"), c=("c", "first")).reset_index()
    # an ISIN change on a clean 2/5/10-type price ratio with no feed entry is an unrecorded split or consolidation
    d["pi"] = d.groupby("id")["isin"].shift(1)
    u = d[(d["isin"] != d.pi) & d.pi.notna() & ((d.date - d.prev_date).dt.days <= 30)].copy()
    u["obs"] = u.o / u.prev
    fr = np.array([0.1, 0.2, 0.25, 0.5, 2, 5, 10.0])
    u["f"] = fr[np.abs(np.log(u.obs.to_numpy()[:, None] / fr)).argmin(axis=1)]
    u = u[(np.log(u.obs / u.f).abs() < 0.10)].merge(g[["id", "xd"]].assign(x=1), left_on=["id", "date"], right_on=["id", "xd"], how="left")
    u = u[u.x.isna()]
    g = pd.concat([g, pd.DataFrame({"id": u.id, "xd": u.date, "f": u.f, "div": 0.0, "kind": "split(isin)", "subject": "ISIN change", "prev": u.prev,
                                    "o": u.o, "c": u.c})], ignore_index=True)
    m = pd.DataFrame(MANUAL, columns=["symbol", "date", "f"]).assign(date=lambda x: pd.to_datetime(x.date))
    m = m.merge(eq[["symbol", "date", "id"]], on=["symbol", "date"]).merge(d[["id", "date", "o", "c", "prev"]], on=["id", "date"])
    old = g.merge(m[["id", "date"]].rename(columns={"date": "xd"}), on=["id", "xd"], how="left", indicator=True)._merge.eq("both").to_numpy()
    g = pd.concat([g[~old], pd.DataFrame({"id": m.id, "xd": m.date, "f": m.f, "div": 0.0, "kind": "split(manual)", "subject": "manual", "prev": m.prev,
                                          "o": m.o, "c": m.c})], ignore_index=True)
    fake = g.kind.str.contains("bonus|split") & (g.f < 0.7) & ((g.o / g.prev - 1).abs() < 0.12) & (g["div"] < 0.05 * g.prev)
    g.loc[fake, "kind"] += "+NOTSEEN"                                         # feed entry the price does not show
    g.loc[fake, "f"] = 1.0
    dm = g.kind.str.contains("demerger") & (g.o < 0.98 * g.prev * g.f)      # spun-off value: neutral overnight
    base = g.o.where((g.c / g.o - 1).abs() < 0.35, g.c)                       # a few demerger opens are bad prints
    g.loc[dm, "f"] = (base / g.prev)[dm]
    y = g["div"] / g.prev                                                     # a big dividend must show in the price, else a parse error
    big = (y > 0.10) & (((g.o / g.prev + y) / g.f - 1).abs() > 0.6 * y)
    g.loc[big, "kind"] += "+BIGDIV"
    g.loc[big, "div"] = 0.0
    g["obs"] = g.o / g.prev
    g["gap_vs_factor"] = (g.obs + g["div"] / g.prev) / g.f - 1
    g.to_parquet(OUT / "actions.parquet", index=False)
    eq = eq.merge(g[["id", "xd", "f", "div"]].rename(columns={"xd": "date"}), on=["id", "date"], how="left")
    eq["f"], eq["div"] = eq.f.fillna(1.0), eq["div"].fillna(0.0)
    prev = eq.groupby("id").c.shift(1)
    prev = prev.where((eq.date - eq.groupby("id").date.shift(1)).dt.days <= 45)  # relisted after a long gap = a new stock
    eq["ret_px"], eq["ret"] = eq.c / (prev * eq.f) - 1, (eq.c + eq["div"]) / (prev * eq.f) - 1
    eq["fund"] = eq["isin"].astype(str).str.startswith("INF")
    eq["gap_days"] = (eq.date - eq.groupby("id").date.shift(1)).dt.days
    eq.to_parquet(OUT / "eq.parquet", index=False)
    med = eq.groupby("id").value.transform(lambda v: v.rolling(126, min_periods=20).median())
    fl = eq[(eq.ret_px.abs() > 0.40) & (med > 2e7) & ~eq.fund]
    fl[["date", "symbol", "id", "series", "o", "c", "f", "div", "ret_px", "gap_days", "value"]].to_csv(OUT / "flags.csv", index=False)
    # coverage (B4)
    nd = pd.read_parquet(REF / "nifty.parquet").index
    trad = pd.DataFrame({"trading_days": pd.Series(1, index=nd).groupby(nd.year).size()})
    for k in ("cm", "fo"):
        dd = pd.DatetimeIndex([pd.Timestamp(f.stem) for f in (cf if k == "cm" else ff)])
        trad[f"{k}_files"] = pd.Series(1, index=dd).groupby(dd.year).size()
        trad[f"{k}_missing"] = pd.Series({y: len(set(nd[nd.year == y]) - set(dd)) for y in trad.index})
    e = eq[(eq.series == "EQ") & ~eq.fund]
    trad["eq_names_per_day"] = e.groupby("date").size().groupby(lambda x: x.year).median()
    cov = pd.DataFrame([r[2] for r in res]).set_index("date")
    trad["stk_fut_per_day"] = cov.stk_fut.groupby(cov.index.year).median()
    trad["nifty_opts_per_day"] = cov.nifty_opts.groupby(cov.index.year).median()
    for k in ("bonus", "split", "rights", "demerger", "dividend"):
        trad[k] = g[g.kind.str.contains(k)].groupby(g.xd.dt.year).size()
    trad.to_csv(OUT / "coverage.csv")
    print(trad.to_string())
    miss = {k: sorted(set(nd[nd >= "2010-01-01"].astype(str)) - {f.stem for f in fs})[:15] for k, fs in (("cm", cf), ("fo", ff))}
    print("missing on trading days:", miss)
    q = g[g.kind.str.contains("bonus|split") & ~g.kind.str.contains(r"\?")]
    print("bonus/split events", len(q), "| gap vs factor beyond 25%:", int((q.gap_vs_factor.abs() > .25).sum()), "| unparsed splits", int(g.kind.str.contains(r"split\?").sum()),
          "| unparsed dividends", int(g.kind.str.contains(r"dividend\?").sum()), "| big dividends dropped", int(big.sum()))
    print("liquid >40% moves unexplained:", len(fl))
    print("rows eq", len(eq), "fut", len(fut), "opt", len(opt), "ids", eq.id.nunique())


if __name__ == "__main__":
    main()
