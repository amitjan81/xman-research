# Test plan — FROZEN 2026-12-26, v2 (v1 plus the Fable design rulings at the end, which win any conflict)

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

---
# v2: Fable design rulings (approved with changes, 2026-12-26; frozen, no result seen)

**Freeze (B3):** rules are frozen now. Build and check runs are for debugging the engine only; every later code change is logged
in `CHANGES.md` with its reason (a bug, never "a better result"). A rule change after seeing data = a new trial id, and that
strategy's check period becomes in-sample. The final period runs once, for all strategies together, from a tagged commit.
Ideas added after that cannot enter the top 5.

**Cash (B1):** DSP Liquid Fund regular growth NAV (AMFI 103347, chosen before looking at any strategy) to 2016-06-22, then NIFTY 1D Rate
Index. Overlap gap 2016-06 to 2018-12 must be under 0.5 point a year. LIQUIDBEES is never used for cash.
**NIFTY TRI (B2):** price x dividend yield/252 from NSE daily index files; before 2012-02-21 Yahoo price with the first yield carried back
(approximate). Validate against NIFTYBEES (gap under 0.3 point a year before expense ratio). Index renames: S&P CNX NIFTY -> CNX NIFTY -> NIFTY 50.
**Coverage (B4):** files per year, misses against trading days, rows, EQ names, F&O underlyings, corporate actions per year, before any run.

**Trials (M1):** S16 dropped. R1 is reference only, never ranked. 18 trials with twins. Baselines (not trials, never selected): equal-risk
NIFTY/gold/gilt static; fixed 20% five-ETF; equal-weight top 200 with and without TF; constant NIFTY at S3's average exposure; delta-matched
NIFTY futures for S4; S10 hedged with MIDCPNIFTY.

**Corporate actions (M2, one deviation):** the ruling derives factors from PREVCLOSE. Checked on RELIANCE 2024-10-28, NESTLEIND 2024-01-05,
BAJFINANCE 2025-06-16: PREVCLOSE is NOT adjusted. So factors come from NSE's corporate-actions feed (split, bonus, rights, dividend);
a demerger uses the ex-day open against the previous close. Every overnight move beyond 40% without a matching action is listed for review.
Same factors for signals, highs, volatility, beta. Futures P&L stays within one contract, rescaled on ex-dates. Absorbed companies convert at
the scheme ratio where the feed or a manual table gives it; otherwise the "half the last price" rule, with total loss as a sensitivity.
**Identity (M3):** key = first 9 characters of the ISIN. EQ series needed only at entry; holdings are tracked and sold in any series (EQ, BE, BZ).
ISINs starting INF (funds) are excluded from stock universes.

**Timing (M4):** stocks at t+1 VWAP (incl. S10); futures and ETFs at t+1 open; S1, S4, S5 at the close of the signal day. Month-end,
quarter-end and March signals use the last session's close. S3 sizes on the week's last close, trades next open.
**Rebalancing (M5):** drop names past the buffer, fill from the best-ranked non-holdings, reset to equal weight; drift between rebalances. Ties: 12-1
return. S9 tranches are half of current equity each. TF on: buy the current top N next session, then resume the schedule. S12 slots = 5% of
equity at entry. A position cut by the order cap leaves cash; no top-up.
**Locks (M6):** high == low means locked. Skip buys; retry sells each session.
**Lots (M7):** 16.5% (NIFTY) and 6.35% (stock) of current equity per lot; sensitivity 5.1% and 7.9%. No lot filter in S13-S15.
S10 rounds to the nearest lot, S7 rounds down.
**S4 (M8):** Black-76 on the same-expiry future's close, IV from each option's close. Strikes: multiples of 100, traded that day. Short nearest
-0.25 within [-0.30,-0.20], long nearest -0.10 within [-0.15,-0.05]; else skip and log. Untraded exit leg: settlement price, double slippage.
Units per spread = 0.165 x equity / spot; spreads = floor(0.06 x equity / (max loss per unit x units)). Report deflation with the in-house option trials added.
**Kill tests (M9):** default period 2019-2026, point estimates against the baselines above. S4: fails if months after VIX above its 252-day
80th percentile give over 100% of profit. S13: fails if one industry (today's map, approximate) gives over 60% of profit. S2a: fails if any
leave-one-out has Sharpe < 0.3 or excess <= 0. S14: sd of 60-day residual returns; volume against the 60-day median excluding day t.
Known optimism: no F&O ban history for S13-S15.
**MON100 (M10):** signal and volatility on AMFI NAV (114984), P&L on traded price; no buy above a 3% premium, sell above 10%; both S2a and S2b.
ETF prices from NSE bhavcopy; Yahoo is a cross-check.
**Dividends (M11):** actual cash dividends from the NSE feed on the ex-date; price-only shown as well.
**Costs and tax (M12-M14):** today's rates for ranking; historical STT as a sensitivity. 8% pledge haircut; equity-ETF collateral does not
count to the 50% cash rule. Tax at portfolio level each year with set-offs; show an arbitrage-fund cash option (taxed as equity).
**Metrics (M15):** Sharpe = mean monthly excess / sd x sqrt(12). Calmar = (CAGR - cash CAGR) / max drawdown on daily NAV.
**Selection (M16-M18):** add gate: t-stat of net excess over 2011-2026 >= 1.0. A second family member only if monthly excess correlation < 0.5;
any pair > 0.7 is skipped; at most one of a twin pair. Deflated Sharpe is reported, not a gate. Show the 2011-2022 rank beside the 2019-2026
rank; flag gaps over 3 places. Known power: a true Sharpe of 0.4 passes only about 55% of the time, a worthless one 12-15%.
**Portfolio (M19-M21):** sleeve risk = max(volatility, monthly 95% CVaR x sqrt(12) / 2.06), S4 at least 6% per cycle. Sleeves with correlation
above 0.5 to NIFTY in its down months share at most 50% of risk. Book = cash + k x sleeve excess; k > 1 only through futures with margin
under 40% (NIFTY 11.4%, stock futures 25%, spread max loss + 2%), stressed at 2x margin. Joint stationary bootstrap, 10,000 paths of 8 years,
daily (20-day blocks) and monthly (6-month blocks); use the worse 90th-percentile drawdown. 2008 replay by beta, labelled approximate.
Wording: "about 9 in 10 simulated histories stay above -15%, 1 in 10 breach it", never "max drawdown 15%". Halve-at--10% shown separately.
**Report must say:** 15-30% support or not on page one; ranks inside noise with 90% bands; after-tax first; scaled figures are hypothetical;
hidden tails; contamination; 3-6 months of paper trading first; each finalist against S1.
