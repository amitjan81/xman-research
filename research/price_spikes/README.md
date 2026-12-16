# Price spikes — step 1: identification

> **v2 (current, 2026-12-14)** — high-confidence spikes on a liquid universe. Method and every
> threshold are in the `detect.py` docstring. Run: `python3 bars.py && python3 detect.py &&
> python3 audit.py`.
>
> - Universe: 98 stocks — top 100 by median daily traded value (cut-off ₹196 cr), every day
>   ≥ ₹50 cr, tick ≤ 2 bps, median spread ≤ 5 bps (drops IDEA, FORCEMOT). `out/universe.csv`.
> - k = 5 (Lee–Mykland 1% family-wise critical is 4.35 in these units), floor
>   max(25 bps, 10× spread, 5 ticks), plus checks: quotes, book (spread/depth), path efficiency
>   (W=5), VWAP, LTP, volume ≥ 2× normal, near-month future same direction ≥ 50%.
> - Result: 644 candidate episodes → **460 confirmed** in 91 stocks (~1 per stock-day);
>   |r| median 40 bps, median |L| 6.4; 81% sustained; 5 of 460 mostly explained by NIFTY.
> - Audit: 50 random confirmed spikes charted (`out/audit_all.html`, `audit_a/b.png`):
>   47 clear moves confirmed by VWAP and the future; 3 borderline (#2 LICI, #13 POLYCAB,
>   #43 MCX: real moves, but of a size those stocks were already making in the window).
>
> The v1 sections below describe the earlier loose run (218 stocks, k = 4) and are kept for
> the record.

Data: `/home/qa/data/2026-12-07 … 2026-12-11` tick capture, 218 SPOT stocks + NIFTY 50.

Run: `python3 bars.py && python3 detect.py` (≈15 s). Output: `out/spikes.csv` (one row per episode).

## Spike criteria (agreed with owner 2026-12-14)

- Price: bid-ask **mid** (last valid quote per 1-minute bar, exchange time).
- Score `L = r_W / σ_W`, W ∈ {1, 5} min. `σ` = trailing-60-bar bipower vol (Lee–Mykland 2008),
  measured strictly before the window, × intraday-periodicity factor per 5-min bucket
  (Boudt–Croux–Laurent 2011), pooled over all stocks and days.
- Spike: `|L| ≥ 4` **and** `|r| ≥ 25 bps`.
- Clean: spread at window start and end ≤ 3× stock-day median; ≥ 3 valid quotes in the start
  and end bars (drops one-sided books, e.g. a PATANJALI circuit freeze on 12-11). Window runs
  from ~09:20:00 (start bar 09:19) to ~15:25:00 (end bar 15:24).
- **VWAP confirmation**: window VWAP vs the preceding window's VWAP moves the same way by
  ≥ 50% of the mid move. VWAP = Σ(Δvolume × ltp) / ΣΔvolume, pricing each snapshot's volume
  increment at that snapshot's ltp (median 41 snapshots per stock-minute). `atp × volume` is
  not used: `atp` is rounded to 2 dp, an error of tens of bps on a 1-minute VWAP.

## Episodes and timing

- Built from **every** crossing past `|L| ≥ 4` and the floor, same stock, **same sign**, < 10
  bars apart. Kept if any crossing passes clean + VWAP. A spike and its reversal are two
  episodes (`reverses_prev` flags the second).
- `onset_mod` = end bar of the first crossing window; `first_confirmed_mod` = first confirmed
  crossing (later than onset in 236 episodes). A same-minute W=1 and W=5 crossing onsets as W=1.
- **Timing for step 2:** the move starts after the close of bar `start_mod` (= onset − W;
  `move_start` is its first minute) and is observable at `known_mod` (= onset + 1, hh:mm:00).
  **Predictors may use data only up to the end of bar `start_mod`.**

## Labels

- `direction` up/down.
- `scope` (agreed rule): idiosyncratic if `|(r − β·r_NIFTY)/σ| ≥ 4`, else market. It flips
  borderline spikes (L ≈ 4.1) to "market" on any small NIFTY move, so also given:
  `market_share` = β·r_NIFTY / r and `scope_share` = market if that share ≥ 50%.
  β is on non-overlapping 5-minute returns (1-minute index vs stock mids attenuate it).
- `n_cluster`: other stocks with a confirmed onset within ±1 min (baseline median 4).
- `persistence`: sustained if ≥ 50% of the move (measured from `start_mod`) remains 10 bars
  after onset, else transient. The horizon from the move's start is therefore 11 bars for W=1
  and 15 for W=5. Onsets after 15:19 have no t+10 bar → `n/a`.

## Look-ahead (labels only — never usable as step-2 predictors)

Periodicity factor `f`, β, the stock-day scale `s_sd`, the stock-day median spread used by the
clean filter, `retained`/`persistence`, and the 12-07 opening-hour fallback scale
(first day's bars before 20 bipower products exist) all use data after the spike.

Other notes: the 60-bar trailing window counts bars, so 12-08's 27 empty opening bars and
forward-filled no-quote minutes (zero returns, ~1.2% of bars) slightly lower σ for thin names.

## Result

| | |
|---|---|
| Episodes | 2,608 across 217 of 218 stocks (~2.4 per stock-day) |
| Per day | 512 / 483 / 536 / 511 / 566 (12-08 has no session before 09:42) |
| Window | 1-min 1,951 · 5-min 657 |
| Direction | up 1,560 · down 1,048 |
| Scope (agreed rule) | idiosyncratic 2,238 · market 370 |
| Scope (market share ≥ 50%) | idiosyncratic 2,576 · market 32 |
| Cross-stock cluster | 163 episodes with ≥ 10 others within ±1 min (82% same direction) |
| Persistence | sustained 2,028 · transient 570 · n/a 10 |
| Reversal of a prior spike | 109 |
| Size \|r\| | p10 26 · p50 35 · p90 58 · p99 107 bps |
| Funnel 1-min | \|L\|≥4 5,909 → floor 2,517 → clean 2,460 → VWAP 2,110 |
| Funnel 5-min | \|L\|≥4 5,045 → floor 4,514 → clean 4,394 → VWAP 3,482 |

Calibration: 1-minute `L` is fat-tailed — 1.5% of bars reach `|L| ≥ 4` (Gaussian: 0.006%),
sd(L) 1.28, median `|L|` 0.51 (Gaussian 0.67). For W=1 the 25 bps floor does most of the
filtering; for W=5 the floor removes ~10% and the VWAP check ~20%.
