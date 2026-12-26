# Risk report: can Rs 1 crore earn 15-30% a year inside a 15% fall?

**No.** No combination tested supports 15% a year inside a 15% fall. At that limit the tests support about 11-13% a year before tax and
9-11% after. Going forward, plan on **8-11% before tax and 7-9% after**, against about 6.4% before tax and 4.4% after in a liquid fund.
Returns are per year, after trading costs. "Limit" means about 9 in 10 simulated 8-year histories stay above -15% and 1 in 10 breach it. It is not a promise.
Code: `risk.py`. Tables: `out/risk_*.csv`. Every one-sleeve book reproduces `eval_final.csv`.

## 1. The books
A = S8, S2b, S1 (the frozen rule's choice). B = A + S11u. C = B + S7. D = B + S5.

**No borrowing** (round rupee weights, reset each April). Weights: A 20/40/40; B 20/10/35/35; C 15/10/30/25/20; D 15/10/25/25/25; B+ is the 30/25/25/20 example.

| Book | 2011-22 | 2023-26 | All years | After tax | Vol | Sharpe | Worst fall | Worst month | Worst year | 8-yr return, 90% range | 1-in-10 fall | same, ETFs uncapped |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 9.5 | 15.7 | 11.0 | 9.0 | 5.0 | 0.75 | -7.6 | -4.4 | 0.9 | 7.8 to 14.7 | -9.1 | -12.8 |
| B | 10.6 | 16.9 | 12.1 | 10.0 | 5.9 | 0.82 | -8.4 | -5.2 | 0.2 | 8.3 to 16.5 | -11.5 | -14.8 |
| C | 10.5 | 15.7 | 11.7 | 9.8 | 6.1 | 0.73 | -8.3 | -4.6 | 0.6 | 7.7 to 16.3 | -12.5 | -15.3 |
| D | 11.0 | 14.9 | 12.0 | 9.5 | 5.6 | 0.84 | -7.7 | -5.0 | -0.7 | 8.4 to 16.1 | -10.4 | -12.7 |
| B+ | 12.7 | 19.7 | 14.4 | 11.8 | 8.0 | 0.87 | -11.0 | -6.6 | -2.6 | 8.9 to 20.5 | **-17.1** | **-19.3** |
| **Recommended 30/30/30/10** | 9.8 | 16.3 | 11.3 | 9.2 | 5.3 | 0.78 | -8.1 | -4.1 | -0.8 | 7.8 to 15.4 | -10.3 | -12.8 |
| NIFTY with dividends | 10.9 | 10.2 | 10.7 | | 16.8 | | -38.3 | | -23.6 | | -45 | |
| Liquid fund | 7.1 | 6.9 | 7.0 | 4.8 | | | 0 | | | | | |

The 1-in-10 falls use 2011-22 data (NIFTY: all years); the 90% range uses all years.

**Scaled to the limit on 2011-22 data (hypothetical, needs leverage):**

| Book | Scale | 2011-22 | 2023-26 | All years | After tax | Worst fall 2023-26 | Most capital needed | Days above 100% |
|---|---|---|---|---|---|---|---|---|
| A | 1.87x | 10.5 | 22.2 | 13.3 | 11.3 | **-16.1 (breach)** | 136% | 21% |
| B | 1.57x | 11.3 | 20.9 | 13.6 | 11.5 | -13.7 | 117% | 12% |
| C | 1.46x | 10.9 | 18.7 | 12.8 | 10.9 | -11.3 | 110% | 9% |
| D | 1.70x | 12.1 | 19.8 | 13.9 | 11.6 | -13.0 | 107% | 7% |

**None of these scalings is feasible for this investor.** Stocks and ETFs cannot pass 100% of capital without a loan (assumed here at the liquid-fund
rate; a real one costs more). Only S5 and S7's hedge use futures. The scale factors are also wrong: see concern 1. With that corrected they fall to 0.98-1.16x, so **the unborrowed book already uses the whole risk budget**.

**The dial.** Share in S8 and S11u (60/40), the rest half S2b and half S1, no borrowing:

| In stock sleeves | Before tax | After tax | Worst fall | 1-in-10 fall | same, ETFs uncapped | Chance of 15% a year |
|---|---|---|---|---|---|---|
| 20% | 11.4 | 9.4 | -8.5 | -9.9 | -13.8 | 6% |
| 40% | 13.1 | 10.7 | -9.6 | -13.8 | -16.5 | 27% |
| 60% | 14.6 | 12.0 | -11.4 | -18.2 | -20.0 | 48% |
| 100% | 17.5 | 14.3 | -17.4 | -27.4 | -27.4 | 71% |

15% a year needs about 65% in the stock sleeves, where the 1-in-10 fall is about -19%. After tax, even 100% in this mix misses 15%.

## 2. Stress (largest fall, %)
| Event | A | B | C | D | B+ | Recommended | Half-risk 15/15/15/55 |
|---|---|---|---|---|---|---|---|
| Jan-Apr 2020, as it happened | -6.6 | -8.4 | -8.3 | -7.7 | -11.0 | -5.6 | -2.7 |
| Mid-cap slump, Jan 2018 to Aug 2019 | -5.3 | -6.9 | -7.8 | -6.7 | -10.6 | -6.5 | -2.8 |
| **2008 replay, filters work** (approximate) | -18.9 | -24.4 | -24.5 | -21.9 | -33.3 | **-18.2** | -7.0 |
| **2008 replay, filters fail** | -33.9 | -38.1 | -39.0 | -32.1 | -47.6 | **-34.6** | -15.8 |
| 10% overnight gap, fully invested | -5.2 | -6.0 | -6.1 | -7.1 | -7.7 | -5.4 | -2.7 |
| Correlations go to 1, 1-in-10 fall | -12.0 | -14.9 | -16.0 | -15.2 | -20.5 | -12.7 | -5.7 |
| Return with doubled slippage | 10.9 | 11.9 | 11.4 | 11.6 | 13.8 | 11.2 | 9.2 |
| Halve at -10%: 1-in-10 fall (all years) | -9.1 | -10.8 | -11.1 | -10.0 | -13.5 | -9.7 | -4.1 |
| Halve at -10%: 2008, filters work | -17.3 | -21.0 | -20.9 | -18.4 | -26.9 | -16.2 | -7.0 |

- **2008 is the scenario that breaks the limit.** The filters are read once a month, so S8 would have sold only on 2 April 2008, after NIFTY had lost about a quarter. 2011-2026 holds no
  such bear market, so the bootstrap cannot show one.
- The replay uses betas, with judgement floors for stocks (S8 1.0; S11u and Junior 1.15), and 2007 month-ends typed from memory.
- The halving rule helps in slow falls and costs 0-1 point a year in these books. It did not trigger in the recommended book. It cannot stop a gap.

## 3. Tax
FIFO lots from the actual trades for S8, S11u, S2b and S1; closed trades for S7 and S5. The lots explain each sleeve's profit to within 0.13%. Tax is paid every 31 March.

| | S8 | S11u | S2b | S1 | S7 | S5 | Liquid fund |
|---|---|---|---|---|---|---|---|
| Before tax | 15.4 | 19.9 | 9.4 | 10.0 | 9.2 | 10.1 | 7.0 |
| After tax, cash in a liquid fund | 12.5 | 16.1 | 7.3 | 8.7 | 8.1 | 7.0 | 4.8 |
| After tax, cash in an arbitrage fund | 12.9 | 16.3 | 8.1 | 9.2 | 8.2 | 7.9 | 6.0 |

- An arbitrage fund adds about 0.5 point a year to the books. This assumes it earns the same as a liquid fund before tax, half of it taxed as long-term. It can lose a little in a bad month.
- Approximations: no surcharge; yearly resets between sleeves are untaxed; liquid-fund income is taxed as it accrues; S7's dividends are estimated; taxes on the halving rule are left out.

## 4. Can it be run?
| | S8 | S11u | S2b | S1 | S7 | S5 |
|---|---|---|---|---|---|---|
| Names | 30 | 30-40 | up to 5 ETFs | 3 ETFs + liquid | 30 + futures | futures |
| Orders a year (since 2023) | 138 | 530 | 27 | 4 | about 60 stock trades | 12 round trips |
| Cost a year, % of sleeve | 0.7-0.8 | 2.3-2.7 | 0.1 | under 0.1 | 0.3 | 0.9 |
| Sensible minimum | Rs 15 lakh | Rs 25 lakh | Rs 5 lakh | Rs 5 lakh | Rs 35 lakh | Rs 17 lakh |

- **Liquidity is not a problem.** At Rs 30 lakh a sleeve, 99% of stock orders are under 0.04% of a day's turnover.
- **The gilt ETF is more liquid than we thought.** Rs 5-6 lakh a day is an old figure. The median is Rs 4.3 crore a day in 2026 and Rs 3.4 crore over the last 126 sessions. A Rs 6 lakh order is under 2% of a day: use limit orders over 2 days.
- **MON100 cannot be bought now.** It trades about 12% above its asset value (18% at the 2026 median) and the rule buys only below 3%. Keep that share in cash.
- **S7 and S5 do not fit at these sizes.** One NIFTY lot is Rs 16.4 lakh. A Rs 20 lakh S7 sleeve would round its hedge down to zero, so book C's figures are not achievable at Rs 1 crore.
- **S11u at Rs 10 lakh** pays about 0.4% a year in fixed depository charges alone, which the test (run at Rs 1 crore and more) does not show.
- **At Rs 50 lakh:** S8 at Rs 15 lakh is Rs 50,000 a name, which works with whole shares. Leave out S11u, S5 and S7.
- **Cost of the recommended book:** about Rs 23,000-27,000 a year at Rs 1 crore.
- **Automate:** S8's quarterly ranking and order list (adjusted for splits and bonuses) and its month-end filter check; the 10-month checks for S2b; the MON100 premium check; a daily book value with a -10% alert.

## 5. Honest range from here
Today's liquid-fund rate (6.4%) plus the tested excess over cash, whole or shrunk. Before tax / after tax:

| Book | As tested | Edge less a third | Edge halved | 1-in-10 fall, edge halved |
|---|---|---|---|---|
| **Recommended 30/30/30/10** | 10.7 / 8.7 | 9.2 / 7.5 | 8.5 / 6.9 | -11.3 |
| A | 10.3 / 8.5 | 9.0 / 7.4 | 8.3 / 6.8 | -10.4 |
| B | 11.5 / 9.4 | 9.8 / 8.0 | 8.9 / 7.3 | -12.8 |
| C | 11.1 / 9.2 | 9.5 / 7.9 | 8.7 / 7.3 | -13.6 |
| D | 11.3 / 9.0 | 9.6 / 7.7 | 8.8 / 7.0 | -11.6 |
| B+ | 13.7 / 11.2 | 11.2 / 9.2 | 10.0 / 8.2 | -18.8 |

The recommended book's chance of 15% a year over 8 years is 3.5% as tested and under 1% with a smaller edge.

## 6. Recommended split of Rs 1 crore
**Rs 30 lakh S8, Rs 30 lakh S2b, Rs 30 lakh S1, Rs 10 lakh liquid fund kept free.** Use the halving rule.
- It uses only the three sleeves the frozen rule chose, needs no futures or loan, and stays inside the limit in every bootstrap, uncapped ETFs included.
- It was chosen for risk and practicality, but after the results were seen.
- S11u passed every test and adds just under 1 point a year at the same stock share (13.0% for 25/15/30/30, 12.2% for 40/0/30/30). It costs 530 orders a year and, in the replay, deeper 2008 losses (-28% for 25/15/30/30). Add it only once it is automated.
- **If 15% is an absolute limit, even in a 2008, hold half as much:** Rs 15 lakh in each sleeve and Rs 55 lakh liquid. That tested at 9.3% before tax and 7.1% after, with -7% in the replay and -16% if the filters fail.
- Trade on paper for 3-6 months first.

## 7. Concerns about the results
1. **S2b's early risk is understated.** The 1%-of-turnover order cap kept it 77-94% in cash in 2011-2019. Its 2011-22 volatility was 2.5% with the cap and 6.2% without. The frozen weights
   therefore put 46-60% in S2b and scale too far. With uncapped ETFs, the scaled books' 1-in-10 fall is -21% to -25%, not -15%.
2. **2023-2026 was unusually kind.** The recommended book made 16.3% a year, against 9.8% in 2011-22. Do not project it.
3. **About 5 points of S2b's 2023-26 gain** (roughly 1.3 a year) came from MON100's premium widening. That will not repeat.
4. S8's worst calendar year was -13.4% (2018), and it fell 20% at worst. The book will hold a sleeve that looks broken for a year or more.
5. All rankings are inside the noise, and the idea stage had seen published index returns to 2026.
