# What the losses teach

Written 2026-12-26 from the single final run. Code: `losses.py`. Tables: `out/loss_*.csv`.

How to read this:
- "Points" = share of the book's equity gained or lost, added up day by day. 1 point = 1% of the book on that day.
- **Data** means measured from the fills and prices. **Reading** means our interpretation. News links explain timing; they do not prove cause.
- News links were taken from search summaries. We did not read each page in full.
- Daily contributions add up exactly to the saved daily returns of S8 and S11u.
- The untouched data is now spent. Nothing here may be used to change the selected strategies.

## 1. The short version

- **S8 loses in three ways:** a fast market fall before its month-end filter reacts, selling low and buying back higher, and a few single-stock collapses.
- **S11u loses by many small cuts.** It also gets trapped in small stocks that hit their lower price limit day after day.
- **The trend filter is insurance, not a source of profit.** It cost S8 about 1.3 points a year and cut the worst fall from -37% to -20%.
- **S8's 24% a year in 2023-2026 does not look repeatable.** It made 57% a year up to 26 September 2024 and 4% a year after that. Cash made 6.6% in that second stretch.
- **One loss matters more than its size:** Gitanjali Gems (S8, 2013). It had already lost 62% when the rule ordered the sale on 28 June 2013. It then stayed locked at its lower limit until 7 August, and the total loss reached 91%.

## 2. Worst falls

### S8

| Fall | Depth | Sessions down / to recover | NIFTY | Mid-caps | Gold | VIX start / highest |
|---|---|---|---|---|---|---|
| 9 Jan 2018 - 7 Oct 2019 | -20.2% | 427 / 283 | +5% | -28% | +27% | 14 / 29 |
| 17 Jan - 5 May 2022 | -16.8% | 72 / 291 | -9% | -9% | +7% | 17 / 32 |
| 21 Oct - 26 Dec 2016 | -13.9% | 45 / 75 | -9% | -14% | -9% | 14 / 20 |
| 27 Sep - 13 Nov 2024 | -13.3% | 32 / 228 | -10% | -11% | 0% | 12 / 17 |
| 3 Mar - 12 Jun 2015 | -12.1% | 68 / 266 | -11% | -8% | 0% | 15 / 21 |

Where each fall happened, relative to the filter:

| Fall | Before the first switch-off | While in cash | After buying back |
|---|---|---|---|
| 2018-19 | -9.7% | +2.4% | **-13.7%** |
| 2022 | **-13.4%** | +0.3% | -4.2% |
| 2016 | **-13.8%** | never switched off in time | - |
| 2024 | **-13.3%** | never switched off in time | - |
| 2015 | -6.3% | +0.2% | -6.4% |

**1. 2018-19: a hidden mid-cap bear market, plus whipsaw.**
- Data: NIFTY rose 5% while mid-caps fell 28% and small-caps 44%. The filter watches NIFTY, so it kept switching back on.
- Largest losses: Vakrangee -2.6 points, RBL Bank -1.9, Dalmia Bharat, Motherson and Aurobindo -1.2 each. By industry: autos -5.1, financials -4.8.
- Events: the [February 2018 budget brought back long-term capital gains tax](https://www.business-standard.com/article/markets/investors-lose-rs-4-6-trillion-as-sensex-slips-840-points-118020200838_1.html), and mid- and small-caps fell more than 4% on 2 February. The [IL&FS default then hit lenders](https://www.business-standard.com/amp/article/pti-stories/housing-finance-firms-crash-dhfl-sinks-42-118092100736_1.html) in September 2018. Analysts also blamed [high valuations and crowded ownership](https://india.entrepreneur.com/finance/worried-about-the-mid-cap-performance-heres-what-you/335709).

**2. 2022: war, then a surprise rate rise.**
- Data: the loss was spread wide. 84% of the 45 names held lost money. Cement -3.8 points, financials -3.5, IT -3.1.
- Events: the market fell 4.8% when [Russia invaded Ukraine on 24 February](https://www.business-standard.com/amp/article/markets/markets-tank-as-russia-attacks-ukraine-sensex-nifty-plunge-over-4-7-122022500020_1.html). S8 sold on 2 March, bought back on 1 April, and then met the [RBI's surprise rate rise on 4 May](https://www.business-standard.com/amp/article/markets/rbi-shocker-sends-market-into-a-tizzy-benchmark-indices-plunge-2-3-122050500037_1.html).

**3. 2016: demonetisation and the US election.**
- Data: 90% of names fell. Financials -3.9 points, chemicals -2.2. The filter switched off on 30 December, **four days after the low**.
- Events: [the note ban and foreign selling](https://www.business-standard.com/amp/article/markets/100-days-of-demonetisation-markets-recover-lost-ground-117021600219_1.html). NIFTY reached its low of about 7,908 on 26 December.

**4. 2024: record foreign selling at a market top.**
- Data: autos alone cost 4.6 points. The filter switched off on 31 December, seven weeks after the S8 low.
- Events: foreigners sold a [record Rs 94,000 crore in October](https://www.businesstoday.in/amp/markets/market-perspective/story/fpis-pull-out-record-rs-94000-crore-from-equities-in-october-on-attractive-china-valuation-452355-2024-11-03), with [weak company results](https://www.business-standard.com/amp/markets/news/markets-fall-10-from-record-highs-on-fii-outflows-weak-earnings-124111501240_1.html).

**5. 2015: tax notices, a weak monsoon forecast, and whipsaw.**
- Data: half was lost before the switch-off on 30 April. The other half came after buying back on 1 June, one day before the 2 June fall.
- Events: [tax demands on foreign funds](https://www.business-standard.com/amp/article/markets/india-loses-most-favoured-em-tag-in-april-115042900849_1.html) in April, then the [RBI's caution and drought fears](https://www.business-standard.com/amp/article/markets/stocks-on-crash-course-as-sensex-falls-660-points-115060300052_1.html) on 2 June.

COVID is not in S8's worst five. The filter switched off on 28 February 2020 and S8 was in cash during March.

### S11u (no filter)

| Fall | Depth | Sessions down / to recover | NIFTY | Small-caps | Main cause |
|---|---|---|---|---|---|
| 20 Feb - 23 Mar 2020 | -25.7% | 20 / 88 | -37% | -45% | COVID. All 40 names fell. Financials -8.3 points |
| 5 Sep 2024 - 4 Mar 2025 | -24.8% | 124 / 318 | -12% | -24% | Small-cap bear market. 82% of names fell |
| 7 Aug 2015 - 12 Feb 2016 | -19.9% | 127 / 112 | -18% | -26% | Broad fall. Worst day 24 Aug 2015, -9.1% |
| 2 Jan 2011 - 2 Jan 2012 | -18.7% | 248 / 155 | -25% | ranks 101-500: -39% | Bear market plus collapses. Five names cost 10 points |
| 28 Aug - 25 Oct 2018 | -17.3% | 38 / 246 | -14% | -24% | Lender crisis. IT -4.0 points |

- 2020: [the Yes Bank rescue on 6 March hit lenders first](https://business-standard.com/amp/article/markets/financial-shares-tumble-rbl-au-small-indusind-bank-tank-over-14-120030600255_1.html), then COVID.
- 2024-25: [foreign selling, high valuations, weak results](https://www.business-standard.com/amp/markets/stock-market-news/smallcap-stocks-slip-into-bear-market-territory-midcaps-on-brink-125021401834_1.html).
- We did not look up news for the 2011 or August 2015 falls.

### S2b, S1 and S7

| Book | Worst fall | Depth | Cause |
|---|---|---|---|
| S2b | 29 Jan - 23 Mar 2026, **not recovered by 24 Dec 2026** | -10.3% | Gold cost 7.7 points, NIFTY 1.9 |
| S1 | 24 Feb - 23 Mar 2020, recovered in June | -12.5% | Shares -10.9 points, gold -2.4 |
| S1 | 29 Jan - 23 Mar 2026, recovered in August | -9.2% | Gold -6.3 points |
| S7 | 31 Aug 2018 - 19 Mar 2020, recovered in September 2020 | -13.4% | NIFTY -29%, mid-caps -39% |

- **Gold was the biggest single risk in S1 and S2b in 2026.** It fell 24% in India in eight weeks, at the same time as shares. The first drop came with the [new US Fed chair pick on 30 January](https://www.thenationalnews.com/business/markets/2026/01/30/gold-plummets-and-dollar-strengthens-on-trumps-fed-chair-nomination/). In March shares fell on [war, oil and foreign selling](https://www.businesstoday.in/amp/markets/stocks/story/market-carnage-fiis-turn-net-sellers-in-each-session-this-month-trend-reversal-likely-520681-2026-03-16).
- **S2b's profit depends on two sleeves.** Gold gave 27 points and the US ETF 21, out of 62. The US part came almost entirely in 2023-26 (19 points).
- **S2b's small losses are whipsaws:** 37 of 68 closed ETF trades lost money. 20 of the 37 lasted under 65 sessions.
- **S7's hedge cost about 31 log points in 16 years** against the same shares unhedged (S6). Those shares rose during 17 of the 18 hedged spells.

## 3. Trades

| Closed round trips | S8 | S11u |
|---|---|---|
| Number | 775 | 1,834 |
| Win rate | 57% | 51% |
| Average win / average loss | +21.6% / -9.5% | +18.1% / -10.4% |
| Median holding, wins / losses | 124 / 62 sessions | 61 / 23 sessions |
| Worst 5% of trades, share of all losses | 32% | 32% |
| Best 5% of trades, share of all profits | 34% | 37% |
| Best 5% of trades, against net profit | 51% | 70% |
| Losses explained by the wider market falling | 43% | 35% |

Does the profit depend on a few things?
- **Names: moderately.** The ten best names gave 58 of S8's 206 points, and 54 of S11u's 292.
- **Years: yes.** 2014, 2017, 2021, 2023 and 2024 gave 168 of S8's 206 points (82%).
- **Industries: some tilt.** In S8, autos gave 42 points and healthcare 36, together 38% of the total from 25% of the money invested.

### Ten worst trades, S8

| Stock | Held | Return | Points | What happened |
|---|---|---|---|---|
| Gitanjali Gems | Apr - Aug 2013 | -91% | -3.0 | [Gold import curbs](https://www.business-standard.com/amp/article/reuters/gitanjali-s-market-cap-halved-on-gold-measures-113062600388_1.html), [lenders selling pledged shares](https://www.business-standard.com/amp/article/markets/gitanajli-gems-hits-2-year-low-as-lender-invokes-pledge-shares-113070200414_1.html), and a [probe into suspected manipulation](https://www.business-standard.com/article/companies/the-man-who-lost-90-of-his-fortune-twice-113101200647_1.html). Locked at its limit for weeks |
| RBL Bank | Apr - Aug 2019 | -42% | -1.5 | [Warned of bad corporate loans](https://www.business-standard.com/amp/article/markets/cautious-guidance-on-npas-for-fy20-disappoints-rbl-bank-investors-119072000011_1.html) |
| Reliance Power | Jul - Oct 2014 | -36% | -1.1 | Bought after the 2014 election rally. Power shares fell on the [coal-block ruling](https://www.business-standard.com/article/markets/sc-coal-verdict-power-stocks-take-more-beating-114082601152_1.html). Direct cause not confirmed |
| Aurobindo Pharma | Apr - Aug 2019 | -27% | -1.1 | [US drug regulator's warning letter](https://www.business-standard.com/article/companies/aurobindo-pharma-gets-warning-letter-from-usfda-for-andhra-facility-119062100687_1.html) |
| Indiabulls Housing (now Sammaan) | May - Oct 2018 | -31% | -1.1 | [IL&FS panic among lenders](https://www.business-standard.com/amp/article/pti-stories/housing-finance-firms-crash-dhfl-sinks-42-118092100736_1.html) |
| Indraprastha Gas | Mar - Jun 2012 | -34% | -1.1 | [Regulator cut its tariff](https://www.business-standard.com/article/markets/gas-firms-stocks-crash-on-rate-cut-order-112041100071_1.html), -34% in one day. Sold on 1 June, the day a [court win](https://www.business-standard.com/article/markets/igl-gets-boost-from-favourable-hc-ruling-112060400010_1.html) lifted it 29% |
| Ramco Cements | Jul - Aug 2013 | -33% | -1.0 | No source found |
| Yes Bank | Jan - Aug 2013 | -29% | -1.0 | [RBI squeezed liquidity to defend the rupee](https://www.business-standard.com/amp/article/opinion/yes-bank-rbi-s-tightening-overshadow-strong-q1-113072401162_1.html) |
| Colgate | Oct 2024 - Jan 2025 | -29% | -1.0 | Bought near the market top. [Margins missed forecasts](https://www.5paisa.com/news/colgate-shares-fall-5-percent-q2-margin-miss) |
| Engineers India | Jul 2014 - Jan 2015 | -23% | -0.9 | Bought after the 2014 election rally. No source looked up |

### Ten best trades, S8

| Stock | Held | Return | Points | What happened |
|---|---|---|---|---|
| Eicher Motors | Nov 2013 - May 2015 | +183% | +5.1 | [Royal Enfield sales boom](https://primeinvestor.in/reports/eicher-motors-a-multi-bagger-that-no-one-foresaw/) |
| Mindtree | Aug 2020 - Oct 2021 | +189% | +4.9 | [Record orders and results](https://www.business-standard.com/amp/article/markets/mindtree-rallies-6-hits-new-high-in-weak-market-zooms-101-in-6-months-121082000235_1.html) |
| SRF | Aug 2020 - Mar 2022 | +160% | +4.3 | Chemicals rally. No source found |
| Bharat Forge | Apr 2014 - May 2015 | +156% | +4.3 | [2014 election-year rally](https://www.domain-b.com/investments/markets/general/20140919_stocks.html) |
| Bharat Electronics | May 2023 - Jul 2024 | +159% | +4.0 | State-owned share rally. Survived a [-20% day on 4 June 2024](https://business-standard.com/markets/news/election-results-sink-psu-adani-stocks-nifty-pse-index-tanks-16-4-124060401467_1.html) |
| Indian Hotels | May 2023 - Jan 2025 | +117% | +3.4 | No source looked up |
| Mahindra & Mahindra | May 2023 - Jan 2025 | +125% | +3.3 | No source looked up |
| REC | May - Oct 2023 | +108% | +3.2 | [State-owned share rally](https://www.goodreturns.in/news/stock-market-fy24-investors-celebrate-boom-sensex-nifty-post-biggest-returns-since-2010-1339021.html) |
| Britannia | Nov 2013 - May 2015 | +112% | +3.2 | No source looked up |
| IRCTC | Apr - Oct 2021 | +114% | +3.0 | No source looked up |

### Ten worst trades, S11u

| Stock | Held | Return | Points | What happened |
|---|---|---|---|---|
| Kwality | Sep - Dec 2011 | -76% | -2.7 | Fell from its October 2011 peak. Often locked at its limit. No news source found |
| Alchemist | Dec 2011 - Jan 2012 | -79% | -2.5 | Locked at its limit on 21 days. No news source found |
| Era Infra | Sep - Nov 2013 | -88% | -2.2 | Fell 5% a day, locked on 39 days. No news source found |
| AU Small Finance Bank | Mar 2020 | -58% | -2.2 | [Yes Bank shock, then COVID](https://www.business-standard.com/amp/article/markets/au-sfb-frozen-10-lower-circuit-for-third-straight-day-tanks-59-in-a-month-120032500467_1.html) |
| Parsvnath | Nov 2011 | -54% | -1.9 | [Fear that lenders would sell pledged shares](https://www.business-standard.com/article/markets/parsvnath-fears-bear-cartel-behind-stock-crash-111112500001_1.html) |
| Ashoka Buildcon | Jan - Mar 2025 | -44% | -1.6 | Small-cap bear market. No specific cause found |
| PVR | Jan - Apr 2020 | -42% | -1.5 | COVID |
| Aavas | Jan - Apr 2020 | -38% | -1.5 | COVID, lenders |
| Can Fin Homes | Mar 2020 | -45% | -1.3 | COVID, lenders |
| Rallis | Oct 2011 - Jan 2012 | -33% | -1.3 | 2011 bear market. No source looked up |

### Ten best trades, S11u

| Stock | Held | Return | Points | What happened |
|---|---|---|---|---|
| Adani Total Gas | Nov 2020 - May 2021 | +254% | +7.2 | [Adani group surge](https://www.business-standard.com/amp/article/markets/adani-total-gas-zooms-36-in-5-days-surpasses-adani-ent-in-m-cap-ranking-121040500490_1.html). Fell 25% in the 60 sessions after the sale |
| Laurus Labs | May - Nov 2020 | +163% | +4.7 | [Pandemic drug demand and earnings](https://www.business-standard.com/article/markets/laurus-labs-hits-fresh-record-high-on-expectation-of-strong-earnings-120091700428_1.html) |
| Vakrangee | Oct 2016 - Jan 2018 | +150% | +4.5 | Sold only because it grew too large. Then [collapsed on manipulation reports and its auditor's exit](https://www.business-standard.com/amp/article/markets/vakrangee-hits-22-month-low-after-auditor-pwc-flags-concerns-118050700332_1.html), -50% in 60 sessions |
| Graphite India | Jul - Dec 2017 | +151% | +3.9 | [China shut old steel plants, electrode prices soared](https://www.business-standard.com/article/markets/graphite-india-heg-zooms-over-100-in-three-months-on-growth-prospects-117091400788_1.html) |
| Kaveri Seed | Aug 2011 - Jan 2013 | +113% | +3.8 | No source looked up |
| APL Apollo | Sep 2020 - May 2021 | +120% | +3.3 | No source looked up |
| Sundaram Finance | Jun 2013 - Dec 2014 | +99% | +3.2 | No source looked up |
| Rajesh Exports | May - Sep 2015 | +95% | +3.2 | No source looked up |
| Titagarh | Jan - Jul 2023 | +102% | +3.1 | No source looked up |
| Britannia | Aug 2014 - Jul 2015 | +107% | +3.1 | No source looked up |

## 4. Losing trades by cause

Each losing trade gets one cause, in this order:
- **Collapse:** 20 points or more behind similar-sized stocks.
- **Market top:** bought within 3% of a one-year market high, and that market then fell 10% or more.
- **Filter** or **rank:** everything else, by what triggered the sale.

"60 sessions later" is the stock's average return after the sale. "Alternative" is cash for filter sales and the book itself for the others.

| Book | Cause | Trades | Share of loss | 60 sessions later | Alternative |
|---|---|---|---|---|---|
| S8 | Filter switched off | 208 | 56% | -0.1% | +1.7% |
| S8 | Stock collapse | 38 | 19% | +3.5% | +5.7% |
| S8 | Rank slipped | 57 | 15% | +5.9% | +1.7% |
| S8 | Bought near a market top | 26 | 11% | +3.7% | +0.7% |
| S11u | Rank slipped | 732 | 69% | +4.9% | +4.9% |
| S11u | Stock collapse | 71 | 16% | +2.9% | +6.3% |
| S11u | Bought near a market top | 85 | 15% | +11.9% | +5.7% |

Did the exits save money?
- **S8 filter exits, winners and losers together: no difference on average.** Stocks made 1.5% in the next 60 sessions, cash 1.7%. That is 508 trades but only 17 separate sale months, so the sample is really 17.
- **S8 rank exits: no difference.** 4.2% against 4.3% for the book.
- **S11u exits: slightly costly, if anything.** Sold stocks made 6.6%, the book 5.3% (t = 1.9).
- **Selling a collapsed stock was right on average.** It then lagged the book by 2 to 3.5 points.
- Reading: exits limit damage and free money for better names. They do not predict the next move.

## 5. The trend filter

"S8 saved" is S8 against its twin without the filter (S8u). "Top-200 saved" is the same test on the equal-weight top-200 book.

| Off signal | On signal | Sessions out | NIFTY meanwhile | S8 saved | Top-200 saved |
|---|---|---|---|---|---|
| 31 Jan 2011 | 31 Mar 2011 | 43 | +5.8% | -4.5% | -2.8% |
| **31 May 2011** | **29 Feb 2012** | **188** | -2.4% | **+15.6%** | +17.2% |
| 31 May 2012 | 29 Jun 2012 | 22 | +7.2% | -4.7% | -8.5% |
| 31 Jul 2013 | 31 Oct 2013 | 62 | +9.8% | -5.8% | -13.0% |
| 30 Apr 2015 | 29 May 2015 | 21 | +3.1% | -3.7% | -1.2% |
| 30 Jun 2015 | 31 Jul 2015 | 24 | +2.1% | -5.1% | -4.3% |
| **31 Aug 2015** | **31 May 2016** | **183** | +2.6% | **+8.4%** | +2.4% |
| 30 Dec 2016 | 31 Jan 2017 | 22 | +6.5% | -9.0% | -7.6% |
| 28 Mar 2018 | 30 Apr 2018 | 22 | +6.0% | -5.1% | -5.8% |
| 31 Oct 2018 | 30 Nov 2018 | 21 | +4.8% | -5.9% | -2.0% |
| 31 Jan 2019 | 29 Mar 2019 | 40 | +7.7% | -4.2% | -7.4% |
| 31 Jul 2019 | 30 Sep 2019 | 40 | +2.2% | -6.0% | -1.1% |
| **28 Feb 2020** | **31 Jul 2020** | **104** | -2.8% | **+8.3%** | +5.1% |
| 28 Feb 2022 | 31 Mar 2022 | 22 | +5.2% | -4.4% | -5.8% |
| 29 Apr 2022 | 29 Jul 2022 | 65 | +1.4% | -3.5% | +2.1% |
| 28 Feb 2023 | 28 Apr 2023 | 39 | +4.9% | -4.1% | -5.1% |
| **31 Dec 2024** | **30 Apr 2025** | **82** | +3.0% | **+8.9%** | +6.5% |
| **27 Feb 2026** | **30 Nov 2026** | **185** | +2.8% | **+1.3%** | -4.8% |

Verdict: **it does not add return. It does cut the worst fall.**
- It saved money in 5 of 18 spells and cost money in 13.
- All 5 spells longer than 65 sessions saved money. All 13 shorter ones cost money. Nobody knows the length in advance, so this is a description and not a rule.
- Total for S8: about -20 log points in 16 years, or 1.3 a year. For four other stock books the filter also cost money, between 38 and 60 log points.
- In return, the worst fall shrank: S8 -37% to -20%, equal-weight top 200 -53% to -41%, S9 -41% to -33%, S11 -26% to -19%.
- By period for S8: -20 log points in 2011-18, -6 in 2019-22, +6 in 2023-26.

Where it fails:
- **Quick dips of 7-14%.** On average NIFTY was already 9% below its high when the filter sold.
- **Sharp rebounds.** NIFTY was higher at the buy-back than at the sale in 16 of 18 spells.
- **Falls in mid-caps only** (2018-19). The filter watches NIFTY.

Where it helps: long, grinding bear markets (2011, 2015-16, early 2025) and the 2020 crash.

## 6. Is S8's 2023-2026 result repeatable?

**No, not at 24% a year.** Almost all of it came from one 21-month rally.

| Annual return | 2011-18 | 2019-22 | Jan 2023 - 26 Sep 2024 | 27 Sep 2024 - Dec 2026 | 2023-26 |
|---|---|---|---|---|---|
| S8 | 12.4% | 13.1% | **56.9%** | **4.0%** | 24.4% |
| Equal-weight top 200, same filter | 1.1% | 9.9% | 40.8% | 1.4% | 17.0% |
| S11u | 16.2% | 24.3% | 45.5% | 8.2% | 23.1% |
| NIFTY (price only) | 7.4% | 13.6% | 23.8% | -1.6% | 8.8% |
| Mid-cap 100 (price only) | 10.6% | 15.2% | 45.7% | 0.3% | 18.0% |
| Cash | 8.4% | 4.7% | 7.2% | 6.6% | 6.9% |

Where the return came from (log points a year; each row adds up to S8, apart from rounding):

| Period | NIFTY | Broader market beating NIFTY | Filter | Stock choice | S8 |
|---|---|---|---|---|---|
| 2011-18 | 7.2 | -2.3 | -3.7 | 10.6 | 11.7 |
| 2019-22 | 12.8 | -0.9 | -2.5 | 2.9 | 12.3 |
| Jan 2023 - 26 Sep 2024 | 21.4 | **16.1** | -3.2 | 10.8 | 45.0 |
| 27 Sep 2024 - Dec 2026 | -1.6 | 2.3 | 0.7 | 2.5 | 3.9 |
| 2023-26 | 8.4 | **8.3** | -1.0 | 6.1 | 21.8 |

- **Three quarters of the 2023-26 return was the market:** NIFTY plus the broad rally in smaller stocks. That broad rally added 8.3 points a year here, against 0.7 a year over all 16 years.
- **State-owned companies gave 22 of 79 points** in the rally (28%) from 18% of the money. The equal-weight book got a similar share (31%), so this was the market and not S8's skill.
- **Mid-sized stocks:** traded-value ranks 51-200 gave 59 of the 79 points (75%) from 64% of the money.
- **The rule itself did add something:** about 6 points a year over the equal-weight book in 2023-26 (t = 2.0). It was 2.7 a year after September 2024 (t = 0.7) and 2.4 in 2019-22 (t = 0.5). Those two are too weak to tell from luck.
- **Rolling four-year windows of S8 ranged from 4% to 34% a year, with a median of 16%.** 24% is near the top tenth. The windows overlap, so treat this as a rough guide.
- The money came with [record domestic fund inflows](https://www.business-standard.com/amp/markets/news/mutual-fund-inflows-surge-2x-in-2024-as-retail-sips-hit-record-highs-124123100811_1.html). Whether those inflows caused the rally is our reading.

What to expect instead: the 16-year average is about 15% a year before tax, and it leans on five strong years. A plan should not assume more than that.

## 7. Learnings

1. **Indian mid-caps can have their own bear market while NIFTY looks fine.** 2018-19: NIFTY +5%, mid-caps -28%, small-caps -44%. *Confidence: high that it happened, medium that it will recur (one clear case).*
2. **Most market dips are short, and a slow filter sells them near the low.** 13 of 18 switch-offs lasted 65 sessions or fewer, and all 13 cost money. *Confidence: high for this rule and period.*
3. **A trend filter buys a smaller worst fall and pays for it in return.** True in all five books tested, though they share the same 18 signals. *Confidence: high on direction, low on the exact price.*
4. **The first leg down cannot be avoided with month-end signals.** In 2016, 2022 and 2024, S8 lost about 13-14% before the first switch-off. *Confidence: high.*
5. **A sell order is not a sale.** Four stocks (Gitanjali, Kwality, Alchemist, Era Infra) lost 76-91% and stayed locked at their limit after the rule ordered the sale. *Confidence: high on the mechanism, but only four cases.*
   - Gitanjali: -2.1 points before the order, -0.9 after. Kwality: -2.2 and -0.5. Alchemist: -1.9 and -0.6.
   - Era Infra: -0.7 before, **-1.5 after**.
   - So waiting for the month-end or quarter-end check did more damage than the locks in three of the four.
6. **A calm price can be a warning rather than comfort.** Gitanjali was among the 100 calmest large stocks before regulators probed its trading. Vakrangee also passed the calm test. So did Byke Hospitality, a tiny company that ranked 195th by traded value in early 2014 with under a third of the usual price movement. *Confidence: low. Three anecdotes.*
7. **Pledged shares turn a fall into a collapse.** Lenders sell when the price drops: Gitanjali 2013, Parsvnath 2011. *Confidence: medium. Press reports, two cases.*
8. **Regulator and court news hits in one day and no price rule sees it.** Indraprastha Gas fell 34% in April 2012 and rose 29% on 1 June. Aurobindo fell on a US warning letter. *Confidence: high that it happens.*
9. **When lenders panic, they all fall together.** 2013 (RBI squeeze), 2018 (IL&FS), 2019 (RBL), 2020 (Yes Bank). Financials were among the top three losing groups in four of S8's five worst falls. *Confidence: medium.*
10. **Profit comes from a few big winners held for a long time.** The best 5% of trades equal 51% of S8's net profit and 70% of S11u's. Winners were held twice as long as losers. *Confidence: high.*
11. **Selling a loser does not mean it will keep falling.** After sale, stocks did about as well as the alternative. Only collapsed stocks kept lagging. *Confidence: medium. Few separate sale dates.*
12. **Momentum in India pays in broad rallies.** Five years gave 82% of S8's profit. *Confidence: high for the past.*
13. **Gold does not always protect.** It gained 27% while S8 fell in 2018-19, but fell 24% alongside shares in early 2026. *Confidence: high that it can fail.*

## 8. Ideas that might reduce losses

**Hypotheses only.** None was tested. The untouched data is spent, so no new backtest may be used to change the selected strategies. The fair test is paper trading from here on.

- Watch a mid-cap index as well as NIFTY in the filter (learning 1).
- Go partly to cash instead of fully, or in steps (learnings 2-4).
- Check the filter weekly (learning 4). It may also add whipsaws.
- Skip companies with high promoter pledging, or under exchange surveillance (learnings 5-7).
- Skip stocks that were recently locked at a price limit, and check for collapses more often than once a quarter (learning 5).
- Cap any one industry, financials first (learning 9).
- Cap gold's share of risk in S1 and S2b (learning 13).

## 9. Data errors and doubtful fills

- **One missed adjustment:** Lakshmi Vilas Bank, 25 July 2014, -25% in S11u. A [rights issue opened on 8 August 2014](https://www.business-standard.com/article/news-cm/lakshmi-vilas-bank-rights-issue-fully-subscribed-114082500768_1.html), and the drop fits an ex-rights day. The panel has no factor for it. Effect: about -0.2 points, so S11u is slightly understated. The exact ex-date was not confirmed.
- **No fill was outside the day's price range.** No other missing adjustment showed up among held stocks with large opening gaps.
- **The most doubtful fills: S11u on 1 November 2024.** Its whole monthly change fell in the one-hour Diwali session, when market volume was 18% of normal.
  - It made 45 fills worth Rs 11.5 crore, or 82% of the book (buys plus sales).
  - The largest was 26% of that stock's traded value that day. A real investor would trade the next day.
- **12 more S11u fills fall in other special sessions** (Diwali 2013 and 2021, and 2 March 2024).
- **10 more S11u fills, on normal days, were over 10% of the stock's traded value**, up to 21%. The limit uses the six-month median, not the day itself.
- **33 S11u fills and 1 S8 fill were on days when the price hardly moved** (under 0.5%), close to locked. The engine blocks only fully locked days.
- **Large moves confirmed by news:** Indraprastha Gas (-34% and +29%) and Gitanjali.
- **Large moves that look real but have no news source:** Era Infra, Alchemist and Kwality fell in steps that stop at the daily limit. Max Financial fell 29% on 23 March 2020, the worst day of COVID.
- **Industry labels use the December 2026 map.** 19% of S11u's money was in names no longer on it.
- **Swaps show small value steps.** A merged holding stays at its last price until conversion. Largest single-day effect: about 0.9% of the book.
