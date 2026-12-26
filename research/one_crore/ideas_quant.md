# Quant candidates for the ₹1 crore book (futures, hedged options, trend, intraday)

Written 2026-12-26, before any backtest. No strategy return was computed from local data. The only local
file read was the 24-Dec-2026 F&O bhavcopy, for lot sizes, prices, liquidity and roll levels.
Labels: **[S]** read in the source; **[2]** secondary source or search abstract only; **[M]** from memory, not
opened this session; **[A]** my arithmetic or judgement.

## 1. Bottom line

- Nine candidates. None has evidence strong enough to expect a net Sharpe above about 0.5 on its own.
- Five sleeves at Sharpe 0.4 with average correlation 0.2 combine to about 0.67. At 10% volatility plus
  about 6% on cash (assumed), that is **about 12–13% a year before tax, with an expected worst drawdown of about
  15% over eight years** [A]. The 15–30% target therefore sits at or above the top of what this evidence supports
  inside a 15% drawdown. More leverage raises return and drawdown together.
- STT decides the shortlist. A NIFTY futures round trip costs about 8 bps, so anything that trades daily starts
  about 20% a year behind. Slow signals and options survive the arithmetic; intraday futures do not.
- Published factor evidence has faded. NSE's momentum indices beat their parent indices by 3–6 points a year since 2005
  ([NSE whitepaper](https://www.niftyindices.com/docs/default-source/indices/nifty200-momentum-30/momentum-strategy-whitepaper_2026.pdf) [S]), but over the last five years Nifty200 Momentum 30 returned
  9.12% a year against 9.02% for NIFTY 50 (price returns to Nov 2026) [S: [momentum](https://www.niftyindices.com/Factsheet/Factsheet_Nifty200_Momentum30.pdf),
  [NIFTY 50](https://www.niftyindices.com/Factsheet/ind_nifty50.pdf)].

## 2. Ranking: chance of surviving honest out-of-sample testing at ₹1 crore

"Chance" is my subjective probability of meeting the charter's tests. All figures are after cost, before tax.
"Excess" is over cash.

| # | Candidate | Chance | Net Sharpe | Excess/yr | Max DD | Corr. to NIFTY |
|---|---|---|---|---|---|---|
| 1 | C1 Multi-asset ETF trend | 50% | 0.4–0.5 | 3–4% | 10–14% | 0.4–0.5 |
| 2 | C2 Trend-gated, vol-targeted NIFTY futures | 45% | 0.3–0.45 | 3–4.5% | 12–18% | 0.65–0.75 |
| 3 | C3 Monthly NIFTY put credit spread | 40% | 0.3–0.5 | 2–3% | 8–14% | 0.5–0.6 |
| 4 | C4 Turn-of-month NIFTY futures | 30% | 0.2–0.4 | 1.5–3% | 8–14% | 0.4–0.45 |
| 5 | C5 Winners long, NIFTY futures short | 30% | 0.2–0.35 | 2–3% | 12–20% | about 0 |
| 6 | C6 Low-beta minus high-beta stock futures | 25% | 0.2–0.35 | 2–4% | 15–20% | -0.1 to 0.1 |
| 7 | C7 Volume-shock drift, stock futures | 20% | 0.1–0.3 | 1–3% | 10–18% | about 0 |
| 8 | C8 Long-short momentum, stock futures | 20% | 0.1–0.3 | 1–4% | 20–30% | -0.2 to 0.1 |
| 9 | C9 Intraday NIFTY trend via debit spreads | 10% | below 0.2 | about 0 | 10–15% | about 0 |

The Sharpe, return and drawdown ranges are shaded estimates [A], not quotes from any paper.

## 3. Rules and costs, as of December 2026

### Confirmed

| Item | Current rule | Source |
|---|---|---|
| STT, futures | 0.05% on sell (was 0.02%), from 1 Apr 2026 | [Zerodha bulletin](https://zerodha.com/marketintel/bulletin/445377/revision-in-stt-securities-transaction-tax-from-1st-april-2026) [S] |
| STT, options | 0.15% of premium on sell; 0.15% of intrinsic value if exercised | same [S] |
| STT, delivery | Unchanged by Budget 2026 [2]; 0.1% on each side [M] | [ELP note](https://elplaw.in/wp-content/uploads/2026/02/Budget-Buzz-Capital-Markets-Increase-in-STT-in-FO-Segment.pdf) |
| NSE charges | Cash 0.00307%, futures 0.00183%, options 0.03553% of premium, each side | [Zerodha](https://support.zerodha.com/category/account-opening/resident-individual/ri-charges/articles/exchange-transaction-charges) [S] |
| Index lots | NIFTY 65, BANKNIFTY 30, FINNIFTY 60, MIDCPNIFTY 120, NIFTYNXT50 25 | 24-Dec-2026 bhavcopy [S] |
| Expiries | On NSE only NIFTY has weeklies; expiry must be a Tuesday or Thursday, NSE uses Tuesday, earlier on a holiday (Jan 2027 monthly is Mon 25 Jan) | bhavcopy [S]; [Business Standard](https://www.business-standard.com/markets/news/sebi-limits-equity-derivatives-expiry-to-tuesdays-and-thursdays-125052601285_1.html) [2] |
| Expiry-day margin | Extra 2% ELM on short options on their expiry day | [Zerodha](https://zerodha.com/z-connect/business-updates/sebis-new-rules-for-index-derivatives-heres-whats-changing) [S] |
| Calendar spreads | No margin offset on expiry day: index since Feb 2025, single stocks from May 2026 | [SEBI, 5 Feb 2026](https://www.sebi.gov.in/sebi_data/attachdocs/feb-2026/1770288869049.pdf) [S]; index date from Zerodha |
| Close and settlement | From 7 Dec 2026: closing auction 15:30–15:40; derivatives trade to 15:45; expiring index contracts stop at 15:30; expiry settles on the last-30-minute VWAP | [TaxGuru on SEBI, 15 Oct 2026](https://taxguru.in/sebi/sebi-revises-closing-auction-timings-derivatives-settlement-rules-december-2026.html) [S] |
| Pledge haircuts | NIFTYBEES 8%, LIQUIDBEES 8%, LTGILTBEES 8%, GOLDBEES 14%, MON100 11% | [FYERS, 26 Dec 2026](https://fyers.in/haircut/etfs) and [page 2](https://fyers.in/haircut/etfs?page=2) [S] |
| 50% cash rule | At least half of F&O margin in cash or equivalents. Liquid and gilt ETFs count as cash; NIFTY, gold and NASDAQ ETFs do not | same broker page [S] |
| Retail algos | Up to 10 orders a second per exchange needs no strategy registration; static IP mandatory; orders tagged | [NSE circular INVG67858](https://nsearchives.nseindia.com/content/circulars/INVG67858.pdf) [S]; live from 1 Apr 2026 [2: [FYERS](https://support.fyers.in/portal/en/kb/articles/what-are-the-new-sebi-rules-for-retail-algo-trading-from-april-01-2026)] |

Before the 7 December revision, the closing auction that began on 3 August 2026 set the expiry settlement price
([Outlook Business](https://www.outlookbusiness.com/markets/sebi-reworks-closing-auction-weeks-after-launch-ends-its-say-in-derivatives-settlement) [S]).
Expiry settlement has therefore had three regimes in 2026, so expiry-day effects have almost no usable history.

### Not confirmed

- **50% cash rule**: found on a broker page only, not in an NSE Clearing or SEBI text.
- **2% ELM on hedged spreads**: the source does not say whether a protected short leg is exempt. Assume it is charged.
- **Margins**: one broker example gives ₹1.86 lakh per NIFTY lot (11.4%) in Nov 2026 [2]. Stock-futures margin (I assume
  20–25%) and spread margins were not verified. Check a live margin calculator.
- **Weekly expiries**: no December 2026 measure ending them was found; the search was mostly blogs, so that is weak comfort.
- **Tax**: LTCG 12.5% unchanged and STCG 20% [2]. F&O as business income, loss set-off and the gold-ETF holding period
  were not confirmed.
- **Stamp duty** (0.002% futures, 0.003% options, on buys) comes from a secondary changelog [2].
- **Market-order limits for API users**: not found.

### What this costs at ₹1 crore [A]

Assumes ₹20 an order, 18% GST, and slippage per side of 1 bp (NIFTY, BANKNIFTY), 2 bps (MIDCPNIFTY), 4 bps (stock futures).

| Contract | One lot | Round trip | Rolling monthly for a year | Round trip every day |
|---|---|---|---|---|
| NIFTY (Jan) | ₹16.5 lakh | 7.9 bps | 0.95% | 20% a year |
| BANKNIFTY (Jan) | ₹19.0 lakh | 7.9 bps | 0.95% | 20% a year |
| MIDCPNIFTY (Jan) | ₹17.1 lakh | 9.9 bps | 1.2% | 25% a year |
| Median stock future | ₹6.35 lakh | 14.4 bps (22.4 at double slippage) | 1.7% | 36% a year |

- 218 stock futures trade. Lot values run from ₹2.55 to ₹14.3 lakh, with quartiles of ₹5.1 and ₹7.9 lakh. A book of
  15–16 one-lot positions fits; finer weighting does not.
- **Long futures pay about 7% a year in financing.** The Nifty 50 Futures TR index returned -6.63% over one year against
  +0.82% for NIFTY TRI, and 2.82% against 10.29% a year over five years [S: [futures](https://www.niftyindices.com/Factsheet/Factsheet_Nifty_Futures.pdf)].
  The gap suggests the futures index excludes interest on collateral; the factsheet does not say.
- If collateral earns about 6%, a leveraged long therefore loses 1–1.5% a year against owning the ETF, and a short gains it.

### Does pledging make capital earn twice?

Partly. ₹50 lakh in liquid or gilt ETFs plus ₹50 lakh in NIFTY or gold ETFs supports far more margin than this book needs.
But the second return is leverage: the futures price already charges the financing above. The real gain is not leaving
margin idle. Futures losses must be paid in cash [M], so keep at least ₹10 lakh unpledged. Treat pledging as plumbing for
C2–C8, not as a strategy.

## 4. Conventions for every candidate

- Signals use data to the close of day t and trade at the open of t+1. Calendar-only rules (C4) may trade at the close.
- Universe is whatever was listed that day in the bhavcopy. Adjust for splits, bonuses and dividends; check the
  GOLDBEES and NIFTYBEES unit splits.
- Take expiry dates from the contract file, never from a weekday rule.
- Roll futures at the close two trading days before expiry. Hold no stock future into expiry (physical settlement).
- **Whole lots at today's scale:** historical lots were far smaller, so round exposure to today's share of capital:
  16.5% for a NIFTY lot and 6.35% for a stock lot. Otherwise the past looks more tradable than the present.
- Each candidate is specified as a standalone ₹1 crore book. Unused cash earns the liquid-fund rate, reported separately.

## 5. Candidates

### C1. Multi-asset ETF trend

- **Why it pays:** investors under-react and then herd; hedgers and rebalancers take the other side. Gold, US equity and
  Indian bonds also diversify NIFTY.
- **Evidence:** trend worked across 67 markets since 1880, with drawdowns up to about 25% ([Hurst et al.](https://fairmodel.econ.yale.edu/ec439/hurst.pdf) [2]).
  A re-examination finds the statistical case unreliable (Huang et al., [summary](https://buttondown.com/mdickens/archive/contra-time-series-momentum-is-it-there/) [2]).
  A forum test put the correlation of NIFTY and gold trend returns near 0.04 ([TradingQnA](https://tradingqna.com/t/trend-following-in-india-part-3-nifty-gold-strategy/188767) [2]).
- **Universe:** NIFTYBEES, GOLDBEES, MON100, LTGILTBEES. An asset joins 12 months after listing.
- **Signal:** at month-end, hold an asset if its 12-month total return beats the liquid fund's over the same 12 months.
- **Sizing:** inverse 60-day volatility across held assets, scaled to 8% portfolio volatility on the 60-day covariance, with
  total weight capped at 100%. The remainder goes to a liquid ETF.
- **Execution:** monthly, next-day open.
- **Data:** cash bhavcopy, plus Yahoo for adjusted prices.
- **Capital:** fully funded, no lot constraint, no margin.
- **Loses when:** markets chop sideways, all assets fall together, or a trend snaps back between month-ends.
- **Kill it if:** net Sharpe for 2019–2026 is below 0.3, or it fails to beat static equal-risk holdings of the same four
  assets, or the result vanishes when any one asset is removed.
- **Bias warning:** gold and NASDAQ are chosen in 2026, after strong runs. Show results without each. MON100 can trade away
  from its asset value, so use traded prices.
- **Correlation:** C2 0.5, C3 0.3, others below 0.2.

### C2. Trend-gated, volatility-targeted NIFTY futures

- **Why it pays:** it is mostly the equity premium. Cutting size when volatility rises helps because volatility clusters
  and falls coincide with it. The other side is investors forced to hold or sell in stress.
- **Evidence:** volatility targeting lifted US equity Sharpe from 0.40 to 0.48–0.51 ([Harvey et al., summary](https://alphaarchitect.com/2019/05/22/volatility-targeting-improves-risk-adjusted-returns/) [2]).
  Across 103 portfolios, managed versions won only 53 times and usually lost in real time ([Cederburg et al.](https://alphaarchitect.com/does-portfolio-timing-based-on-volatility-signals-outperform-buy-and-hold/) [2]).
  Indian stocks show strong time-series momentum with occasional severe losses, 1996–2020 ([Singh et al.](https://ideas.repec.org/a/eme/jefasp/jefas-08-2021-0159.html) [S]).
- **Signal:** at month-end, long if NIFTY TRI's 12-month return beats the liquid fund's; otherwise flat. No shorts.
- **Sizing:** exposure = 10% ÷ annualised EWMA volatility (decay 0.94), capped at 1.5× capital, checked every Friday, and
  changed only when the target moves by a full lot.
- **Execution:** next-day open; monthly roll.
- **Data:** futures bhavcopy and NIFTY TRI.
- **Capital:** at 14% volatility the target is ₹71 lakh, or 4 lots, needing about ₹7.5 lakh margin. Collateral in liquid
  and gilt ETFs.
- **Loses when:** a crash comes from a calm uptrend, a V-shaped recovery is missed, or a flat market bleeds financing.
- **Kill it if:** it does not beat a constant NIFTY holding of equal average exposure on both Sharpe and drawdown. Without
  that, it is only beta and an ETF is cheaper.
- **Correlation:** C1 0.5, C3 0.5, C4 0.3.

### C3. Monthly NIFTY put credit spread

- **Why it pays:** hedgers and lottery buyers overpay for downside options. The seller holds crash risk others will not.
- **Evidence:** for Nifty options in 2017–2020 the seller's premium was mainly a reward for overnight risk
  ([Bhat et al. 2024](https://ideas.repec.org/a/wly/jfutmk/v44y2024i8p1320-1337.html) [2]), which favours holding for weeks over
  day-trading. One study rejects a priced variance premium in India ([Sankar et al. 2020](https://econpapers.repec.org/RePEc:eee:reveco:v:70:y:2020:i:c:p:321-334) [2]).
  In the US the short-volatility part of covered calls had a Sharpe near 1.0 but under 10% of the risk
  ([Israelov and Nielsen](https://rpc.cfainstitute.org/research/financial-analysts-journal/2015/covered-calls-uncovered) [2]).
  In FY26, 88% of individual F&O traders lost money [2]; the few who mainly sold options had a median return of only +1%
  ([SEBI, Aug 2026](https://www.sebi.gov.in/sebi_data/attachdocs/aug-2026/1787233601328.pdf) [S]).
- **Entry:** at the close of the first trading day after monthly expiry, in the next monthly expiry. Sell the put nearest
  delta -0.25 and buy the put nearest -0.10 (Black-Scholes at each option's own implied volatility). Strikes are multiples of
  100 with volume that day.
- **Exit:** close both legs at the close of the day before expiry. This avoids the 2% ELM and settlement-regime risk. No stop.
- **Sizing:** total maximum loss of 6% of capital per cycle, rounded down. Two full losses in a row cost 12%.
- **Data:** option bhavcopy 2010–2026; minute chains 2020–2026 to check fills.
- **Capital:** illustration from 24 Dec: the Jan 24,500/23,500 put spread takes in ₹4,524 a lot against a ₹60,476 maximum
  loss. Ten spreads risk ₹6 lakh. Costs with 1 point of slippage a leg are about 8% of the credit.
- **Loses when:** NIFTY falls 4–8% within a month. Losses are far larger than wins and arrive with every other long-equity sleeve.
- **Kill it if:** it does not beat a NIFTY futures position of the same average delta, or 2x slippage removes the profit,
  or all the profit comes from months after a volatility spike.
- **Versus in-house work:** monthly rather than weekly, puts only, no stop, and a sample that adds 2010–2019.
- **Correlation:** C2 0.5, C1 0.3, C4 0.3.

### C4. Turn-of-month NIFTY futures

- **Why it pays:** salaries, SIPs and institutional flows cluster at month-end. Sellers provide liquidity to them.
- **Evidence:** returns around the turn of the month were significantly higher on Nifty 50, Sensex and small-cap indices from
  April 2007 to February 2023, more so in small caps, with domestic institutions trading more near month-end
  ([Satish and Bheemanagouda](https://ideas.repec.org/a/rfb/journl/v15y2023i2p101-118.html) [S, abstract]). No size is given
  there. A second study covers the same effect without stating its result in the abstract
  ([Tadepalli et al.](https://ideas.repec.org/a/sae/busper/v10y2022i1p9-26.html) [S]).
- **Entry:** buy at the close of the second-last trading day of the month, in the contract expiring next month.
- **Exit:** sell at the close of the third trading day of the new month. This is the standard (-1, +3) window [M: McConnell and Xu].
- **Sizing:** 100% of capital, or 6 lots; margin about ₹11 lakh. Same size every month.
- **Data:** futures bhavcopy and the trading calendar.
- **Costs:** 12 round trips, about 0.95% a year.
- **Loses when:** a market fall lands in the window (March 2020), or the flow is anticipated and front-run.
- **Kill it if:** the window's mean daily return is not above that of other days with t of at least 1.5 in the build period, or
  the difference is not positive in both later periods.
- **Correlation:** C2 0.3, C3 0.3; exposed about 20% of days.

### C5. Winners long, NIFTY futures short

- **Why it pays:** slow reaction to news. In India the profit has come mainly from winners, not from shorting losers
  ([Maheshwari and Dhankar](https://emerald.com/insight/content/doi/10.1108/JAMR-11-2015-0081/full/html) [2]), so the index is a cheaper short
  than loser futures, and the short earns the futures premium.
- **Evidence:** NSE reports a 3–6 point annual gap over parent indices since 2005, with deeper drawdowns
  ([NSE whitepaper 2026](https://www.niftyindices.com/docs/default-source/indices/nifty200-momentum-30/momentum-strategy-whitepaper_2026.pdf) [S]).
  Against NIFTY 50 the five-year gap is close to zero (section 1).
- **Universe:** the 200 stocks with the highest 6-month median traded value on the date, with 13 months of history.
- **Signal:** average z-score of 12-month and 6-month return, each skipping the latest month and divided by 1-year daily volatility.
- **Portfolio:** top 30, equal weight, ₹65 lakh. Short NIFTY futures equal to the portfolio's 1-year daily beta × ₹65 lakh,
  to the nearest lot (about 4). ₹35 lakh stays in a liquid ETF for margin and daily settlement.
- **Execution:** stocks each June and December at next-day open; hedge checked monthly.
- **Data:** cash and futures bhavcopies.
- **Capital:** about ₹2.2 lakh a stock; margin about ₹7.5 lakh.
- **Loses when:** momentum crashes after a market turn, or mid-caps lag NIFTY. The hedge covers beta, not size.
- **Kill it if:** excess over cash is not positive in both 2019–2022 and 2023–2026, or it disappears when hedged with
  MIDCPNIFTY futures, which would show it was only a size bet.
- **Boundary:** the stock analyst owns long-only selection. If their momentum list wins, use it here; the hedge is the contribution.
- **Correlation:** C8 0.6, C6 0 to 0.2, others about 0.

### C6. Low-beta minus high-beta stock futures

- **Why it pays:** investors who cannot borrow bid up high-beta stocks. This book sells to them.
- **Evidence:** a betting-against-beta factor earned 1.70% a month in India with a Sharpe of 0.86, before costs, on all BSE
  stocks to mid-2013 ([IIMA, Agarwalla et al.](https://iima.ac.in/sites/default/files/rnpfiles/5848695332014-07-01.pdf) [S]). A later study finds the premium very small and
  easily erased by costs ([Rakhyani 2021](https://ideas.repec.org/a/spr/decisn/v48y2021i2d10.1007_s40622-021-00278-6.html) [2]). F&O names lack the small, illiquid tail that
  probably drove the first result.
- **Universe:** the 150 most-traded stock futures by 3-month median turnover on the date, with a lot value of at most 10% of capital.
- **Signal:** 1-year daily beta to NIFTY, shrunk as 0.6 × beta + 0.4.
- **Portfolio:** month-end; long one lot of each of the 10 lowest-beta names, short one lot of each of the 5 highest.
  Offset the remaining beta with NIFTY futures to the nearest lot.
- **Execution:** next-day open; monthly roll.
- **Data:** cash and futures bhavcopies.
- **Capital:** about ₹95 lakh gross in stocks; margin about ₹19–24 lakh at the assumed 20–25%.
- **Costs:** rolling alone costs about 1.6% of capital a year.
- **Loses when:** junk rallies hard, as after a crash. Longs can cluster in consumer and pharma names.
- **Kill it if:** 2x slippage takes excess return below zero, one sector explains most of the profit, or realised beta exceeds ±0.15.
- **Correlation:** C8 0.2, C5 0 to 0.2, C2 about 0.

### C7. Volume-shock drift in stock futures

- **Why it pays:** large news on heavy volume is absorbed slowly. The other side is traders fading the move, which our own
  spike study found unprofitable after costs.
- **Evidence:** high-volume US stocks outperform over the next month ([Gervais et al. 2001](https://econpapers.repec.org/RePEc:bla:jfinan:v:56:y:2001:i:3:p:877-919) [2]).
  Indian earnings-drift evidence is mixed: supportive for 67 large caps in 2010–2018 ([Cogent 2021](https://doaj.org/article/87e3876b62064fada464d08f36bdb960) [2]),
  contrary for 100 NSE firms in 2014–2018 ([Trends 2020](https://journals.vutbr.cz/index.php/trends/article/view/541) [2]).
- **Universe:** as C6.
- **Signal:** on day t, the return net of beta × NIFTY is at least 3 times its 60-day standard deviation in size, and cash volume is
  at least 3 times its 60-day median. Skip corporate-action days.
- **Trade:** one lot in the direction of the move at the open of t+1; exit at the close 20 trading days later. At most 8 open;
  ties go to the higher volume ratio. Offset net beta with NIFTY futures when it exceeds half a lot.
- **Data:** cash and futures bhavcopies; no earnings calendar needed.
- **Capital:** up to ₹51 lakh gross; margin about ₹10–13 lakh.
- **Costs:** 14–29 bps a trade, including a roll.
- **Loses when:** shocks reverse (block deals, rumours) or arrive together in earnings season.
- **Kill it if:** average net profit per trade has t below 1.5 in the build period, or longs or shorts alone carry it.
- **Honesty note:** 3× and 3× are round numbers I fixed, not published values. Do not tune them.
- **Correlation:** C8 0.2, others about 0.

### C8. Long-short momentum in stock futures

- **Why it pays:** as C5, with losers falling further as holders refuse to sell.
- **Evidence:** Indian momentum profits survive controls for size, value and illiquidity for 1997–2013, but come mainly from winners [2, as C5].
  A 77-stock long-short study for 2015–2024 lost 7.15% a year after costs, even with a biased universe
  ([Vadrevu](https://anirudh-vadrevu.github.io/Quant-Journals/IMMR-Hybrid.html) [2]).
- **Universe:** as C6.
- **Signal:** 12-month return skipping the last month, divided by 1-year volatility.
- **Portfolio:** month-end; long 8, short 8, one lot each. Offset remaining beta with NIFTY futures. If the book's 126-day
  volatility exceeds 12%, cut to 4 and 4.
- **Execution:** next-day open; monthly roll.
- **Data:** cash and futures bhavcopies.
- **Capital:** about ₹1.02 crore gross; margin about ₹20–25 lakh.
- **Loses when:** beaten-down stocks rebound violently, as in 2009.
- **Kill it if:** it does not beat C5. If the short leg adds nothing, drop it.
- **Correlation:** C5 0.6, C6 0.2, C7 0.2.

### C9. Intraday NIFTY trend through debit spreads

- **Why it pays:** option dealers and leveraged products trade with the move late in the day; buyers of that flow earn the drift.
- **Evidence:** across more than 60 futures, the last half hour follows the rest of the day, but the authors ignore trading costs, and no
  Indian contract appears in their list ([Baltussen et al.](https://www3.nd.edu/~zda/intramom.pdf) [S]). A band-breakout rule on SPY made 9.7% a year
  unlevered, Sharpe 1.24, 2007–2024 ([Zarattini et al.](https://alexandria.unisg.ch/server/api/core/bitstreams/a99aba00-f967-49b3-aceb-f544dc386e0b/content) [S]). That is about
  **4 bps a day, half of one NIFTY futures round trip** [A].
- **Why options:** STT falls on premium, not notional. I estimate about 5 bps per unit of delta against 8 for futures [A]. Short Nifty
  options lost money intraday in 2017–2020, so intraday decay may not hurt buyers.
- **Signal:** band = average absolute move from the open to that minute over the previous 14 days, applied above the higher and below
  the lower of today's open and yesterday's close. Check every 30 minutes from 09:45 to 14:45. Go long above the band, short below.
- **Trade:** buy the first in-the-money call (or put) and sell the strike 300 points further out, in the nearest weekly with at
  least 2 days left, at the next minute's price.
- **Exit:** when price re-enters the band or crosses the day's average price, else 15:15. The index has no volume, so a simple average
  replaces the paper's VWAP.
- **Sizing:** 0.75% of capital in premium per trade, about 6 spreads.
- **Data:** NIFTY 1-minute candles and minute chains, 2020-01 to 2026-03. The new market hours are untested.
- **Loses when:** days reverse, which is most days; the SPY rule won on 43%.
- **Kill it if:** net profit per trade is not positive at 1 point of slippage a leg. One run only.
- **Correlation:** about 0 to all; it may help on crash days.

## 6. Estimated correlations [A]

| | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 |
|---|---|---|---|---|---|---|---|---|
| C2 | 0.5 | | | | | | | |
| C3 | 0.3 | 0.5 | | | | | | |
| C4 | 0.2 | 0.3 | 0.3 | | | | | |
| C5 | 0.1 | 0 | 0 | 0 | | | | |
| C6 | 0 | 0 | 0 | 0 | 0.1 | | | |
| C7 | 0 | 0 | 0 | 0 | 0.1 | 0 | | |
| C8 | 0.1 | 0 | -0.1 | 0 | 0.6 | 0.2 | 0.2 | |
| C9 | 0 | 0 | -0.1 | 0 | 0 | 0 | 0 | 0 |

In a crash C1–C4 fall together. Size those four as one risk bucket, not four.

## 7. Considered and rejected

| Idea | Why not |
|---|---|
| Overnight-only long NIFTY futures | A daily round trip costs about 20% a year; the reported overnight edge is unverified and far smaller |
| Selling options only overnight | Premium is real, but reported as unprofitable after costs ([summary](https://harbourfrontquant.substack.com/p/volatility-risk-premium-is-a-reward) [2]) |
| Opening-range breakout on index futures | 8 bps a trade, and only blog evidence for India; C9 is the cheaper test of the same idea |
| Cash-futures arbitrage | Median one-month stock roll was 63 bps on 24 Dec against about 33 bps to enter and deliver, leaving less than cash [A]. Arbitrage funds made 6.7% over one year ([Arthgyaan](https://arthgyaan.com/funds/categories/arbitrage-hybrid-funds) [2]): a cash substitute, not a strategy |
| Futures calendar spreads | No evidence found of an edge; two extra legs and no expiry-day margin offset |
| Stock-futures basis as a signal | 0.057% a day between extreme groups, and only same-day ([Pathak et al.](https://repository.essex.ac.uk/24174/) [S]/[2]); costs exceed it |
| Weekly stock reversal | A 14 bps round trip each week; a NIFTY 50 weekly test lost after costs ([Marketcalls](https://www.marketcalls.in/python/short-term-reversal-on-nifty-50-a-backtest-in-python.html) [2]) |
| Covered call on a NIFTY ETF | Same payoff as a short put, so it duplicates C3 with more unpaid equity-timing risk |
| Collar on a NIFTY ETF | Buys the expensive option; holding less NIFTY cuts risk more cheaply |
| Expiry-day and expiry-week trades | Indian evidence conflicts, and settlement rules changed twice in 2026 |
| BANKNIFTY option selling | 89 of 89 in-house variants failed; monthlies only now |
| NIFTY weekly condor | Already tested in-house: t of 1.6 and losing since September 2025 |
| Stock pairs | Already failed in-house; lots too large |
| NIFTY against BANKNIFTY or MIDCPNIFTY momentum | Two or three assets give no breadth |
| Selling single-stock options | Physical settlement, wide spreads, and no intraday data to check fills |
| Index inclusion, F&O ban events | Needs announcement or ban-list history we do not hold |
| Budget and RBI event trades | A handful of events a year; cannot be proven |

## 8. Notes for the back tester and reviewer

- Log nine primary trials. Neighbour runs are sensitivity only and also count towards the Sharpe deflation.
- Test C1–C4 first: cheapest data, best odds. Run C8 only as a comparison with C5, and C9 once.
- Charter costs apply today's STT to all history. Also show actual historical rates; the futures STT rise alone adds 3 bps a round trip.
- NIFTY closing prices from 3 August 2026 come from a new auction. Check C3 and C4 for a break there.
- The final period has been partly seen: the five-year index returns quoted here fall inside it, and they informed my ranking of C5 and C8.
