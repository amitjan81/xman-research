"""Audit sheet: 50 random confirmed spikes as small multiples (1-minute bars, -15..+15 around onset).

Each panel: stock mid, stock 1-minute VWAP and near-month future mid, all in bps from their own
value at the end of bar start_mod; the spike window is shaded. Writes out/audit.html (+ PNGs
if google-chrome is available).
"""

from __future__ import annotations

import html
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).parent / "out"
DATA = Path("/home/qa/data")
N, SEED, PRE, POST = 50, 0, 15, 15
COLORS = {"mid": "#257de0", "vwap": "#f47230", "fut": "#00b894"}
W_, H_, PAD = 300, 168, 34


def series() -> tuple[pd.DataFrame, pd.DataFrame]:
    b = pd.read_parquet(OUT / "bars_1m.parquet").set_index(["token", "day", "mod"]).sort_index()
    u = pd.read_csv(DATA / "2026-12-07" / "universe.csv")
    fut = u[u.role == "FUT1"].set_index("underlying")["instrument_token"]
    e = pd.read_csv(OUT / "spikes.csv").sample(N, random_state=SEED).sort_values(["day", "onset_mod"])
    e["fut_token"] = e.symbol.map(fut)
    return b, e


def panel(b: pd.DataFrame, ev: pd.Series, i: int) -> str:
    mods = np.arange(ev.onset_mod - PRE, ev.onset_mod + POST + 1)

    def get(tok, col):
        try:
            s = b.loc[(tok, ev.day), col]
        except KeyError:
            return pd.Series(np.nan, index=mods)
        return s.reindex(range(mods[0] - 1, mods[-1] + 1)).ffill()

    mid = get(ev.token, "mid")
    cv, ct = get(ev.token, "cum_vol"), get(ev.token, "cum_turn")
    dv = cv.diff()
    vwap = (ct.diff() / dv.where(dv > 0))
    fm = get(ev.fut_token, "mid")
    base = lambda s: (np.log(s / s.loc[ev.start_mod]) * 1e4).reindex(mods)  # noqa: E731
    lines = {"mid": base(mid), "vwap": (np.log(vwap / mid.loc[ev.start_mod]) * 1e4).reindex(mods),
             "fut": base(fm)}
    allv = pd.concat(lines.values()).dropna()
    lo, hi = min(allv.min(), -10), max(allv.max(), 10)
    span = hi - lo
    lo, hi = lo - 0.08 * span, hi + 0.08 * span
    x = lambda m: PAD + (m - mods[0]) / (mods[-1] - mods[0]) * (W_ - PAD - 8)  # noqa: E731
    y = lambda v: 22 + (hi - v) / (hi - lo) * (H_ - 22 - 18)  # noqa: E731
    parts = [f'<svg width="{W_}" height="{H_}" role="img"><rect width="{W_}" height="{H_}" fill="#fff"/>']
    parts.append(f'<rect x="{x(ev.start_mod):.1f}" y="22" width="{x(ev.onset_mod) - x(ev.start_mod):.1f}" '
                 f'height="{H_ - 40}" fill="#257de0" opacity="0.10"/>')
    for v in (0,):
        parts.append(f'<line x1="{PAD}" x2="{W_ - 8}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#ccc" stroke-width="1"/>')
    for v in (lo + 0.08 * span / 1.16, hi - 0.08 * span / 1.16):
        parts.append(f'<text x="{PAD - 4}" y="{y(v) + 3:.1f}" font-size="9" text-anchor="end" fill="#666">{v:.0f}</text>')
    for m, lab in ((mods[0], f"-{PRE}m"), (ev.onset_mod, "onset"), (mods[-1], f"+{POST}m")):
        parts.append(f'<text x="{x(m):.1f}" y="{H_ - 5}" font-size="9" text-anchor="middle" fill="#666">{lab}</text>')
    for k in ("fut", "vwap", "mid"):
        s = lines[k].dropna()
        if len(s) < 2:
            continue
        pts = " ".join(f"{x(m):.1f},{y(v):.1f}" for m, v in s.items())
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{COLORS[k]}" stroke-width="{2 if k == "mid" else 1.5}"'
                     f'{" stroke-dasharray=\"4 3\"" if k == "vwap" else ""}/>')
    title = (f"#{i} {ev.symbol} {ev.day[5:]} {ev.onset} W{ev.W} {ev.r_bps:+.0f}bps L={ev.L:.1f} "
             f"{'S' if ev.persistence == 'sustained' else 'T'}")
    parts.append(f'<text x="6" y="14" font-size="11" fill="#111">{html.escape(title)}</text></svg>')
    return "".join(parts)


def main() -> None:
    b, e = series()
    e.to_csv(OUT / "audit_sample.csv", index=False)
    panels = [panel(b, ev, i + 1) for i, (_, ev) in enumerate(e.iterrows())]
    legend = " ".join(f'<span style="color:#333"><b style="color:{c}">&#9644;</b> {n}</span>'
                      for n, c in (("stock mid", COLORS["mid"]), ("stock 1m VWAP (dashed)", COLORS["vwap"]),
                                   ("near-month future mid", COLORS["fut"])))
    head = ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>Spike audit</title><style>'
            'body{font-family:system-ui,sans-serif;margin:12px;background:#fff}'
            '.g{display:grid;grid-template-columns:repeat(5,300px);gap:4px}</style></head><body>'
            f'<div style="font-size:13px;margin-bottom:8px">50 random confirmed spikes. bps from each '
            f'series\' value at move start; shaded = spike window. S/T = sustained/transient. {legend}</div>')
    for part, chunk in (("all", panels), ("a", panels[:25]), ("b", panels[25:])):
        f = OUT / f"audit_{part}.html"
        f.write_text(head + '<div class="g">' + "".join(chunk) + "</div></body></html>")
        if part != "all":
            subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox",
                            "--hide-scrollbars", f"--screenshot={OUT / f'audit_{part}.png'}",
                            "--window-size=1560,1100", f.as_uri()], capture_output=True, timeout=60)
    print("wrote", OUT / "audit_all.html")


if __name__ == "__main__":
    main()
