# Equity and ETF strategy candidates — stock analyst

Written 2026-12-26, before any strategy return was computed. No local price data was used for returns.
All expected figures are judgement, shaded down from published evidence. They are not backtest results.

## 1. Bottom line

- Nine candidates are specified below, ranked by the chance they survive honest out-of-sample testing.
- **15-30% a year with a 15% maximum drawdown is not realistic from long-only stocks and ETFs.**
  A mix built to stay near 15% drawdown should be expected to earn about 9-11% a year after costs, before tax.
- The momentum premium in Indian large caps has been absent in the last five years. Nifty200 Momentum 30
  returned 10.09% a year to Nov 2026, against 11.51% for its parent Nifty 200 [1][2].
- Low volatility held up better than momentum on a risk basis, but it still falls 40-45% in a 2008-type crash.

## 2. What the evidence says

### 2.1 Official NSE factor indices: live history against back-filled history

Total return, % a year, to 30 Nov 2026. Base date is 1 April 2005 unless marked. The factsheets quote volatility on the price index.

| Index | Live since | Since base | Last 5 yrs | Parent or market, last 5 yrs | Vol since base | Max drawdown |
|---|---|---|---|---|---|---|
| Nifty200 Momentum 30 [1] | 25 Aug 2020 | 18.40 | **10.09** | Nifty 200: 11.51 | 22.29 | -67.7 (Oct 2008) [8] |
| Nifty Midcap150 Momentum 50 [3] | 16 Aug 2022 | 22.37 | 16.61 | Midcap 150: 16.24 | 21.09 | -72.5 (Mar 2009) [8] |
| Nifty500 Momentum 50 [4] | 4 Jun 2024 | 21.44 | 12.42 | Nifty 500: 11.84 | 22.38 | -70.2 (Oct 2008) [8] |
| Nifty Alpha 50 [5] | 19 Nov 2012 | 20.16 (a) | 12.04 | Nifty 500: 11.84 | 24.72 | not found |
| Nifty Low Volatility 50 [6] | 19 Nov 2012 | 16.87 (a) | 11.51 | Nifty 500: 11.84 | 16.34 | -29.3 since 2009 only, price index [9] |
| Nifty500 Low Volatility 50 [7] | 20 Dec 2024 | 17.35 | 14.96 (mostly back-filled) | Nifty 500: 11.84 | 16.02 | not found |
| Nifty Alpha Low-Volatility 30 [10] | 10 Jul 2017 | 18.01 | 11.28 | Nifty 100: 10.57 | 17.18 | not found |
| Nifty Alpha Quality Low-Vol 30 [11] | 10 Jul 2017 | 17.32 | 11.89 | Nifty 100: 10.57 | 16.67 | not found |
| Nifty 50 [12] | 22 Apr 1996 | 12.57 (older base) | 10.29 | - | 22.37 | -55 (2008) [13] |

(a) Base date is 31 December 2003, so the since-base figure covers a longer period than the others.

- Live-only windows: Momentum 30, Alpha 50, Low Volatility 50 and the two 2017 multi-factor indices are fully live over the last 5 years.
  The other three 5-year figures mix live and back-filled data.
- Most of the long-run excess return sits before launch. Lalwani (Applied Finance Letters, 2022) studied nine NSE factor
  indices and found most did considerably worse after launch, with no significant alpha after standard factors [14].
  I read only the abstract and excerpts.
- End dates matter. At 27 Feb 2026 the same Momentum 30 showed 18.15% a year over 5 years, against 14.42% for Nifty 200 [8].
  Nine months later the lead was gone, because the strong 2021 year had left the window.
- Momentum 30 excess return over Nifty 200 by calendar year [8]: 2021 +24.9, 2022 -10.4, 2023 +17.1, 2024 +6.6, 2025 -14.1 points.
- Not found: a working factsheet for Nifty100 Low Volatility 30 or Nifty500 Multicap Momentum Quality 50.
  The dashboard gives 5-year returns of 11.66% and 10.32% [2].

### 2.2 Themes

| Theme | Evidence | My reading |
|---|---|---|
| Price momentum 12-1 | IIM-A, survivorship-adjusted, 1994-2013: big winners averaged 16.9% a year (log) against 10.0% for the market, before costs [15] | Real historically, crowded now |
| Momentum and liquidity | Low-turnover half of momentum earned 19.4% net; high-turnover half earned 8.5%, below Nifty. Drawdowns were -66% and -75% [16] | Premium may be payment for illiquidity. A blog, not peer reviewed |
| Low volatility | Higher risk-adjusted returns 2001-2015, not driven by small illiquid names [17]; another paper says it proxies for value [18]. Blog test: 14% net, drawdown -43% to -46%, Sharpe 0.85-0.87 [19] | Best supported stock factor for this mandate |
| Low-vol plus momentum | The Conservative Formula takes the low-vol half, then ranks on momentum and payout. US 1926-2016: 15.1% against 9.3% gross [20] | Payout data is not point-in-time here, so I drop it |
| Trend filter | Nifty 2004-2020: 200-day average cut max drawdown from 58% to 29% before tax and costs [21]. Zakamulin: such results are highly overstated out of sample [22] | Buys drawdown control, not extra return |
| Dual momentum | Nifty, gold, debt 1996-2024: 14.0% against 12.4%; 2008 drawdown about 21%, no costs or tax [13b] | Useful, but gold's history does much of the work |
| Static mix | 70/15/15 equity, debt, gold: 12.3% with -29.2% drawdown, against 11% and -59.5% for equity alone, 2000 to Sep 2026 [23] | The strongest case for simple diversification |
| 52-week high | Working paper, 4,400+ stocks, 2004-2023: steadier alpha than momentum, with decay [24]. Abstract only | Overlaps heavily with momentum |
| Turn of month | Significant 2007-2023, stronger in small caps [25] | No net-of-cost test found |
| Post-earnings drift | Mixed. One large-cap study finds only poor performers keep moving after results [26] | Weak for long-only |
| Short-term reversal | Documented gross in India; US work attributes most of it to bid-ask bounce [27] | Costs kill it |
| Index changes | Inclusion gains reverse within 60 days; deletions gain 4-7% over 60-240 days [28] | Too few events |
| Buybacks | 15% is reserved for small holders, up to Rs 2 lakh [29] | Too small for Rs 1 crore |
| IPOs | Long-run underperformance up to 36 months [30] | Avoid new listings |
| Volatility scaling | Real-time versions typically underperform the unscaled portfolio [31] | Not used as a return source |

## 3. Costs and tax (Dec 2026)

| Item | Rate | Status |
|---|---|---|
| Delivery STT | 0.1% on buy and on sell | Confirmed, broker page [32]; reported unchanged in Budget 2026 [33] |
| NSE transaction charge | 0.00307% each side | Confirmed, broker page [32] |
| SEBI fee, GST | Rs 10 per crore; 18% on brokerage, SEBI and exchange charges | Confirmed [32] |
| Stamp duty | 0.015%, buy side only | Confirmed [32] |
| DP charge | Rs 15.34 per scrip per sell day | Confirmed for one broker (Zerodha) [32] |
| ETF STT | Equity ETF: 0.001% on delivery sale. Gold, liquid, gilt and some international ETFs: none | Confirmed [34]. MON100's own status not confirmed |
| Index futures STT | 0.05% on sell | Confirmed [32] |
| Listed equity and equity ETFs | STCG 20% up to 12 months; LTCG 12.5% after, first Rs 1.25 lakh a year exempt | Confirmed, AMC tax table for FY 2026-27 [35] |
| Gold, silver, international ETFs | Listed: slab rate up to 12 months, 12.5% after | Confirmed [35] |
| Debt, gilt, liquid ETFs (over 65% debt, bought after 1 Apr 2023) | Slab rate at any holding period | Confirmed [35] |
| Buybacks from 1 Apr 2026 | Taxed as capital gains | Confirmed, secondary sources [36] |

- With 4% cess the charter's rates become 20.8%, 13.0% and 31.2%. Surcharge is ignored.
- Delivery round trip before slippage: about 0.22%, plus the DP charge. With slippage: about 0.45% for top-200 names, 0.8% for ranks 201-500 (my estimate).
- The repo rate rose to 6.00% in Dec 2026 [37]. I assume 5.5% on liquid funds; I did not confirm a current yield.

### MON100 premium: a real problem

- It closed at Rs 307.34 on 27 Nov 2026 against a NAV of Rs 242.80, a 26.6% premium. A week later the premium was 0.04% [38].
  I checked the 27 Nov NAV against AMFI: 242.8038.
- A buyer on 27 Nov therefore lost about 18% in a week while the NAV rose about 3%.
- Reported cause: the industry's overseas limit was reached in April 2024, which restricted new units [38].
- **Testing trap:** Yahoo prices include the premium. Signals must use NAV; profit and loss must use market price.
- Free point-in-time NAV: AMFI history download, scheme 114984 [39]. I tested five days in Nov 2026 only.

## 4. Common rules for all candidates

- **Eligible stocks:** NSE series EQ, listed at least 252 sessions, traded on at least 95% of the last 126 sessions. ETFs and funds excluded.
- **Size rank:** median daily traded value over the last 126 sessions, from that day's bhavcopy. "Top 200" means this rank, never an index list.
- **Identity:** link symbol changes by ISIN.
- **Corporate actions:** derive split and bonus factors, then check against Yahoo where the name still exists. List every one-day move beyond 40% for manual review.
- **Dividends:** missing from bhavcopies. Report price-only results against the NIFTY 50 price index, and state the gap.
- **Vanished names:** if a holding stops trading for 20 sessions, exit at half the last price. Show a total-loss version as a sensitivity.
- **Timing:** signal at the close of day t; trade at day t+1 average price (traded value divided by volume). No fill on a day locked at a circuit.
- **Slippage per side:** 10 bps for ranks 1-100, 15 bps for 101-200, 30 bps for 201-500, 7 bps for ETFs. Doubled in the stress test.
- **Order cap:** 1% of median daily traded value.
- **Trend filter "TF":** at each month-end, NIFTY 50 close above its 200-day simple average means on. Otherwise off. Trade the next session.
- **Cash:** liquid fund, reported separately.

## 5. Candidates, in rank order

Returns are % a year after costs, before tax. Sharpe is over cash. Drawdown is for the strategy alone, at full allocation.

| Rank | Name | Net return | Sharpe | Max drawdown | One-way turnover a year | Correlation to NIFTY | Survival chance |
|---|---|---|---|---|---|---|---|
| E1 | Static equity, gold, cash mix | 9-10.5 | 0.4-0.6 | 14-22 | 10-15% | 0.85 | 75% |
| E2 | Five-ETF trend | 9-11.5 | 0.4-0.7 | 12-20 | 100-150% | 0.55 | 60% |
| E3 | Low-volatility 30 | 11-13.5 | 0.4-0.55 | 35-45 | 50-70% | 0.90 | 55% |
| E4 | Low-volatility 30 with futures trend hedge | 9-12 | 0.4-0.7 | 15-25 | 50-70% plus futures | 0.55 | 45% |
| E5 | Low-vol then momentum, trend filter | 11-14 | 0.4-0.65 | 20-30 | 200-250% | 0.65 | 45% |
| E6 | Risk-adjusted momentum 30, trend filter | 10-15 | 0.3-0.6 | 25-35 | 250-300% | 0.65 | 35% |
| E7 | 52-week high, mid-size names, trend filter | 9-15 | 0.25-0.55 | 25-40 | 350-450% | 0.60 | 30% |
| E8 | Turn-of-month ETF | 6-8 | 0.1-0.4 | 8-15 | 1,200% | 0.40 | 30% |
| E9 | High-volume jump drift | 6-13 | 0.1-0.4 | 30-45 | 350-420% | 0.75 | 20% |

"Survival" means positive excess return over cash in the final period and still positive with doubled slippage.

### E1. Static equity, gold, cash mix
- **Why it pays:** equity and gold premia, with falls that seldom coincide.
- **Rules:** 20% NIFTYBEES, 15% JUNIORBEES, 20% GOLDBEES, 45% liquid fund. Rebalance on the last session of March, or at any month-end when a weight is 5 points off target. No filter.
- **Weights:** set by crash arithmetic, not fitted. Equity at 35% falling 55% costs 19 points; cash and gold offset part of it.
- **Data:** ETF prices from 2009. LIQUIDBEES pays its return as dividends, so a flat price series would understate cash.
- **Feasibility:** four instruments; trivial at Rs 1 crore.
- **Loses when:** equity and gold fall together, or gold gives back its recent run.
- **Kill:** drawdown above 20% in 2010-2026, or return below the liquid fund over 2019-2026.
- **Correlation to others:** 0.7 with E2, 0.8 with E3.
- **Role:** the hurdle. Any complex candidate that cannot beat E1 at equal drawdown should be dropped.

### E2. Five-ETF trend
- **Why it pays:** slow reaction to news and herding produce trends; cash avoids long bear markets.
- **Universe:** NIFTYBEES, JUNIORBEES, GOLDBEES, MON100, LTGILTBEES. 20% each, no optimisation.
- **Signal:** at month-end, hold a sleeve if its value exceeds the average of its last 10 month-end values. Otherwise that 20% sits in the liquid fund.
- **MON100:** signal on AMFI NAV. No purchase if price is more than 3% above the latest published NAV; the sleeve stays in cash. Sell if the premium exceeds 10%.
- **Missing history:** a sleeve is cash until its ETF has 10 month-ends (MON100 from 2012, gilts from about 2019).
- **Rebalance:** monthly for signals; weights reset only on a signal change or in March.
- **Feasibility:** Rs 20 lakh per sleeve. Gilt ETF depth must be checked from its traded value.
- **Loses when:** markets whipsaw. In 2026 the Nifty fell about 15% to 30 March [40] and rose 13.5% in November alone [2]; a slow filter can sell low and miss that.
- **Kill:** no drawdown improvement over the same five ETFs held at fixed 20% weights, or Sharpe below E1.
- **Correlation to others:** 0.7 with E1, 0.5-0.6 with E5 to E7.

### E3. Low-volatility 30
- **Why it pays:** investors overpay for exciting stocks and fund managers avoid low-beta names that lag the index.
- **Rules:** top 200. Rank by standard deviation of daily returns over 252 sessions, lowest first. Hold 30, equal weight. Rebalance at the end of March and September. Keep a holding until its rank passes 60. No filter.
- **Feasibility:** about Rs 3.3 lakh a name; no liquidity issue.
- **Tax:** the buffer lets many holdings pass 12 months.
- **Loses when:** sharp rallies led by risky stocks, or a crash that takes everything down.
- **Kill:** Sharpe no better than an equal-weight top 200 over 2019-2026.
- **Correlation to others:** 0.8 with E5, 0.6 with E6.

### E4. Low-volatility 30 with futures trend hedge
- **Why it pays:** same as E3. The hedge removes market risk in downtrends without selling stocks, which avoids STT and short-term tax.
- **Rules:** hold E3 with 80% of capital; keep 20% in liquid instruments for margin. When TF is off, short near-month NIFTY futures worth the stock value times its 252-day beta, rounded down to whole lots. Close when TF turns on. Roll one session before expiry.
- **Data:** E3 data plus F&O bhavcopies for futures prices, lot sizes and roll cost.
- **Feasibility:** lots are coarse. Works on the full Rs 1 crore; poor below about Rs 40 lakh.
- **Loses when:** the market rebounds with the hedge on, or low-vol stocks lag NIFTY while hedged.
- **Kill:** drawdown not at least one third below E3, or the hedge costs more than 3 points a year over 2010-2022.
- **Tax:** futures profit at slab rate, so a hedge gain is taxed while stock losses stay unrealised.
- **Correlation to others:** 0.7 with E3, 0.5 with E2.

### E5. Low-volatility then momentum, with trend filter
- **Why it pays:** momentum among calm stocks avoids the crash-prone, speculative winners.
- **Rules:** top 200. Keep the 100 with the lowest 252-day volatility. Rank them by 12-1 return (price 21 sessions ago divided by price 252 sessions ago). Hold 30, equal weight. Rebalance quarterly at the end of March, June, September and December. Keep a holding while it stays in the 100 and in the top 50.
- **Filter:** TF off means all cash. On return, buy the current top 30.
- **Feasibility:** easy. Most gains are short term at 20.8%.
- **Loses when:** leadership turns quickly, or TF whipsaws.
- **Kill:** Sharpe no better than E3 with the same TF rule. Then momentum adds nothing.
- **Correlation to others:** 0.8 with E3, 0.8 with E6.

### E6. Risk-adjusted momentum 30, with trend filter
- **Why it pays:** underreaction to news, then herding.
- **Rules:** top 200. Score is the average of two z-scores: 6-month and 12-month return, each skipping the last 21 sessions and divided by 252-day volatility. Hold 30, equal weight, keep until rank passes 60.
- **Timing:** two half-size tranches, one rebalanced June and December, one March and September, to reduce date luck.
- **Filter:** TF off means all cash. On return, each tranche buys the current top 30.
- **Evidence limit:** NSE finds semi-annual rebalancing slightly better than quarterly over long periods [8]. Live large-cap excess return is about -1.4 points a year over 5 years.
- **Loses when:** sharp reversals, as in 2022 and 2025.
- **Kill:** no excess over the equal-weight top 200 with the same TF rule in 2019-2026.
- **Correlation to others:** 0.8 with E5, 0.85 with E7.

### E7. 52-week high, mid-size names, with trend filter
- **Why it pays:** investors anchor on the old high and are slow to pay more, so good news is absorbed late.
- **Rules:** ranks 101-500. Score is adjusted close divided by the highest adjusted high of 252 sessions. Break ties by 12-1 return. Hold 30, equal weight, monthly rebalance, keep until rank passes 90. TF off means all cash.
- **Feasibility:** Rs 3.3 lakh orders are fine under the 1% cap. Costs of roughly 3-4 points a year are the main threat.
- **Loses when:** mid-size stocks reverse together and exits hit circuits.
- **Kill:** excess return disappears with doubled slippage, or correlation with E6 above 0.9 with no better Sharpe.

### E8. Turn-of-month ETF
- **Why it pays:** salary, SIP and institutional cash arrives around month-end.
- **Rules:** buy NIFTYBEES at the close of the second-last session of each month. Sell at the close of the third session of the next month. Liquid fund otherwise.
- **Timing:** the calendar is known in advance, so this is not look-ahead.
- **Costs:** 12 round trips cost about 2 points a year with ETF slippage. All gains are short term.
- **Loses when:** a fall lands inside the window, or flows are now anticipated.
- **Kill:** average window return not above other days at t = 2 over 2010-2022, or net return no better than cash.
- **Correlation to others:** low, 0.2-0.4. That is its main appeal.

### E9. High-volume jump drift
- **Why it pays:** prices may under-react to important news. A price and volume jump stands in for the news itself.
- **Rules:** top 500. Event: day return minus NIFTY return of at least 5%, volume at least 3 times its 60-day average, close in the top quarter of the day's range, not locked at the circuit. Buy next day. Hold 60 sessions, then sell. Up to 20 positions of 5%; if events exceed free slots, take the highest volume ratio.
- **Data:** bhavcopy only. No earnings dates needed.
- **Loses when:** the jump was an overreaction or manipulation.
- **Kill:** average 60-day return after events, net of costs, not above matched non-event stocks in 2010-2018.
- **Correlation to others:** 0.5-0.6 with E6 and E7.
- **Evidence limit:** Indian support is weak for good news. The 60-session hold is the usual drift window, chosen from general knowledge.

## 6. The 15% drawdown limit

**Why the target and the limit conflict.** With cash at 6%, earning 15% needs 9 points of excess return.
At the 8% volatility this limit allows, that is a Sharpe of 1.1. Earning 30% needs a Sharpe of 3.
No long-only Indian equity evidence I found supports either.

Synthetic simulation (my own; fat tails, clustered volatility, no market data), 8-year horizon, true Sharpe 0.6:

| Portfolio volatility | Median max drawdown | 1-in-10 bad case | Chance of breaching 15% |
|---|---|---|---|
| 6% | 8% | 14% | 7% |
| 8% | 11% | 19% | 24% |
| 10% | 14% | 24% | 46% |
| 12% | 18% | 29% | 69% |
| 15% | 23% | 37% | 90% |

**A mix that can stay near 15%:**

| Sleeve | Weight | Assumed crash loss | Contribution | Assumed return |
|---|---|---|---|---|
| Low-volatility stocks (E3) | 15% | -45% | -6.8 | 12.5% |
| Trend-gated momentum (E5 or E6) | 15% | -25% | -3.8 | 13% |
| Five-ETF trend (E2) | 30% | -12% | -3.6 | 10.5% |
| Gold | 15% | -10% | -1.5 | 8% |
| Liquid fund | 25% | +5% | +1.3 | 5.5% |
| **Total** | 100% | | **about -14** | **about 9.5%** |

- **Cost of the limit:** about 2-4 points a year against fully invested low-volatility or momentum stocks.
- **Trend filter:** the cheapest protection in long bear markets. It does little in a sudden crash like March 2020 and loses in V-shaped recoveries.
- **Futures hedge:** same protection as the filter, better tax on the stocks, but coarse lots.
- **Puts:** a 3-month NIFTY put 5% below market costs about 0.75-1.0% a quarter at 15-17% implied volatility, by Black-Scholes. That is 3-4% a year in premium, too much to hold always. I found no Indian study of the net drag.
- **Gold:** useful but not guaranteed. Its long Indian history includes a very strong recent run.
- **Portfolio stop:** cutting risk by half at -10% limits the tail but locks in losses. It should be a risk manager's rule, not part of a strategy test.

## 7. Rejected ideas

| Idea | Reason |
|---|---|
| Unfiltered momentum indices | Drawdowns of 68-73% in 2008 |
| Quality or value factors | Need point-in-time fundamentals, which we lack |
| Alpha 50 style (high past alpha) | Highest volatility, 12.0% a year live over 5 years |
| Sector rotation | Studies end around 2013; no point-in-time sector map; sector ETFs are thin |
| Weekly reversal | About 0.45% round-trip cost against a small gross effect |
| Post-earnings drift with real dates | Historic result timestamps not confirmed as free and complete; E9 is the proxy |
| Nifty additions | Gains reverse within 60 days |
| Nifty deletions | A handful of events a year; cannot be tested with confidence |
| Buyback tenders | Rs 2 lakh eligibility cap; negligible on Rs 1 crore |
| IPO listing gains | Allotment is a lottery and cannot be simulated from bhavcopies |
| Buying recent IPOs | Long-run underperformance |
| Micro and small-cap illiquidity | Circuits, manipulation and exit risk; backtests flatter it |
| Volatility targeting as a return source | Weak real-time evidence |
| Two-asset dual momentum (Nifty or gold) | All-in switching; E2 covers the idea with less concentration |
| Silver ETF | History starts in 2022 |
| MON100 on its own | Premium risk and concentration |

## 8. Notes for the back tester

- E5, E6 and E7 share one filter and will fail together. Count them as one bet when allocating.
- Log the unfiltered version of E5 to E7 as separate trials, so the filter's contribution is visible.
- Eight years gives a standard error of about 0.35 on a Sharpe ratio. Differences of 0.2 between candidates mean nothing.
- The 252-day look-back uses up 2010, so stock strategies start in 2011.
- LIQUIDBEES, GOLDBEES and split-adjusted ETF series need a check before use.

## 9. Not confirmed

- NSE's own STT page did not respond; STT comes from a broker page and news.
- I did not read the Finance Act 2026 text; tax rates come from an AMC table that cites it.
- Current liquid fund yield, and whether STT applies to MON100.
- Whether the overseas limit has been eased. The December premium collapse is unexplained in the source.
- Full text of Lalwani, the 52-week-high paper and the Conservative Formula; I used abstracts or summaries.
- Drawdowns for several NSE factor indices.
- Any survivorship-free Indian test of momentum with a 200-day filter.
- Correlations in section 5 are estimates, not measurements.

## 10. Sources

1. https://www.niftyindices.com/Factsheet/Factsheet_Nifty200_Momentum30.pdf
2. https://www.niftyindices.com/Index_Dashboard/Index_Dashboard_NOV2026.pdf
3. https://www.niftyindices.com/Factsheet/Factsheet_NiftyMidcap150Momentum50.pdf
4. https://www.niftyindices.com/Factsheet/FactsheetNifty500Momentum50.pdf
5. https://www.niftyindices.com/Factsheet/Factsheet_Nifty_Alpha50.pdf
6. https://www.niftyindices.com/Factsheet/Factsheet_nifty_Low_Volatility50.pdf
7. https://www.niftyindices.com/Factsheet/Factsheet_Nifty500LowVolatility50.pdf
8. NSE momentum whitepaper, April 2026: https://www.niftyindices.com/docs/default-source/indices/nifty200-momentum-30/momentum-strategy-whitepaper_2026.pdf
9. https://www.smallcase.com/blog/factor-investing-india-nifty-factor-indices/
10. https://www.niftyindices.com/Factsheet/Factsheet_NIFTY_Alpha_Low-Volatility_30.pdf
11. https://www.niftyindices.com/Factsheet/Factsheet_NIFTY_Alpha_Quality_Low-Volatility_30.pdf
12. https://www.niftyindices.com/Factsheet/ind_nifty50.pdf
13. Nifty 50 drawdown, from [16]. 13b. https://samasthiti.substack.com/p/indian-edition-of-the-dual-momentum
14. Lalwani 2022: https://doi.org/10.24135/afl.v11i.604
15. Agarwalla, Jacob, Varma, IIM-A WP 2013-09-05, tables 4 and 5: https://iima.ac.in/sites/default/files/rnpfiles/1970004922013-09-05.pdf
16. https://freefincal.com/is-indian-momentum-investing-just-a-liquidity-illusion/
17. Joshipura, Applied Finance Letters (search summary only; which of the two links is which paper was not checked): https://ojs.aut.ac.nz/applied-finance-letters/article/download/32/31
18. Applied Finance Letters, volatility as a value proxy (search summary only): https://ojs.aut.ac.nz/applied-finance-letters/article/download/65/63
19. https://freefincal.com/does-factor-investing-outperformance-fail-for-high-turnover-stocks/
20. Blitz and van Vliet 2018, summary: https://www.cxoadvisory.com/size-effect/simple-volatility-payout-momentum-stock-strategy
21. https://freefloat.substack.com/p/tactical-allocation
22. Zakamulin 2014: https://link.springer.com/article/10.1057/jam.2014.25
23. FundsIndia via Business Today: https://www.businesstoday.in/personal-finance/story/can-adding-gold-and-debt-to-equities-boost-long-term-returns-while-reducing-portfolio-drawdowns-561126-2026-10-13
24. SSRN 4587697: https://www.scribd.com/document/694152012/SSRN-id4587697
25. Satish and Bheemanagouda 2023: https://ideas.repec.org/a/rfb/journl/v15y2023i2p101-118.html
26. Post-earnings studies (search summaries only): https://repository.iimb.ac.in/handle/2074/17935 and https://doaj.org/article/87e3876b62064fada464d08f36bdb960
27. https://nsearchives.nseindia.com/content/research/res_paperfinal223.pdf and https://ideas.repec.org/a/bes/jnlbes/v15y1997i3p379-86.html
28. Chhatwani 2020: https://i-scholar.in/index.php/jcar/article/view/206932
29. https://www.business-standard.com/article/markets/sebi-reserves-15-for-small-investors-in-share-buybacks-112020800066_1.html ; the reservation remains in SEBI's regulations as amended to July 2026: https://www.sebi.gov.in/sebi_data/attachdocs/jul-2026/1784895062551.pdf
30. Kumar and Sahoo 2021: https://www.emerald.com/insight/content/doi/10.1108/PAR-09-2020-0149/full/html
31. Cederburg et al. 2020: https://www.lehigh.edu/~xuy219/research/COWY.pdf
32. https://zerodha.com/charges/
33. https://support.zerodha.com/category/account-opening/resident-individual/ri-charges/articles/how-is-the-securities-transaction-tax-stt-calculated
34. https://support.zerodha.com/category/account-opening/charges-at-zerodha/articles/stt-etfs
35. ICICI Prudential AMC, FY 2026-27: https://www.icicipruamc.com/blob/knowledgecentre/tax_reckoner/Tax%20Reckoner%202026-27.pdf
36. https://www.businesstoday.in/markets/story/buyback-tax-how-india-changed-the-rules-three-times-in-18-months-and-what-investors-need-to-know-553004-2026-09-03
37. https://rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=64220
38. https://www.multibagg.ai/market-pulse/articles/mon100-premium-narrows-nav-gap-cmxawcu9s001e2rpnm2o0joj8
39. https://portal.amfiindia.com/DownloadNAVHistoryReport_Po.aspx?mf=55&frmdt=23-Nov-2026&todt=27-Nov-2026
40. https://www.wrightresearch.in/blog/what-history-tells-us-about-indian-stock-market-corrections/ and https://www.businesstoday.in/markets/trending-stocks/story/sensex-nifty-lose-from-record-highs-within-a-year-analysts-turn-cautious-558827-2026-09-30
