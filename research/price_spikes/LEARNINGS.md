# Price-spike study — learnings

Running record of what each experiment taught us about how NSE stocks move after a sharp
1–5 minute move. Read before designing the next experiment; update after every one.
Universe: 98 liquid NSE stocks, Dhan 1-min candles 2018-01 → 2026-12.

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
   negative to fade in both 2018–22 and 2023–26. Fading down-spikes ("buy the dip") worked in
   2018–22 and reversed in 2023–26. *(Corrected after Fable review 1.)*
10. **≥ 200 bps one-shot jumps do not revert enough to fade.** Caveat: that sample held only
    episodes whose FIRST crossing was ≥ 200 bps (sudden jumps) and missed ~8k build-up spikes.
    The "mirror" continuation numbers were biased by flipped fill rules and are withdrawn
    until a proper continuation simulation exists. *(Corrected after Fable review 1.)*
11. **Tighter stops kept improving results right to the edge of the grid** (none −25 → 0.5×
    −6 bps in 2018–22). That signals negative drift after entry — the fade position loses the
    longer it is held — not merely a capped tail. *(Reinterpreted after Fable review 1.)*
12. **Filters chosen in-sample shrink out of sample.** The best 2018–22 filter (+52 bps) made
    −11 bps on 2023–26; train/test rank correlation across 35 filter cells was only 0.30.
    Every rule must be picked on 2018–22 and judged on 2023–26.
13. **Expiry days show no stable effect** (+9 bps in 2018–22, −9 in 2023–26).
14. **2020 dominates** large-spike counts (44% of ≥ 200 bps spikes); judge results by year.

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
