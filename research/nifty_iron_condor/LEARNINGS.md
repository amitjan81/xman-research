# NIFTY weekly iron condor — backtest (owner request 2026-12-17)

## Rules (owner-specified; written before any result)
- **Data (owner: use ranjab's option data):** `/home/ranjab/niftyoption/data/`
  - `kaggle_2020_2024/nifty_options` (minute OHLC, full chain) for expiries ≤ 2024-10-31;
  - `corrected/expiry_date=*` (minute ltp, full chain) for later expiries, to 2026-03-24.
  - `dhanData/` (to Dec 2026) holds only ATM ± 10 strikes (±500 pts): cannot price the 700-pt wing → not used.
- **Cycle:** weekly. Open on the first trading day after each weekly expiry, trade the next weekly expiry.
- **Entry:** 09:20 minute close. ATM = NIFTY spot at 09:20 rounded to 50.
  Sell ATM+300 CE and ATM−300 PE; buy ATM+700 CE and ATM−700 PE (400-pt wings).
- **Stop:** whole condor; exit all 4 legs at the first minute (close prices, last-known price for a
  leg with no print) where loss ≥ net credit, i.e. cost to close ≥ 2 × credit. Then flat until next cycle.
- **Otherwise** hold to expiry; settle at intrinsic on NIFTY's last minute close of expiry day.
- **Costs:** 0.5 pt slippage per leg per transaction; ₹20/order + 18% GST; STT 0.0625% (0.1% from
  2024-10-01) on sold premium, 0.125% of intrinsic on exercised ITM legs; exchange 0.05% of premium;
  converted to points at a fixed 75-unit lot. P&L reported per unit (points) and ₹ per 75-lot.
- **Report:** trades, win rate, mean, total, max drawdown, by year, return on max risk (400 − credit),
  and a dissection of every losing trade (owner's standing rule).

## Fable design review (round 1) — changes applied before results
- Settlement on NSE official close (Kite daily close), not the last minute bar.
- Entry legs priced from same-day prints in 09:15–09:20 (else ≤ 5 min after); print ages logged.
- Entry day = first FULL regular session after expiry (has 09:20 bar, ≥ 300 bars): Muhurat days skipped forward.
- Expiries from listed contracts; Tuesday switch (2025-09) handled; gap check logged.
- Stop tagged gap (09:15 bar) / stale (any leg's last trade > 5 min); sensitivities: 2-minute confirm,
  fresh-only trigger, next-minute fill, stop-exit slippage 1/2/3 pts per leg, no stop.
- Costs: exercise STT only on ITM long legs; exchange 0.035% from 2024-10-01; GST on brokerage+exchange;
  stamp on buys; no brokerage on legs settled at expiry.
- Spot = Kite 1-min for both eras (the `corrected` chain's spot is Kite already).
- Stitch check on Oct 2024 (both sources): credit within 0.7 pt, same exits, P&L within 0.5 pt.

## Result (primary, owner's rules) — 314 weekly trades, Jan 2020 – Mar 2026
- Skipped 12 cycles: 9 in Jan–Apr 2020 (700-pt wing never printed by 09:25), 2 others with a missing
  short strike, 1 data artefact (two expiries a day apart in Jun 2023).
- **Net +8.5 pts/trade (t 1.9), win 57%, total +2,681 pts (≈ ₹2.0 lakh per 75-lot over 6.2 yrs),
  max drawdown −464 pts, worst trade −218.** Credit median 60 pts; max risk ≈ 332 pts.
- By year (pts/trade): 2020 +14.4, 2021 +1.4, 2022 +13.8, 2023 +5.5, 2024 +7.0, 2025 +18.5, 2026 (Q1) −28.6.
- After the Tuesday-expiry switch (Sep 2025): −7.2/trade (30 trades).
- Exits: 189 at expiry (+61 avg), 125 stopped (−71 avg). Stops: 65 put side, 60 call side; 24 at the
  09:15 open (gap), avg −88 (1.3× credit). No stop fired on a stale leg (max leg age 5 min).
- Sensitivities (pts/trade): 2-min confirm +8.3; next-minute fill +8.1; stop-exit slippage 1/2/3 pts per
  leg +7.7 / +6.2 / +4.6; **no stop −2.3** (win 71%).

## Loss dissection (owner's rule)
- 136 losing trades: 125 stops, 11 expiry losses (all settled beyond a short strike, avg −31).
- **The stop earns its keep:** stopped trades would have averaged −98 if held vs −71 stopped; but 37%
  of them would have ended profitable (stop regret).
- **Gap risk is the tail:** 19 of 24 gap stops lost > 1.2× credit; the worst trades are overnight gaps
  or trend weeks (e.g. 2026-03-02 −218 gap-down, Apr 2025 tariff weeks, Feb 2022 war, Oct 2022).
- **Credit is the strongest descriptor:** top-quartile credit (> 91 pts) +28.6/trade, 32% stopped;
  bottom quartile (< 37) −1.1, 48% stopped. Equivalently short strike ≤ 0.9 ATM straddles away: +27.2;
  > 1.3 straddles: −1.1. A 300-pt short is far in calm weeks (tiny credit, stop only ~2× tiny) and
  near in volatile weeks. Descriptive only — candidates for a separate pre-registered test.

## Fable review round 2 — changes applied; FINAL numbers (supersede the result above)
- Stop now triggers on raw premiums (cost to close ≥ 2 × raw credit), exactly the owner's rule.
- 2023-06 Bakri Id label artefact fixed (06-29 rows relabelled to the real 06-28 expiry): +1 cycle.
- 2024-12-26 expiry: source has only one strike all week — data hole, skipped.
- Skipped cycles re-run with delayed entry (first minute all four legs traded) as a sensitivity.
- **Primary: 315 trades, +7.5 pts/trade net, t 1.6, bootstrap 95% CI −1.5 to +16.5, win 58%,
  total +2,356 pts (≈ ₹1.8 lakh per 75-lot, 6.2 yrs), max drawdown −503, worst −218. NOT proven.**
- **Including the 9 skipped early-2020 cycles (delayed entry, incl. both COVID-crash weeks):
  +6.0/trade, t 1.3** — the primary result leaves out the two worst-stress weeks (−255, −129).
- By year: 2020 +12.2, 2021 +0.3, 2022 +12.4, 2023 +4.2, 2024 +4.7, 2025 +21.1, 2026 Q1 −34.2 (12 trades).
  Post-Tuesday switch −10.6 (30 trades, t −0.65): too few trades to judge.
- **Stop vs no stop: +9.7 pts/trade better, paired t 2.15** — the stop is the one robust element.
  No stop: −2.2/trade, max drawdown −2,280.
- Stops: 121, avg −78; 22 gap stops; 35% of stopped trades would have finished profitable (held avg −103).
- **L-IC1: when credit ≥ 200 the stop cannot fire** (a 400-wide condor never costs > 400 to close):
  3 such trades (all won here), and the delayed 2020-03-27 entry lost −129 that way.
- Sensitivities: 2-min confirm +6.5; next-minute fill +6.9; stop-exit slippage 1/2/3 pts +6.7/+5.2/+3.6.
- Credit quartiles −2.9 / −2.2 / +6.7 / +28.2 — descriptive; the skipped crash weeks belong in the top
  quartile, so caveat before any minimum-credit test.
- Overlap check is thin (5 cycles, 1 stop).
- Deferred: print-sanity screen; intra-minute high/low worst-case bound.

## Capital = margin (owner, 2026-12-17)
- Margin model from ranjab's strat_engine.py: Zerodha hedged margin measured live via Kite on
  2026-12-17 — iron condor ≈ 4.65% of notional (4.36–4.88%), plus SEBI's extra 2% ELM per short leg
  on expiry day. Applied at today's rates to every trade (fixed 75-lot); capital = peak margin.
- Expiry-day margin (held to expiry, so it binds): peak ₹1.70 lakh per lot → **17.0% a year**,
  max drawdown 22% of capital. Normal-day margin only: ₹91k → 31.5% a year, drawdown 41%.
- By year (on that year's peak expiry-day margin): 2020 +43.8%, 2021 +1.0%, 2022 +39.9%,
  2023 +11.9%, 2024 +10.6%, 2025 +49.4%, 2026 Q1 −18.1%.
- Caveats: today's margin rates applied to history; 4.65% was measured on ranjab's condor, not
  verified for the 300/700 strikes.
- **Actual Zerodha margin (Kite basket-margin API, read-only, 2026-12-17, spot 25,660, lot 65):**
  ATM±300/±700 condor, NRML, hedged total **₹86,589 = 5.19% of notional** (2026-12-22 weekly);
  ₹81,403 (4.88%) for the 12-29 expiry. Unhedged sum of legs would be ₹2.03 lakh. Expiry-day ELM
  (+2% × 2 short legs) not in this quote → ≈ 9.19% of notional (≈ ₹1.53 lakh) on expiry day.
- Restated at 9.19% (binding, held into expiry): peak capital ₹1.81 lakh per 75-lot → **16.0% a year,
  max drawdown 20.9%**. At 5.19% only: ₹1.02 lakh → 28.3% a year, drawdown 37%.
- Snapshot at today's volatility; SPAN rises in stressed markets. The 9.19% is applied to all history
  (expiry-day ELM exists only from 2024-11-20). The 5.19%-only case is NOT achievable: trades are always
  held into expiry day unless stopped.
- **Range (Fable round 4):** 1 pt/trade ≈ 2.1% a year at this capital → CI −1.5 to +16.5 pts ≈ −3% to
  +35% a year; including the skipped crash weeks (+6.0) ≈ 13%. **Account capital = peak margin +
  drawdown buffer ≈ ₹1.81 + ₹0.38 = ₹2.19 lakh per 75-lot → ≈ 13% a year, max drawdown ≈ 17%.**

## 2026 loss dissection (owner request) — 12 trades, 4 wins (+447), 8 losses (−857), net −410 pts
- Context: NIFTY fell 26,013 → 22,912 (−12%) over Jan–Mar 2026; 7 of 8 stops were put side
  (2020–25: 25–67% put side).
- **Type A — whipsaw (stopped, but would have won if held; 3 losses, −193):** 01-06 (−41),
  02-17 (−83, gap stop), 02-24 (−69). Credits 32–59 pts in calm weeks (ATM straddle 220–276; shorts
  1.1–1.4 straddles away), so the 2× stop sat inside a normal 250–400-pt move.
  Holds across all years: credit < 40 → 87 trades, avg −1.3, and 50% of those stops would have won if
  held (vs 28% for credit ≥ 40).
- **Type B — trend / crash weeks (held would lose more; 5 losses, −664):** 01-13 (−45, −668 week,
  credit 30), 01-20 (−89, −525 grind, stopped 15:10 on
  expiry day), 03-02 (−218, 700-pt gap-down at Monday 09:15 = 3× credit), 03-17 (−161, −1,338 week),
  03-24 (−151, −1,256 week). Here the stop worked: held to expiry they would have lost −1,034 (saved ≈ 370).
- **Learnings (hypotheses for a pre-registered test, not tuning):** (1) a credit-multiple stop is too
  tight when credit is small — consider a minimum credit or a σ/point-based stop; (2) in a persistent
  downtrend the put side carries all the risk — consider closing/rolling only the threatened side or a
  trend filter; (3) gap stops overshoot the 1× target, often 1.5× or more (all years: 11 of 22 gap stops > 1.5×,
  4 > 2×). (2) rests on one quarter (2020–25 put-side share of stops 25–67%): any test must cover all years.
- 12 trades: descriptive only.

## Trend / crash-week defence test — PRE-REGISTRATION (owner question 2026-12-18; written before any run)
Question: is there a rule that cuts losses in trend / crash weeks without giving back more elsewhere?
- **Sample:** the same 315 primary trades (2020-01 → 2026-03), identical entry/costs/settlement.
  Sensitivity: the 9 skipped early-2020 cycles on delayed entry (they contain the COVID crash weeks).
- **Trend week (reporting label only, not tradable):** |official settle − entry spot| ≥ 300 (spot ends
  beyond a short strike). Everything else = "range week".
- **Baseline V0:** owner's rules (whole-condor stop at cost to close ≥ 2 × raw credit).
- **Variants (fixed now; one each, no parameter search):**
  - V1 side stop — manage the call and put spreads separately; close a side when its own loss
    ≥ total condor credit (same ₹ loss budget as V0); the other side runs to expiry or its own stop.
  - V2 spot stop — close the condor at the first minute close where spot reaches a short strike
    (|spot − entry spot| ≥ 300); replaces the premium stop.
  - V3 narrow wings 300/500 — max loss capped at 200 − credit; same 2× stop rule.
  - V4 wings 300/600.
  - V5 trend skip — no trade if |close(t−1) − close(t−6)| (5 sessions to the prior close) ≥ entry ATM straddle.
  - V6 trend skew — same signal; shift all four strikes 100 pts in the trend's direction
    (down-trend: sell ATM−400 PE / ATM+200 CE, buy ATM−800 / ATM+600).
  - V7 exit before expiry day — close at 15:15 on the last session before expiry if not stopped
    (no expiry-day gamma; no expiry-day ELM, so capital ≈ 5.19% of notional instead of 9.19%).
- **Metrics:** net pts/trade; paired difference vs V0 (bootstrap 95% CI, paired t); trend-week and
  range-week P&L separately; worst trade; max drawdown; **annualised return on capital**, capital =
  peak margin (variant's own, Zerodha basket margin measured via Kite, read-only) + max drawdown.
  Split 2020–2025 vs 2026 Q1 (the quarter that prompted the question).
- **Decision rule:** 7 comparisons, Holm-adjusted.
  - ADOPT: full-sample paired gain > 0 with Holm p < 0.05, AND return on capital ≥ V0.
  - PROMISING: trend-week loss reduced, full-sample paired gain ≥ 0 in both 2020–22 and 2023–26
    halves, but not significant → forward-log only.
  - REJECT: otherwise. A variant that wins only on 2026 Q1 is rejected (fitted to the trigger).

### Fable design review (round 1) — APPROVE WITH CHANGES; amendments applied before any variant result
- **Reviewer disclosure:** while checking V5's firing rate, Fable saw V0 P&L split by the V5 signal
  (signal weeks +15.0/trade vs +0.7 otherwise; 50% continuation). V5/V6 stay frozen as written; any
  stricter threshold (V5b) is post-hoc and cannot be ADOPT.
- **V1 corrected:** each side has its own budget = the full raw condor credit C (not "the same ₹ budget"
  as V0: if both sides stop, the worst case is ≈ 2C). Side loss = raw side value − raw side entry credit
  (no slippage, like V0's trigger); a side stops at loss ≥ C. The threatened side's stop is tighter than
  V0's (no offset from the untested side's gain). Sides are evaluated independently each minute
  (a gap through both closes both). Each closed leg = 1 order, costed as V0.
- **V2 / labels measured from the short strike** (spot minute close ≥ ATM+300 or ≤ ATM−300); a gap fills
  at the 09:15 bar's close. V2 has no premium backstop; it also removes the L-IC1 case (credit ≥ 200).
- **Paired:** a variant leg that cannot be priced → that cycle falls back to the V0 trade (count reported).
  The 9 delayed early-2020 cycles (COVID weeks) are reported alongside, never added to the paired 315.
- **3-way week label (V0 strikes, outcome-based, attribution only):** trend = settled beyond a short
  strike; touch-and-revert = touched a short strike, settled inside; range = never touched. Severe tier:
  |settle − entry| ≥ 2 straddles or max excursion ≥ 600. Any earlier exit lowers trend-week loss almost
  by construction; the decision rests on the full-sample paired difference.
- **V8 tail put added:** buy one extra PE at (ATM − 700 − entry ATM straddle), rounded to 50, held to
  expiry even if the condor stops; premium and costs included. **V4 moved out of the Holm family**
  (dose-response of V3, descriptive). Scoped out: futures delta-hedging (no futures data, many
  parameters), rolling the untested side (reversal risk, re-entry rules), straddle sizing (whipsaw, own test).
- **V7:** "last session before expiry" from the traded calendar; if that is the entry day, exit 15:15 that day.
  V7 cannot avoid a gap on that morning (e.g. Monday 2026-03-02).
- **Statistics:** Holm over 7 (V1, V2, V3, V5, V6, V7, V8), **two-sided**, iid paired t + 6-week block
  bootstrap. Power: at Holm's first step the smallest detectable gain is ≈ 0.2 × SD of the paired
  difference (≈ 6 pts at SD 30, ≈ 16 at SD 80) vs V0's whole edge of +7.5 → PROMISING is the realistic
  best outcome; REJECT means "not shown", not "no effect".
- **Capital (Kite basket margin, read-only, one snapshot 2026-12-18 data, spot 25,660, lot 65):**
  exposure margin 4.01% of notional for every variant; SPAN ≈ max loss: V0 300/700 1.45% (₹24.2k),
  V3 300/500 0.72%, V4 300/600 1.08%, skew 1.46%, +tail put 1.44%. Totals 5.26 / 4.57 / 4.90 / 5.19 / 5.26%.
  Per-trade margin = 4.01% × notional + (SPAN/max-loss ratio measured today) × (width − credit) × lot
  + 4% × notional if held into expiry day (ELM) + tail premium. Capital = peak margin + max drawdown,
  drawdown with a block-bootstrap distribution. Return shown at each variant's own capital AND at V0's
  capital (separates margin effect from P&L effect).
- **ADOPT tightened:** must also hold under next-minute fill and 2-pt stop-exit slippage, and keep its
  sign with the COVID weeks included; stale-leg-at-exit counts reported per variant. ADOPT now means
  "forward paper log", not live capital (all variants are in-sample; no combining winners without a new
  pre-registration). dhanData (ATM ± 10 strikes) is not a valid holdout.
- Deferred: intraday high/low worst-case bound (Kaggle OHLC).

### Result (run 1, before Fable result review) — no defence beats the owner's 2× premium stop
315 paired trades, 6.1 yrs; weeks: 109 trend / 90 touch-and-revert / 116 range; 65 severe.
V0 reproduces ic_backtest exactly (max |diff| 0.0). Fallbacks: V4 1, V6 5, V8 7 (strike unpriced → V0).

| Variant | pts/trade | paired Δ vs V0 (95% block CI) | Holm p | trend wks | touch wks | range wks | 2026 Q1 Δ | return on own capital |
|---|---|---|---|---|---|---|---|---|
| V0 owner's rules | +7.5 | — | — | −6,845 | +3,498 | +5,703 | — | 12.8% |
| V1 side stop | +6.2 | −1.3 (−5.8, +3.2) | 0.67 | −4,776 | +1,495 | +5,233 | +208 | 10.1% |
| V2 spot stop | −1.6 | −9.1 (−15.6, −3.0) | 0.12 | −3,707 | −2,766 | +5,956 | +260 | −2.2% |
| V3 wings 500 | +1.3 | −6.2 (−9.5, −2.8) | 0.01 | −5,737 | +2,104 | +4,027 | +72 | 2.3% |
| V4 wings 600 (descr.) | +5.8 | −1.7 (−3.3, +0.2) | — | −6,387 | +3,154 | +5,065 | +1 | 10.3% |
| V5 trend skip | +0.4 | −7.1 (−12.5, −1.8) | 0.12 | −3,819 | +1,160 | +2,775 | +117 | 0.6% |
| V6 trend skew | +4.4 | −3.1 (−7.2, +0.9) | 0.27 | −7,262 | +3,211 | +5,444 | +42 | 6.9% |
| V7 exit day before expiry | +1.8 | −5.7 (−10.4, −0.9) | 0.12 | −4,254 | +717 | +4,096 | +104 | 4.5% (3.0% at V0 capital) |
| V8 tail put | +0.3 | −7.2 (−8.3, −6.2) | <0.001 | −7,770 | +2,853 | +5,021 | −155 | 0.5% |

- Robust to next-minute fill and 2-pt stop slippage (same signs); with the 9 COVID weeks the sign never flips.
  COVID weeks (V0 −407): V2 −190, V5 −201, V7 −200 are the only material improvements.
- **Pre-registered decision: all 7 Holm variants REJECT; none PROMISING** (every variant's Δ is negative
  in both 2020–22 and 2023–26 halves). Five of seven (V2, V3, V5, V7, V8) have block-bootstrap 95% ranges
  entirely below zero (unadjusted p 0.00–0.03); V3 and V8 survive Holm → "probably worse; two survive
  correction". V1 is a statistical tie (Δ −1.3) with a larger drawdown (capital ₹2.38L vs ₹2.25L, 10.1% vs 12.8%).
- **L-TD1 — trend defence is paid for in touch-and-revert AND range weeks.** Trend saved / touch lost /
  range lost (pts): V1 +2,069 / −2,003 / −470; V2 +3,138 / −6,264 / +253; V5 +3,026 / −2,338 / −2,928
  (the skipped signal weeks are high-credit weeks); V7 +2,591 / −2,781 / −1,607. V0's 2× stop already
  halves trend-week loss (−6,845 vs −13,647 held). Interpretation (not tested): at the moment of the move,
  a trend week and a touch-and-revert week look alike.
- **L-TD2 — narrow wings don't cap losses cheaply.** 300/500 cuts credit and tightens the 2× stop;
  range-week income −29% (5,703 → 4,027); normal-day margin 5.26% → 4.57% (exposure margin fixed ≈ 4%),
  peak capital only −8% (₹1.87L → ₹1.73L).
- **L-TD3 — a weekly tail put held to expiry almost never pays.** It paid once in 6 years (COVID week
  2020-03-12, ≈ +250 — a fallback week, because the strike did not print at entry); in-the-money at expiry
  0 of 308 priced weeks; spot reached the strike 4 times intraweek (2024-10-03, 2025-04-09, 2026-03-17,
  2026-03-24) but reverted by expiry. Cost ≈ 6.5 pts premium + costs ≈ 7 pts/week ≈ the whole edge.
  2026 crashes settled 695–820 down after touching −951 to −1,338 intraweek. No valid COVID test (7/9 fallbacks).
- **L-TD4 — expiry-day decay is where the edge is.** V7 loses −22.4/trade on the 194 weeks V0 holds to
  expiry and gains +21.1 on the 121 weeks V0 stops (≈ 3 pts of the 22 is extra exit cost, estimated).
  Peak margin −42% (₹1.87L → ₹1.09L), but return 4.5% on own capital (3.0% at V0 capital) vs 12.8%.
- Signals that only win in 2026 Q1 (V1 +208, V2 +260) fail the full sample — the pre-registered
  "fitted to the trigger" case.
- **Return range (V0):** 12.8% a year on peak margin + max drawdown; 9.9% with a 95th-percentile
  bootstrapped drawdown (₹1.04L).
- Caveats: SPAN is modelled as ratio × (width − credit), so it falls in volatile weeks when real SPAN
  rises — peak capital is understated for every variant about equally (ranking unaffected). Intraday
  high/low fill bound deferred (2-pt slippage moved V7 Δ by only +0.5). trend_signal counts the Muhurat
  candle as a session (negligible).
- **Fable result review (round 2): SIGN OFF WITH CHANGES** — no re-run, no sign-changing bug; wording
  fixes above applied. Follow-ups worth a separate pre-registration: (1) volatility-scaled short strikes /
  minimum credit (targets the touch-and-revert cost that sank every exit rule); (2) a true out-of-sample
  check of V0 on Apr–Dec 2026 (needs a full chain; dhanData cannot price it); (3) low prior: sell the tail
  put when the condor stops instead of holding it.
