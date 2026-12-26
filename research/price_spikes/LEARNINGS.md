# Price-spike study — learnings

Running record of what each experiment taught us about how NSE stocks move after a sharp
1–5 minute move. Read before designing the next experiment; update after every one.
Universe: 98 liquid NSE stocks, Dhan 1-min candles 2018-01 → 2026-12. **Survivorship caveat:**
the universe is TODAY's F&O list ranked by today's liquidity; stocks that collapsed, delisted or
left F&O since 2018 are missing. **Quantified (Fable review 3):** 36% of core and 40% of H1 v2
trades fall in months when the stock was NOT yet in F&O (63–70% in 2022–24: SUZLON, RVNL,
MAZDOCK, PAYTM, BSE, Adani names...). Those months hold most of the apparent edges — see L15.
All results must use point-in-time F&O member months (membership.py).

## Market behaviour

1. **No lead signal found before spikes** in OI, volume or order-book features over the 5 tick
   days available (2026-12-07..11; OI AUC ≈ 0.50). Not proof that none exists — the sample is
   one week. *(Reworded after Fable review 1.)*
2. **Measure moves against the volatility of the horizon you trade.** A 60 bps RELIANCE move
   was "5σ" on 1-minute volatility but only ¼ of a normal day's range. Reversion over the
   rest of the day must be judged against the daily range (21-day median high–low, ≈ 240 bps).
3. **A spike raises volatility for the rest of the day** (1.8× normal at 0.5× daily range,
   3.3× at 1×). Higher volatility alone makes price revisit levels more often.
4. **Touch rates mislead.** 56–60% of spikes "come back 70%", but random paths of the same
   volatility come back ~47–51% of the time. Only the gap above that is edge (+9 to +15 pts).
5. **Hit rate ≠ profit.** Fading spikes hits the target 60% of the time yet nets ≈ 0 bps:
   misses average −165 bps vs wins +111 bps. A capped-win / open-loss payoff loses on
   trending days, which is also why fading on random volatile days loses −6 bps.
6. **Only one band finding is robust:** a spike that starts at or beyond the far band and
   carries price back toward the middle (band position ≤ 0, daily Bollinger 20d/2sd, spike
   direction) keeps going — fading it lost in 2020, in other 2018–22 years and in 2023–26
   (−54 / −39 / −54 bps net, 0.5× stop). Every other band bucket flips sign between periods.
   The intraday band shows no pattern. *(Narrowed after Fable review 1.)*
7. **Volume after the spike:** fading vs sustained (vs spike-window volume) shows no pattern;
   post-spike volume far above normal (> 4×) means the move keeps going (weak effect).
8. **Without a stop, losses are a fat tail of events** (e.g. IndusInd Bank 2025-03-11
   accounting disclosure: −1,529 bps for one fade; ADANIENT 2023-02-02/03; 2020-03-13): the
   worst 5% of trades are 51% of the loss. **With a 0.5× stop the loss is broad-based** — the
   worst 5% are only ~20% of losses and trimming tails makes results worse. The "news" labels
   are anecdotes, not a systematic classification. *(Corrected after Fable review 1.)*
9. **The prior-20-day market regime is not a reliable filter** (the "+46 bps when NIFTY fell
   >3%" is March 2020), **but same-day market movement matters:** spikes that carry NIFTY with
   them (NIFTY moved > 30 bps in the spike direction during the spike window) continue —
   negative to fade in both 2018–22 and 2023–26 (jump-only sample). On the full v2 sample,
   fading down-spikes (after lock fix): +24.2 (core 2018–22), +19.5 (H1, t 2.6), −2.2 (core
   2023–26) — but within F&O member months only +20.0 / +11.3 (t 1.1) / −10.2: see L15.
   *(Updated after Fable reviews 2–3.)*
10. **Fading ≥ 200 bps spikes (jumps + build-ups) is slightly positive in 2018–22 and flat
    after** — see v2 result. The jump-only sample had suggested they do not revert. Mirror
    continuation numbers withdrawn; continuation is simulated on its own (narrow C).
    *(Updated after Fable review 2.)*
11. **Stop behaviour depends on the sample.** On jump-only spikes, tighter stops kept improving
    results (negative drift after entry). On the full sample with entry at the t+2 open, NO stop
    and holding to 15:15 is best, and results improve with holding time (15 min 8.4 → 30 min
    10.0 → 60 min 9.5 → 15:15 15.8, 2018–22 objective). *(Reversed after Fable review 2.)*
12. **Filters chosen in-sample shrink out of sample.** The best 2018–22 filter (+52 bps) made
    −11 bps on 2023–26; train/test rank correlation across 35 filter cells was only 0.30.
    Every rule must be picked on 2018–22 and judged on 2023–26.
13. **Expiry days show no stable effect** (+9 bps in 2018–22, −9 in 2023–26).
14. **2020 dominates** large-spike counts (44% of ≥ 200 bps spikes); judge results by year.
15. **The apparent spike edges were survivorship, not market behaviour.** Restated on
    point-in-time F&O member months (daily-portfolio net @12, week-clustered t; restate.py):
    | test | core 2018–22 member | core 2023–26 member | H1 member | non-member months (core/H1) |
    |---|---|---|---|---|
    | v2 fade, all | +10.4 (t 1.6) | −12.5 | +2.3 (t 0.4) | +11.4 / +9.7 |
    | v2 fade, down-spikes | +20.0 (t 2.2) | −10.2 | +11.3 (t 1.1) | +28.5 (t 2.5) / +33.0 (t 3.0) |
    | C-narrow (continuation) | +28.5 (t 1.9) | +34.3 | −2.9 (t −0.2) | −13.5 / +30.5 |
    Within stocks actually in F&O at the time, fading and following ≥ 200 bps spikes were
    **tested on an untouched holdout and not supported**: fade +2.3 bps (t 0.4, any edge
    < ~+13 bps); continuation −2.9 (t −0.2, CI ±35 — no evidence, not proof of no edge).
    Dip-buying's edge sits in pre-F&O months — most likely survivorship/look-ahead; a real
    non-F&O-specific effect (fixed bands, retail flow) cannot be ruled out with this data.
    Continuation is different: positive in core member months, absent in the holdout — not
    replicated. Spikes from the far band toward the middle (band ≤ 0): fading them loses in
    every set (member months, 0.5× stop: −19.9 t −2.5 / −17.4 / −27.2 t −3.2), but following
    them did not pay after costs. *(Fable review 4 sign-off.)*
16. **Circuit locks matter:** 45 H1 trades that hit a price-band lock and could only exit the next
    day cost the v2 rule ~3 bps a day. Model locked exits always.

## Method lessons

- Fills: use bar high/low for limit touches, not 1-min closes (closes understated hits and
  produced a false −12 bps placebo).
- Entry must wait for any information the rule uses (volume filter → enter at onset + 5 min).
- Report per-trade P&L, win/loss sizes, worst trade and by-year results, not just rates.
- Dissect losing trades every time (see owner's standing instruction).
- Trades cluster (2020-03-13: 324 trades; 2024-06-04: 14% of a test set). Use daily-portfolio
  or day-clustered t-stats, and state the trades needed to detect the claimed edge up front
  (per-trade SD ≈ 180 bps → ~1,300 independent trades for +10 bps at t = 2).
- A test period stops being out-of-sample once any dissection or idea-generation looked at it.
  Fresh holdouts: other stocks (H1), forward paper trading (H2).
- Selection must weight years equally (2020 is 61% of 2018–22 large-spike trades).
- Spike onset must be the first crossing that meets the size threshold, not the first crossing
  of a lower threshold.

## Open questions / ideas

- Continue model: trade *with* spikes ≥ 200 bps — why do they continue, and which ones?
- Detect news-driven spikes from price/volume alone (size vs daily range, gap, volume level).
- Option spreads to cap the tail — needs stock-option history (Dhan coverage unchecked).

## Pre-registered experiment v2 — fade spikes ≥ 200 bps (written before any v2 result was seen)

Data: `spikes_v2.py` (onset = first crossing ≥ 200 bps; entry at open of onset+2; stop fills
+5 bps slippage; exit 15:15; no entry after 15:00).
- **Selection set:** 98 core stocks, 2018–2022. **Seen set:** core 2023–2026 (consistency only).
  **Holdout H1:** 119 F&O stocks outside the core, all years — not looked at by anyone.
- **Fixed rules:** fade; first spike per stock-day only; skip band ≤ 0.
- **Search grid (144 cells):** size cap |r|/D ≤ {1.0, 1.5}; NIFTY co-move skip if
  nifty_dir_bps > {none, 30, 0}; stop k ∈ {0.25, 0.35, 0.5, 0.75, 1, none} × |r|;
  time stop ∈ {15, 30, 60 min, 15:15}.
- **Objective:** median over 2018–2022 of each year's mean net P&L at 12 bps cost (years with
  < 30 trades excluded from the median). Direction is not selected; up/down reported only.
- **Kill rule:** if the best objective ≤ 0, there is no fade edge in this sample — stop tuning.
- **Proof (all on H1):** (1) daily-portfolio mean net at 12 bps > 0 with t ≥ 2;
  (2) positive in ≥ 6 of 9 years and still positive without the single best day;
  (3) same sign on core 2023–26; (4) enough trades for the observed SD to detect +10 bps —
  otherwise declared underpowered, no point estimate claimed. Costs also shown at 8 and 15 bps.
- Continuation model: separately pre-registered after this result.

### v2 result (Fable review 2: "record as not proven" — signed off with these wording changes)

- Selected on core 2018–22: size_D ≤ 1.5, no NIFTY filter, no stop, exit 15:15. Core 2018–22
  daily-portfolio +15.5 bps @12 (t 2.9). The drop to H1 is about what best-of-144 selection predicts.
- Proof: (1) H1 daily-portfolio +6.5 bps @12, t 1.49, week-clustered 95% CI −2 to +15 — **FAIL**
  (after the circuit-lock exit fix: +3.5, t 0.76, CI ≈ −6 to +13); (2) 6/9 years positive,
  positive without best day — PASS; (3) core 2023–26 daily −4.3 (−6.5 after lock fix) — **FAIL**; (4) power adequate (daily SE ≈ 4.4 bps) — PASS, so the result is informative:
  the fade edge, if any, is below ~+15 bps and not reliably above costs. **Not proven.**
- **Payoff shape = short volatility:** ~60% of trades exit at the capped target; ~40% are held
  to 15:15 and average −190 to −240 bps gross. Best H1 days are crash-then-rebound days
  (2018-09-21 IL&FS/DHFL, 2020-12-21/22, 2024-07-23 Budget); worst are one-way trend days
  (2019-09-20 corporate-tax cut, 2020-02-01 Budget, March 2020, 2020-03-06 YESBANK).
  The fade is a bet that intraday stress reverses the same day.
- Exits were modelled as filled in circuit-locked bars (YESBANK 2020-03-06) — fixed in v2.1
  simulation (locked exit → next unlocked bar or next-day open).

## Pre-registered experiment C-narrow — continuation in the groups v2 excluded (written before running)

- **Sample:** first spike per stock-day with band ≤ 0 OR size_D > 1.5 (exactly the trades v2's
  rules removed). Skip entries where the last 3 bars were locked (h = l). H1's such trades were
  never looked at → clean holdout.
- **Trade:** WITH the spike. Entry at open of onset+2. Stop k × |r| against, filled at max(stop,
  open) + 5 bps; locked exits move to the next unlocked bar or next-day open. Optional target
  g × |r| beyond entry (limit). Time exit at T minutes or 15:15.
- **Grid (18 cells):** k ∈ {0.5, 1, none}; T ∈ {30, 60, 15:15}; g ∈ {none, 1}.
- **Sizing:** equal capital per day across that day's trades, at most 10 trades a day (earliest).
- **Objective (core 2018–22):** median of yearly daily-portfolio mean net @12 bps, years with
  ≥ 20 trades. **Kill rule:** best ≤ 0 → no continuation edge in these groups.
- **Proof (H1, all years):** daily-portfolio mean net @12 > 0 with week-clustered t ≥ 2; ≥ 60% of
  years positive; positive without the best week; core 2023–26 same sign (consistency only);
  power stated from the observed daily SD. Costs also at 8 and 15.
- **Secondary (reported, not selected):** band ≤ 0 vs size > 1.5; up vs down; NIFTY-hedged P&L
  over the actual holding window.
- **Interpretation fixed in advance:** a pass means "these spikes carry information — trade with
  them"; a fail with positive gross means the move continues but not enough to pay costs.

### C-narrow result — FAILED its pre-registration, not supported (Fable review 3)

- Chosen on core 2018–22: with the spike, no stop, target 1×|r|, else 15:15.
- H1: daily +14.4 bps @12, week-clustered t 1.22 (95% CI ≈ −9 to +38) — FAIL; 5/9 years — FAIL;
  positive without best week — pass; core 2023–26 same sign — pass.
- The positive pieces came from different subgroups in each set (size > 1.5 in core, band ≤ 0
  in H1), and within F&O member months H1 is −2.9 (restated). Part of the gross was market
  drift: NIFTY moved +3 to +14 bps with the position; a beta-1 hedge cuts 2018–22 from 15.2 to 9.9.
- Not to be retested on H3 as is.

### Economics if any edge were real (Fable review 3)
On restated member-month numbers: down-only fade ~+11 bps/day × ~70 trade-days/yr at ~200 bps
SD ≈ Sharpe 0.4 at most; all fades ≈ 0. Short-volatility payoff with circuit-lock tails. Owner go/no-go needed before more data spend.

### Status (2026-12-15): Fable signed off the conclusion (review 4). Owner go/no-go pending on:
(a) v3 down-only fade on H3 former-F&O names; (b) ≥ 150 bps threshold on member months;
(c) dip-buying on a point-in-time liquid non-F&O universe — Fable ranks c > b > a.

## Pre-registered experiment S — does stock character matter? (owner request 2026-12-15; design sent to Fable before running)

Sample: v2 simulations (core 98 + H1 119), point-in-time F&O member months only, first spike per
stock-day, entry not locked. No band/size filters (we ask which stocks, not which spikes).
Outcome per spike, gross bps: **y = move from entry (open of onset+2) to 15:15, in the spike's
direction** (positive = continues, negative = reverts). Secondary: v2 fade P&L (target 0.3r,
no stop) and its net @12.

**S1 — persistence.** Per stock, mean y in 2018–22 (≥ 8 spikes) vs mean y in 2023–26 (≥ 4).
Statistics: (i) Spearman rank correlation across stocks, permutation p-value; (ii) stocks split
into terciles on 2018–22 mean y, then the 2023–26 daily-portfolio mean y of the top vs bottom
tercile with week-clustered t; (iii) split-half reliability within 2018–22 (odd vs even trades)
to show how much of a stock's mean is signal vs noise. Pass = rank correlation > 0 with p < 0.05
AND top-minus-bottom tercile difference in 2023–26 with the same sign, t ≥ 2.

**S2 — trait groups.** Traits measured point-in-time (prior data only) on the spike day:
T1 daily range D (21d median ln H/L); T2 beta to NIFTY (60 prior daily returns);
T3 liquidity (20d median traded value); T4 share price (prior close); T5 spike frequency
(≥ 200 bps spikes in the prior 250 sessions). Sector/PSU not available in our data — skipped.
Tercile cut points fixed from core 2018–22. For each trait: daily-portfolio mean y of top vs
bottom tercile. Discovery on core 2018–22; confirmation on H1 (member months) with Holm correction
over the 5 traits (family-wise 5%); same sign required on core 2023–26. Any trait that passes is
then pre-registered as a stock filter for the fade/continuation models and judged on H3
(former-F&O names, member months — data downloaded, untouched).

### Experiment S — revised after Fable review 5 (supersedes the design above; written before running)
- **Primary outcome:** y_rel = (move from entry to the 15:15 exit in the spike's direction − 1 × NIFTY
  over the same window in that direction) / |r|. Positive = continues beyond the market.
  Secondary: same in bps. Sample: core + H1, F&O member months, first spike per stock-day, entry
  not locked; trades whose exit slipped to the next day (locks) are dropped from y_rel.
- **S0 (run first) — how much do stocks really differ?** Residualise y_rel on direction, size_D,
  band and year; per-stock mean residual and its SE; between-stock SD τ by the DerSimonian–Laird
  moment estimator, 95% CI by bootstrapping stocks (500×); empirical-Bayes shrunken per-stock
  estimates. (statsmodels is not installed in the shared runtime venv, so the crossed mixed model
  is replaced by this moment method; shared-day shocks stay in the within-stock noise.)
  Reading: τ indistinguishable from 0 → stock identity explains nothing measurable.
- **S1 — persistence:** split-half reliability by calendar (odd vs even months) of per-stock mean
  y_rel, Spearman–Brown corrected. If < 0.2, S1 is declared uninformative (no further test).
- **S2 — traits** (monthly percentile rank within that month's member universe, using the prior
  month's average trait): T1 D, T2 beta, T3 liquidity, T4 tick size in bps (replaces price),
  T5 spike frequency, T6 prior-60-day 5-min return autocorrelation (all bars). Trait correlations
  reported first. Test: per-spike OLS of y_rel on trait rank + direction + size_D + band + year
  dummies, errors clustered two-way by stock and week. Discovery: core, all years. Confirmation:
  ALL 6 traits on H1 member months, one-sided in the discovery sign, Holm over 6. Secondary:
  trait × direction. Terciles shown for display only. H3 (former-F&O, member months) is the final
  test for any trait that passes.

### Experiment S result (Fable review 6 — signed off with these words)
- **Stock identity explains at most ~0.1 of the spike (~20 bps)** (DerSimonian–Laird τ is a
  ceiling: shared-day shocks inflate it). A stock's own past results should be shrunk ~80% toward
  the average — ranking stocks by past P&L is noise. S1 (persistence) uninformative.
- **One "spikiness" factor matters** (spike frequency, beta, daily range — rank-correlated
  0.45–0.64): spikes in quiet, low-beta, rarely-spiking stocks retrace **0.10–0.20 of the spike
  beyond NIFTY by 15:15 (~23–49 bps gross)**; spiky/high-beta stocks' spikes do not. Not detected
  in discovery (core t 1.2–1.4), confirmed on H1 (spikefreq t 3.0, beta t 2.75, Holm pass). H1's
  −0.20 is best-of-six (likely inflated); core −0.10 the other bound. Robust to leave-one-stock-out
  and to dropping 2020. Weaker in 2024–26. Bottom tercile holds only 13–15% of spikes.
- As a trade it barely clears costs: v2-style fade in the bottom spikefreq tercile ≈ +2 bps net
  (core) / +13 (H1) at 12 bps. **A real behavioural difference, at best marginal after costs.**

## Pre-registered H3 test (written before any H3 outcome is looked at)
- **H3:** former-F&O names not in today's 218 that have Dhan data, F&O member months only.
- **Score (fixed now):** composite = equal-weight mean of the monthly ranks of spikefreq, beta and
  D, each ranked within the month's FULL member universe (core + H1 + H3), prior-month values.
  Secondary: spikefreq rank alone.
- **Primary (gate):** per-spike OLS of y_rel on composite rank (+ direction, size_D, band, year),
  two-way clustered (stock, week); one-sided slope > 0; pass = t ≥ 2. Robustness: add a band ≤ 0
  indicator. Report number of spikes dropped for next-day (locked) exits, 2024–26 separately,
  up/down split.
- **Trade tests (descriptive; power stated from counts before P&L):** bottom composite tercile —
  (i) market-neutral fade (stock vs NIFTY futures, beta 1) entry → 15:15, no target, cost 12 + 2 bps;
  (ii) v2 execution (target 0.3r, unhedged), 12 bps. Daily-portfolio, two-way clustered t.
- **Side test on H1 (untouched for it):** tick_bps × direction interaction, one-sided > 0
  (core: 0.360, t 4.94); pass = t ≥ 2.
- **Power statement (from counts only, before any H3 outcome):** H3 member months: 2,408 first
  spikes, 73 stocks, 1,106 days (2018–22: 1,939; 2023–26: 469). Scaling H1's slope SE (≈0.08 with
  3,479 spikes / 113 stocks) gives SE ≈ 0.10 on H3. If the true slope is 0.14 (core) to 0.25 (H1),
  expected t ≈ 1.4–2.5 → power roughly 30–70%. A fail is therefore weak evidence against; a pass is
  meaningful. Trade tests: bottom tercile ≈ 300–400 trades, SE ≈ 17 bps → descriptive only.

### H3 result (Fable review 7 — signed off with this wording)
- **Primary PASS:** composite spikiness slope on H3 0.400, two-way clustered t 2.36 (one-sided
  p 0.009); robust to a band ≤ 0 dummy (0.393, t 2.31). H3 is really "F&O names outside today's
  218" (some, e.g. MRF, ACC, IGL, may still be F&O); tick sizes defaulted to 0.05 (≥ 5-tick guard only).
- **L17. The spikiness factor is real price behaviour.** Composite slope, same ranks everywhere:
  core 0.185 (t 1.49), H1 0.340 (t 2.90), H3 0.400 (t 2.36) — same sign in all three sets of
  stocks, significant in both untouched holdouts, not in discovery. Spikes in quiet, low-beta,
  rarely-spiking stocks retrace beyond NIFTY by the close; spikes in spiky/high-beta stocks don't.
- **Direction unresolved:** core leans to up-spikes (down 0.13 / up 0.23), H1 both (0.43 / 0.30),
  H3 down only (0.95 / −0.06). No untouched historical data left to test direction.
- **Trade: promising, not proven.** Bottom composite tercile, v2 fade, daily-portfolio net @12:
  core +2.9 (t 0.2, 394 trades), H1 +21.7 (t 1.9, 378), H3 +48.0 (t 2.9, 148 — 92 of them in
  2020; 2021 negative). Expect nearer the cross-set average (~+20) than H3's +48.
- **Forward paper trading** can check fills, slippage and locks, not prove the edge: ~100
  qualifying spikes a year → ~600 trade-days (~6 years) to confirm +20 bps/day at SD ~250.
- Side test tick_bps × direction on H1: FAIL (t 0.88).
- **Next clean test available:** the same frozen composite factor on 150–200 bps spikes (H1 and
  H3 slices never looked at) — several times the sample in quiet stocks.

## Pre-registered test R150: spikiness factor on 150–200 bps spikes (written before any outcome)
- **Why:** per Fable review 7, the H1/H3 150–200 bps slices are untouched and give several times
  the quiet-stock sample, enough to test the trade itself, not only the behaviour.
- **Detection:** identical v2 rules at a 150 bps threshold (`spikes_v2.py <u> 150`). Sample = F&O
  member months, first ≥150 spike of the stock-day, not entry-locked, **onset |r| in [150, 200)**.
  No exclusion of days that later crossed 200 (that would condition on the future and bias toward
  reversion); instead report the share of these stock-days already in the viewed ≥200 samples.
- **Score (frozen):** composite = mean of prior-month spikefreq, beta, D ranks within the full
  member universe (core + H1 + H3) — the h3_test.py ranks, unchanged. Spikefreq still counts ≥200
  spike days (the frozen definition).
- **H-A (behaviour), primary:** H1 + H3 pooled; OLS y_rel on composite rank + direction, size_D,
  band, year dummies; two-way clustered (stock, week); slope > 0 one-sided; pass t ≥ 2.
- **H-B (trade):** H1 + H3 pooled, bottom composite tercile (rank ≤ 1/3), v2 fade (entry open of
  onset+2, target start + 0.3r, no stop, exit 15:15 open, unhedged), net of 12 bps; daily-portfolio
  mean, week-clustered t; mean > 0 one-sided; pass t ≥ 2. Power stated from counts before P&L.
- **Descriptive:** market-neutral fade @ 14 bps; core (its lower-threshold spikes were seen in
  early reversion work); per set; 2024–26; up/down; band ≤ 0 dummy; spikes dropped for next-day
  exits; overlap share above.
- **Changes per Fable review 8 (before any P&L):**
  - first_of_day stays computed over ALL ≥150 episodes; a stock-day whose first ≥150 spike had
    onset ≥200 is dropped, not replaced.
  - **Reading of H-A:** a pass means "the spikiness factor generalises to 150–200 bps spikes in
    the same stocks", NOT an independent replication (same H1/H3 stocks, largely same days).
    Overlap = share of R150 stock-days with ANY spike in v2_holdout / v2_h3 (≥200), reported
    alongside; non-overlap-day results descriptive only (future-conditioned subset).
  - H-A and H-B gated separately (each t ≥ 2). **Only H-B licenses a trading claim.**
  - **H-B also requires** mean > 0 excluding 2020 AND mean > 0 excluding the best week. Report
    2024–26, trades and stocks behind the bottom tercile, and costs 8 / 12 / 15 bps (12 = pass).
  - Power from counts on the expected net edge for this bucket: median |r| ≈ 170, target ≈ 110 bps;
    retracement 0.10–0.20 → ≈ 17–34 bps gross → ≈ 5–22 net @12. If +15 net at t = 2 is not
    detectable from the counts, H-B is declared descriptive before P&L.
  - Descriptive add-ons: target fill requiring 2 bps trade-through; composite-tercile counts.
- **R150 power statement (counts only, before P&L):** H1 6,846 spikes / 114 stocks; H3 4,347 / 82;
  overlap with viewed ≥200 stock-days 31–34%. Bottom composite tercile H1+H3: 1,093 trades
  (796 + 297), ~690 days, 88 stocks. Per-trade SD ≈ 218 × 170/229 ≈ 160 bps → daily-portfolio SE
  ≈ 160/√1093 × ~1.3 (clustering) ≈ 6.3 bps → +15 net gives t ≈ 2.4 (power ~65%), +5 gives
  t ≈ 0.8. **H-B stays a confirmatory test** (meaningful pass; a fail cannot rule out +5–10 net).
  Core (descriptive): 6,880 spikes, 832 bottom-tercile trades.

### R150 result (Fable review 9 — signed off with this wording)
- **H-A PASS (generalisation, not independent replication):** composite slope H1+H3 0.186
  (t 2.28); core 0.230 (t 2.14); 2024–26 0.466 (t 2.93). The spikiness factor carries over to
  150–200 bps spikes in the same stocks. Quiet-tercile y_rel ≈ −0.14, about the same as at ≥200.
- **H-B FAIL, powered:** quiet-tercile v2 fade @12 = +0.4 bps/day (t 0.07, CI ≈ −12 to +13;
  1,067 trades); @8 +4.4, @15 −2.6; market-neutral @14 ≈ +3; core −8.5; 2024–26 −1.5. Rules out
  a net edge above ~+13 bps/day at this spike size.
- **L18. The edge scales with |r|, costs don't.** ~0.14 × 170 ≈ 24 bps gross beyond NIFTY ≈ one
  round trip. ≥200 quiet-stock fades *might* clear costs (core +2.9 / H1 +21.7 / H3 +48) —
  unproven and too sparse (~100 a year) to prove quickly.
- **Loss anatomy (quiet tercile, H1+H3):** 63% hit the 0.3r target (+112 avg); 37% ran to 15:15
  (−136 avg, median −94); worst 5% of trades = 46% of loss. NIFTY moved −11 bps against the spike
  (i.e. WITH the fade): the unhedged fade was *helped* by index drift — part of its small gross was
  market, not stock. The 0.3r target caps winners while losers run.
- **L19. Filter (strongest trade result of the study): never fade a spike in a stock outside the
  quietest third.** v2 fade @12 / market-neutral @14, bps/day: H1+H3 mid −9.6 (t −2.4) / −10.5;
  high −12.3 (t −3.9) / −15.8; core mid −17.2 (t −3.6) / −17.8; high −16.7 (t −3.7) / −11.1.
  Described, not separately pre-registered, but consistent in every set.
- **Direction (descriptive, no untouched data left):** down-spikes retrace more in the less
  liquid names (H1, H3: down −0.22 vs up −0.07); up-spikes more in the 98 most liquid (core:
  up −0.17 vs down −0.08), at both thresholds.
- **Decision recommended:** stop developing intraday spike fades as a strategy. Optional, owner's
  choice: forward-log ≥200 quiet-tercile fade signals only to check fills and locks.

## How often do bigger moves happen? (owner question 2026-12-26; counts only, `spike_counts.py`; not Fable-reviewed)
F&O member months, liquid stocks (~200 a day in 2026). 200 bps was a MINIMUM, over 1-5 minutes, not the day's move.
Average stocks per day in 2026 (232 days) at >= 2 / 3 / 4%:
- within 5 min: 2.7 / 0.7 / 0.3 (2+ stocks on 19% of days at 3%, 7% at 4%); 157 and 71 stock-days in all.
- within 30 min: 17.2 / 3.8 / 1.2;  within 60 min: 29.9 / 6.7 / 2.1.
- close vs previous close: 50.6 / 23.5 / 11.1 (medians 42 / 17 / 8). Known only at the close: a rule must
  use the first crossing, never the day's final move.
- 5-min spikes >= 3% per year: 455, 427, 1148, 301, 191, 140, 260, 168, 157 (2018-2026).
- Gap: 3%+ moves that build over 30-60 min were never tested. They are ~5-10x more frequent than 5-min ones
  and large relative to costs. 3%+ 5-min spikes sit inside the 2%+ sample but were not tested on their own.
