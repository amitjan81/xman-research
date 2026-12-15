# Price-spike study — learnings

Running record of what each experiment taught us about how NSE stocks move after a sharp
1–5 minute move. Read before designing the next experiment; update after every one.
Universe: 98 liquid NSE stocks, Dhan 1-min candles 2018-01 → 2026-12.

## Market behaviour

1. **Spikes cannot be seen coming.** Open interest, volume and order-book features move
   *with* the spike, not before it (OI AUC ≈ 0.50 before onset).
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
6. **Position in the daily range matters (daily Bollinger, 20d, 2sd, measured before the
   spike, in the spike's direction).** Spikes that carry price back toward the middle of its
   range keep going (−28 bps fading them); spikes that start in the upper half, at or past the
   band they move toward, revert (+13 to +18 bps gross). The intraday band shows no pattern.
7. **Volume after the spike:** fading vs sustained (vs spike-window volume) shows no pattern;
   post-spike volume far above normal (> 4×) means the move keeps going (weak effect).
8. **The losses are a fat tail of news.** ~1% of spikes are company news (e.g. IndusInd Bank
   2025-03-11, accounting disclosure: −572 bps by 09:30, −1,529 bps for a fade by the close,
   while NIFTY rose). One such trade wiped out 2025. Dropping each year's worst 1% lifts the
   average by 5–15 bps every year.
9. **Market regime is not the cause.** Fading down-spikes works *best* when NIFTY fell >3% over
   the prior 20 days (+46 bps gross); 2025 failed on one news trade, not on a bearish market.
10. **Bigger spikes revert less.** Spikes ≥ 200 bps (median 240) lose when faded in both
    periods, with any stop; the mirror (trading with them) earns +9 / +21 bps net — big
    moves tend to be information, not noise.
11. **Stops cap the tail but don't create edge.** A 0.5× spike-size stop cut the worst trade
    from −3,351 to −596 bps, but stops out half the trades.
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

## Open questions / ideas

- Continue model: trade *with* spikes ≥ 200 bps — why do they continue, and which ones?
- Detect news-driven spikes from price/volume alone (size vs daily range, gap, volume level).
- Option spreads to cap the tail — needs stock-option history (Dhan coverage unchecked).
