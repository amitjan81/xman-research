# Test plan — frozen before any result (v1, for Fable design review)

Exact rules live in `ideas_equity.md` §4-5 (E-codes) and `ideas_quant.md` §4-5 (C-codes). This file fixes which run,
the shared conventions, and how the winners are chosen. Where the two files differ, this file wins.

## Trials
| Id | Strategy | Source | Family (max one per family in the top 5 unless correlation < 0.5) |
|---|---|---|---|
| S1 | Static mix 20 NIFTY / 15 Junior / 20 gold / 45 liquid | E1 | allocation (also the hurdle) |
| S2a | Four-ETF 12-month trend, inverse-vol, 8% vol target | C1 | ETF trend |
| S2b | Five-ETF 10-month-average trend, 20% each | E2 | ETF trend |
| S3 | Trend-gated, volatility-targeted NIFTY futures | C2 | index trend |
| S4 | Monthly NIFTY 25/10-delta put credit spread | C3 | option premium |
| S5 | Turn-of-month NIFTY futures (replaces E8) | C4 | calendar |
| S6 | Low-volatility 30, no filter | E3 | low volatility |
| S7 | Low-volatility 30 with futures hedge when trend is off | E4 | low volatility |
| S8 | Low-vol then momentum, trend filter (+ unfiltered twin) | E5 | stock momentum |
| S9 | Risk-adjusted momentum 30, trend filter (+ unfiltered twin) | E6 | stock momentum |
| S10 | Winners long, beta-matched NIFTY short | C5 | market-neutral momentum |
| S11 | 52-week high, ranks 101-500, trend filter (+ unfiltered twin) | E7 | stock momentum |
| S12 | High-volume jump drift, cash, long only | E9 | event |
| S13 | Low-beta minus high-beta stock futures | C6 | low-risk neutral |
| S14 | Volume-shock drift, stock futures, both sides | C7 | event |
| S15 | Long-short momentum, stock futures | C8 | market-neutral momentum |
| S16 | Intraday NIFTY trend through debit spreads (2020-2026-03 only) | C9 | intraday |
| R1 | NIFTY weekly condor, owner's rules (already tested, 2020-2026-03) | in-house | option premium, reference |

20 new trials with the twins. Sensitivities (neighbour parameters, double slippage) are reported, never selected.

## Conventions
- Trade at day t+1 VWAP (stocks: traded value / volume) or t+1 open (futures, ETFs). Calendar and option rules at the close.
- Stock costs per side: STT 0.1%, stamp 0.015% on buys, exchange and SEBI about 0.0032%, GST on fees, DP Rs 15.34 per scrip
  sold; slippage 10/15/30 bps by size rank 1-100/101-200/201-500; ETFs 7 bps. Futures STT 0.05% on sell; slippage 1 bp
  NIFTY, 4 bps stock futures. Options STT 0.15% on sold premium; slippage max(1 point, 1% of premium) a leg; Rs 20 an order.
  Today's rates applied to all years.
- Whole lots at today's share of capital: a NIFTY lot = 16.5% of capital, a stock lot = 6.35%.
- Cash earns the overnight/liquid rate series (NIFTY 1D Rate Index 2016 on; LIQUIDBEES dividends or RBI repo before), less 0.2%.
  Margin sits in liquid instruments, so futures sleeves earn it too. Long futures pay their basis through actual prices.
- Dividends: missing from stock prices. Add the size-matched index dividend yield as a stated approximation, and show without it.
- Returns before and after tax (20% STCG, 12.5% LTCG, 31.2% slab for F&O, gold < 12 months, debt).

## Periods
Build 2011-2018 | check 2019-2022 | final 2023-01 to 2026-12-24.
Order of work: engine tested on build + check only; design frozen; then the final period is run once for every strategy at
the same time. No rule changes after that. Known contamination: idea agents saw published index returns to 2026.

## Choosing the five
1. **Gate (each strategy alone):** excess return over cash > 0 in check AND in final; > 0 over 2019-2026 with doubled slippage;
   > 0 over 2019-2026 without its best calendar year; kill test in its own spec not triggered; feasible in whole lots.
2. **Rank** those that pass by the average of two ranks over 2019-2026: net Sharpe and Calmar.
3. **Walk down the rank**, skipping one that shares a family or has monthly correlation above 0.7 with one already chosen.
4. Report the deflated Sharpe with all trials counted, and a bootstrap 90% range for Sharpe and drawdown.
5. Fewer than five pass: report the number honestly; "best of the rest" listed separately and labelled as not passed.

## Portfolio stage (risk manager)
- Weights: equal risk (inverse 2011-2022 volatility), nothing optimised on returns; crash-correlated sleeves share one risk cap.
- Scale the whole book so the block-bootstrap 90th-percentile drawdown over 8 years is 15%, using 2011-2022 only; then show
  what 2023-2026 did. Margin ceiling 40% of capital; at least Rs 10 lakh cash unpledged.
- Stress: 2008-style and March 2020 replays, 10% overnight gap, all correlations to 1, broker down for a day.
- Compare with S1, with NIFTY total return and with a liquid fund. State plainly what return a 15% drawdown supports.
- Dissect the worst five months of each finalist: what the market did, why it lost, what (if anything) would have helped.
