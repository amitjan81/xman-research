# Price spikes — step 1: identification

Data: `/home/qa/data/2026-12-07 … 2026-12-11` tick capture, 218 SPOT stocks + NIFTY 50.

Run: `python3 bars.py && python3 detect.py` (≈15 s). Output: `out/spikes.csv` (one row per episode).

## Spike criteria (agreed with owner 2026-12-14)

- Price: bid-ask **mid** (last valid quote per 1-minute bar, exchange time).
- Score `L = r_W / σ_W`, W ∈ {1, 5} min. `σ` = trailing-60-bar bipower vol (Lee–Mykland 2008),
  measured strictly before the window, × intraday-periodicity factor per 5-min bucket
  (Boudt–Croux–Laurent 2011), pooled over all stocks and days.
- Spike: `|L| ≥ 4` **and** `|r| ≥ 25 bps`.
- Clean: spread at window start and end ≤ 3× stock-day median; ≥ 3 valid quotes in the start
  and end bars (drops one-sided books, e.g. a PATANJALI circuit freeze on 12-11); window
  inside 09:20–15:25.
- **VWAP confirmation**: window VWAP vs the preceding window's VWAP moves the same way by
  ≥ 50% of the mid move. VWAP = Σ(Δvolume × ltp) — `atp` is rounded to 2 dp, so
  `atp × volume` carries up to tens of bps of error on a 1-minute VWAP.
- Episodes: crossings on a stock < 10 min apart merge; onset = first crossing.
- Labels: up/down; idiosyncratic if `|(r − β·r_NIFTY)/σ| ≥ 4` else market;
  sustained if ≥ 50% of the move remains 10 bars after onset else transient.

Labelling-only look-ahead (fine for a label, never usable as a predictor): periodicity
factor and β use all 5 days; the first ~20 bars of 12-07 use that stock-day's own scale.

## Result

| | |
|---|---|
| Episodes | 2,478 across 217 of 218 stocks (~2 per stock-day) |
| Per day | 496 / 457 / 504 / 482 / 539 (12-08 has no session before 09:42) |
| Window | 1-min 1,796 · 5-min 682 |
| Direction | up 1,498 · down 980 |
| Scope | idiosyncratic 2,137 · market 341 |
| Persistence | sustained 1,920 · transient 546 · n/a 12 |
| Size \|r\| | p10 27 · p50 35 · p90 58 · p99 109 bps |
| Funnel 1-min | \|L\|≥4 5,897 → floor 2,505 → clean 2,449 → VWAP 2,101 |
| Funnel 5-min | \|L\|≥4 5,032 → floor 4,501 → clean 4,382 → VWAP 3,482 |

Calibration: 1-minute `L` is fat-tailed — 1.5% of bars reach `|L| ≥ 4` (Gaussian: 0.006%),
median `|L|` 0.51 (Gaussian 0.67). The 25 bps floor and VWAP check do most of the filtering.
