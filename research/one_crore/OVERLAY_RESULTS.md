# Can early-exit signals keep the return and shrink the falls? Results

**Answer: no. None of the five overlays passes.** Holding a little less of the same book, all the time, did as well or better than timing exits.

- Rules: DRAWDOWN.md v3, frozen before the run. Readings of unclear points: CHANGES.md, lines tagged [D]. Code: `overlay.py`.
- Window: January 2021 to 24 December 2026, Rs 1 crore start, all costs in.
- **This is seen data, six years, six falls and no crash.** It cannot prove that exits never work, or how they behave in a 2008 or 2020.

Words used:
- **O0** = the book with no overlay. **O1** = today's filter (NIFTY above its 200-day average, read monthly).
- **Static match** = the same average exposure as the overlay, held constant. It tests timing against simply owning less.
- **Martin ratio** = return above cash divided by the ulcer index (the typical depth of falls, long ones counting more). Higher is better.
- **Median check day** = the middle result over the possible weekdays or month days, so a lucky day cannot win.

## 1. Pass table

Books passing, out of 3. An overlay needs 2 books that pass (a), (b), (c) and (e) together, plus (d).

| Overlay | (a) worst fall cut by 1/4 | (b) costs 2 points or less | (c) beats static | (d) placebo percentile, needs 98 | (e) holds without any one fall | Books passing a, b, c, e | Result |
|---|---|---|---|---|---|---|---|
| O3 votes | 2 | 0 | 0 | 45 | 0 | 0 | **Fail** |
| O4 volatility target | 1 | 0 | 0 | 46 | 0 | 0 | **Fail** |
| O6 fast first leg | 0 | 0 | 0 | **4** | 0 | 0 | **Fail** |
| O7 single-stock stop | 0 | 2 | 0 | 44 | 0 | 0 | **Fail** |
| O8 book limit | 2 | 2 | 1 | 70 | 1 | 1 (S8u) | **Fail** |
| O1 (comparator only) | 0 | 0 | 0 | 38 | 0 | 0 | - |

- The best was O8. It passes four tests on S8u but fails on S9u and S11u, and random timing did as well or better about 30% of the time (median book).
- O6 was worse than 96% of random timings. It sold near lows and bought back higher.

## 2. Results at the median check day

Returns are a year. "After tax" assumes everything is sold on the last day.

| Book | Overlay | Return | Worst fall | Martin | Exposure | Placebo pct | After tax | Static: return | Static: worst fall | Static: Martin | Static: after tax |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S8u | **O0** | **21.2** | **-24.3** | **1.89** | 100 | | **18.0** | | | | |
| | O1 | 16.5 | -19.4 | 1.05 | 77 | 33 | 13.7 | 17.8 | -18.5 | 2.09 | 14.8 |
| | O3 | 17.2 | -17.1 | 1.29 | 78 | 45 | 14.1 | 18.0 | -18.9 | 2.07 | 15.1 |
| | O4 | 19.1 | -21.6 | 1.73 | 90 | 46 | 16.0 | 19.7 | -21.8 | 1.97 | 16.6 |
| | O6 | 17.8 | -24.1 | 1.23 | 93 | 4 | 14.6 | 20.1 | -22.5 | 1.95 | 17.0 |
| | O7 | 20.8 | -22.3 | 1.72 | 97 | 44 | 17.7 | 20.7 | -23.5 | 1.92 | 17.6 |
| | O8 | 20.1 | -16.6 | 2.09 | 89 | 81 | 16.8 | 19.7 | -21.7 | 1.98 | 16.6 |
| S9u | **O0** | **25.2** | **-30.6** | **1.82** | 99 | | **21.3** | | | | |
| | O1 | 21.0 | -27.6 | 1.11 | 75 | 38 | 17.8 | 20.6 | -23.0 | 2.04 | 17.2 |
| | O3 | 19.8 | -27.5 | 1.16 | 78 | 38 | 16.5 | 21.2 | -24.0 | 2.01 | 17.8 |
| | O4 | 20.3 | -20.3 | 1.95 | 75 | 60 | 16.5 | 20.6 | -23.0 | 2.05 | 17.2 |
| | O6 | 20.9 | -29.9 | 1.17 | 92 | 3 | 17.1 | 23.8 | -28.4 | 1.88 | 20.1 |
| | O7 | 22.8 | -26.0 | 1.52 | 86 | 3 | 19.3 | 22.8 | -26.7 | 1.93 | 19.2 |
| | O8 | 21.1 | -23.3 | 1.51 | 85 | 43 | 17.1 | 22.5 | -26.2 | 1.94 | 18.9 |
| S11u | **O0** | **22.9** | **-24.8** | **2.31** | 90 | | **18.3** | | | | |
| | O1 | 17.6 | -20.5 | 1.38 | 68 | 40 | 13.6 | 18.9 | -18.6 | 2.59 | 14.9 |
| | O3 | 18.8 | -15.9 | 1.96 | 70 | 64 | 14.6 | 19.3 | -19.1 | 2.56 | 15.2 |
| | O4 | 20.1 | -22.4 | 1.91 | 81 | 15 | 15.9 | 21.3 | -22.4 | 2.40 | 17.0 |
| | O6 | 19.8 | -22.1 | 1.71 | 83 | 17 | 15.5 | 21.7 | -23.0 | 2.38 | 17.3 |
| | O7 | 22.8 | -24.6 | 2.28 | 89 | 86 | 18.2 | 22.9 | -24.7 | 2.31 | 18.3 |
| | O8 | 21.4 | -17.4 | 2.28 | 81 | 70 | 17.0 | 21.4 | -22.4 | 2.40 | 17.0 |

- **O8 did make the single worst fall smaller than the static match, in all three books** (by 3 to 5 points). It paid with slow recoveries, so the typical fall was no shallower.
- No overlay brought any book inside the 15% limit.
- Every overlay earned less than O0 in every book, before and after tax.
- Volatility, Sharpe, ulcer index, Calmar, switches, turnover and cost: `out/overlay_results.csv`. All check days: `out/overlay_runs.csv`.

### Check days
- O3 lost to its static match on every weekday in every book (15 of 15).
- **The month-end date of today's filter is lucky.** Of 20 possible reading days it ranks 1st, 3rd and 1st on S8u, S9u and S11u. On S8u the Martin ratio runs from 0.78 to 2.23 by reading day alone.

### Neighbouring settings (shown only, nothing chosen)
Martin ratio minus static match:

| | S8u | S9u | S11u |
|---|---|---|---|
| O4 at 12 / **15** / 18% | +0.17 / **-0.25** / -0.25 | +0.16 / **-0.10** / -0.14 | -0.51 / **-0.49** / -0.16 |
| O6 at 8 / **10** / 12% | -0.38 / **-0.71** / -0.04 | -0.60 / **-0.70** / -0.06 | -0.48 / **-0.67** / +0.07 |
| O7 at 20 / **25** / 30% | -0.13 / **-0.20** / -0.07 | -0.06 / **-0.41** / -0.30 | -0.17 / **-0.03** / +0.03 |
| O8 at 8 / **10** / 12% | +0.12 / **+0.11** / -0.08 | -0.94 / **-0.43** / -0.26 | -0.53 / **-0.12** / -0.84 |

No setting beats static in all three books. The frozen values were not an unlucky pick from a good area.

## 3. Leave one fall out

Martin ratio minus static match, with one fall removed.

| | Book | 1 | 2 | 3 | 4 | 5 | 6 | Wins |
|---|---|---|---|---|---|---|---|---|
| O3 | S8u | -0.82 | -0.08 | -0.57 | -0.76 | -2.33 | -0.72 | 0 |
| | S9u | -0.88 | -0.62 | -0.68 | -0.86 | -1.98 | -0.80 | 0 |
| | S11u | -0.36 | +0.50 | -0.21 | -0.61 | -3.20 | -0.47 | 1 |
| O4 | S8u | -0.21 | -0.48 | -0.26 | -0.24 | +0.21 | -0.21 | 1 |
| | S9u | +0.09 | -0.18 | -0.06 | -0.05 | -0.14 | -0.06 | 1 |
| | S11u | -0.52 | -0.58 | -0.54 | -0.49 | -0.20 | -0.50 | 0 |
| O6 | S8u | -0.63 | -0.98 | -0.74 | -0.63 | -1.17 | -0.60 | 0 |
| | S9u | -0.63 | -0.96 | -0.77 | -0.65 | -1.20 | -0.64 | 0 |
| | S11u | -0.49 | -0.57 | -0.66 | -0.60 | -2.38 | -0.57 | 0 |
| O7 | S8u | -0.21 | -0.41 | -0.22 | -0.19 | +0.26 | -0.18 | 1 |
| | S9u | -0.37 | -0.83 | -0.56 | -0.37 | +0.56 | -0.39 | 1 |
| | S11u | -0.03 | +0.01 | -0.03 | -0.03 | -0.24 | -0.03 | 1 |
| O8 | S8u | +0.34 | +0.15 | +0.13 | +0.08 | -0.15 | +0.33 | 5 |
| | S9u | -0.23 | +0.29 | -0.20 | -0.39 | -1.88 | -0.36 | 1 |
| | S11u | +0.11 | +0.89 | -0.00 | -0.13 | -2.22 | -0.13 | 2 |

**O8's merit rests on one event, the 2024-25 fall (no. 5).** Remove it and O8 loses to static in all three books.

## 4. What happened in each fall

Median of the three books, points of return against O0: **saved on the way down / given up from the low to recovery**.

| Fall | O3 votes | O4 volatility | O6 fast leg | O7 stock stop | O8 book limit |
|---|---|---|---|---|---|
| 1. Oct-Dec 2021 | 0 / 0 | +0.8 / -1.4 | 0 / -3.0 | 0 / -0.2 | 0 / -3.0 |
| 2. Jan-Jun 2022 | +6.0 / -23.0 | +4.8 / -6.3 | +2.6 / -5.3 | +1.4 / -0.5 | +6.2 / -9.7 |
| 3. Dec 2022-Mar 2023 | -0.7 / -4.6 | +0.7 / 0 | +0.9 / -2.1 | +0.1 / -0.1 | 0 / 0 |
| 4. Feb-Mar 2024 | 0 / 0 | 0 / -0.4 | 0 / -3.0 | +0.1 / -0.1 | 0 / 0 |
| 5. Sep 2024-Mar 2025 | +13.3 / -18.6 | +2.6 / -11.1 | +2.7 / -9.3 | +2.1 / -7.2 | +8.0 / -12.5 |
| 6. Aug-Oct 2026 | +4.4 / -9.9 | 0 / 0 | 0 / -4.6 | +0.1 / 0 | 0 / -4.4 |

The two figures do not add up, because each is a return on a different starting value. From peak to recovery, the overlay ended ahead of O0 in only this many of 18 book-and-fall cases:
O7 6, O4 6, O8 4, O3 2, **O6 none**.

### Was any exit early?
| Overlay | Falls with a new cut | First cut before the low | First cut in the first quarter of the fall | Share of the broad fall already done (median) | Book already down (median) |
|---|---|---|---|---|---|
| O3 | 12 of 18 | 12 | 0 | 66% | -11.2% |
| O4 | 13 | 11 | 2 | 56% | -8.7% |
| O6 | 18 | **9** | 0 | 74% | -8.8% |
| O7 | 16 | 14 | 5 | 30% | -5.4% |
| O8 | 12 | 8 | 0 | 57% | -9.4% |

- **No overlay gave a dependable early exit.** O3, O6 and O8 never cut in the first quarter of a fall.
- O4 was early twice (fall 2 and fall 5 on S8u). In fall 5 the early cut was only from 100% to 90%, so it saved just 2.6 points.
- O7's early cuts were a few single stocks, too little money to matter.
- S9u was already at 67-84% under O4 when five of the six falls began. That is a smaller book, not a signal.

### By overlay
- **O3 votes: right twice, expensive every time.** It saved 10 to 13 points in fall 5 and about 6 to 9 in fall 2, always after 44 to 75% of the drop. It then missed most of the rebounds
  (-17 to -24 points in fall 2, -12 to -28 in fall 5). It changed exposure about 7 times a year. In fall 6 it cut on 7 October, 11 sessions before the low, and missed the rebound.
- **O4 volatility target: smaller, not smarter.** Volatility rises after prices fall. It did nothing in fall 6 for S8u and S11u, where volatility had been low.
- **O6 fast first leg: the clearest whipsaw.** In falls 1, 4 and 6 it sold on the very day of the low (20 December 2021, 13 March 2024, 23 October 2026) and bought back 4 to 10% higher about two weeks later.
- **O7 single-stock stop: almost no effect.** The books' falls are not caused by a few stocks. After a stop, stocks rose 1.7 to 4.9% on average until the next rebalance, a little more than the book itself.
- **O8 book limit: the most useful, but a brake and not a warning.** It must lose 10% first. In fall 5 it halved the book after 9 to 10% and saved 7.5 to 11 points; in fall 2 it saved 6 to 7 on S8u and S9u and
  nothing on S11u. In falls 1 and 6 it sold S8u and S9u at the low or within a day of it. It also cut in March 2026, when there was no listed fall, and lost 7 to 10% of rebound on the half it had sold.

### Whipsaws: was the book higher at the buy-back than at the sale?
| | O1 | O3 | O4 | O6 | O8 |
|---|---|---|---|---|---|
| Cuts, three books | 15 | 66 | 38 | 30 | 19 |
| Bought back higher | 13 | 48 | 32 | 25 | 16 |

Between 73% and 87% of all cuts were bought back higher. Part of that is simply that the books rose over the period. Every cut: `out/overlay_round_trips.csv`.

## 5. Did anything weaken before the falls? (observation only, no rule)

**Not visibly. On the day of the peak the market usually looked healthier than normal.**

| At the peak | Six falls | Usual |
|---|---|---|
| Share of the 500 stocks above their 200-day average | 65 to 89% | 62% |
| S8u holdings below their 50-day average | 17 to 40% | 40% |
| S9u holdings below their 50-day average | 16 to 58% | 42% |
| S11u holdings below their 50-day average | 0 to 20% | 14% |
| Books' return in the 20 sessions before | up in 17 of 18 cases, by 1 to 13% | |
| Books against their own high | at it, or within 5% | |

- Volatility of the books at the peak was mostly at or below normal. Exceptions: falls 1 and 4.
- Breadth slipped by about 8 points in the 20 sessions before falls 4 and 5. It did not before 1, 3 and 6. Before fall 2 the reading only reflects the end of fall 1.
- S9u before fall 5 is the one case where a book was visibly tired: 58% of holdings below their 50-day average and no gain in 20 sessions (public-sector names: OIL, RVNL, HUDCO, RECLTD, IRCON).

**In the first 5 points of each fall, the drop was sudden and broad.**
- Four of six took only 4 to 8 sessions. Falls 4 and 6 took 24 and 23.
- 73 to 100% of holdings fell together, except in fall 4 (23 to 64%). Outside fall 4, the five worst names made up only 22 to 45% of the losses. This is why stock-level stops do not help.
- By then the books were usually down 2 to 9%. In fall 4, S8u was up 4.7% and S11u flat: that fall was in smaller stocks.
- Leading losers: S8u BAJAJFINSV, GRASIM, POLYCAB, VBL, BAJAJ-AUTO; S9u DEEPAKNTR, SJVN, RVNL, NATIONALUM; S11u BALRAMCHIN, BSOFT, UNIONBANK, PCBL. No name or industry leads every fall.

### False alarms
How often did the same weakness appear, and when? The level is set with hindsight (typical worst reading before the six peaks), which flatters the signs.

| Sign | Peaks (of 6) that had it | Alarms | Started before a peak | During a fall | After a low | In quiet times |
|---|---|---|---|---|---|---|
| Breadth down 4.6 points or more in 20 sessions | 3 | 18 | 2 | 5 | 6 | 5 |
| Breadth below 70% | 3 | 4 | 0 | 3 | 0 | 1 |
| S8u: 52% of holdings below 50-day average | 3 | 13 | 2 | 3 | 3 | 5 |
| S9u: 58% | 3 | 17 | 2 | 4 | 4 | 7 |
| S11u: 28% | 3 | 13 | 1 | 5 | 3 | 4 |
| S8u: own 20-day volatility above 17% | 3 | 11 | 1 | 4 | 2 | 4 |
| S9u: above 23% | 3 | 13 | 1 | 6 | 4 | 2 |
| S11u: above 15% | 3 | 14 | 1 | 6 | 2 | 5 |

- **Of 103 alarms, 10 came in the 20 sessions before a peak.** Those windows are about 8% of all days, so 10% is close to chance.
- 36 came once a fall was under way, 24 after the low (the worst time to sell) and 33 when nothing followed.
- Breadth below 70% looks clean only because it was on for 60% of all days.

## 6. What we learned
1. **These falls gave no warning in prices, breadth or volatility.** Signals react to falls; they do not precede them. *Confidence: moderate, only six falls.*
2. **Late exits are not free insurance.** The signals were still out when the rebounds came, so the money saved was given back. *Confidence: high for this period.*
3. **The only lever that kept its promise was size.** A static 90% of S8u gave 19.7% a year with a worst fall of -21.7%; about 77% gave 17.8% and -18.5%. *Confidence: high that it works, low on exact figures.*
4. **O8 is the one idea with a real effect on the worst single fall.** It helps in long declines and hurts in short ones, and only one long decline carries its result.
   It has not earned a place in the portfolio.
5. In a long bear market with no quick rebound, late exits can still help. This window has none, so the question stays open.

## 7. Checks
| Check | Result |
|---|---|
| O0 through the overlay code against the frozen returns | identical, largest daily gap 9e-16 (at the frozen book's own size) |
| Same, at Rs 1 crore | ends 0.03 / 0.05 / 0.12% lower over six years (S8u / S9u / S11u): the flat Rs 15.34 fee per sale |
| O3 switch, S8u, 24 February 2022, 100% to 33% | by hand from raw prices: Rs 82,66,743.81 traded, fees 18,814.26, equity 1,23,49,340.00; engine the same |
| O7 stop, S8u, NAM-INDIA, signal 22 December 2021 | close 71.5% of its spell high; Rs 3,58,029.68 traded, fees 923.81, equity 1,34,68,927.18; engine the same |
| All O7 stops on S8u recomputed from raw closes | 53 by hand, 53 in the engine, none differ |
| Both runs replayed from their trade logs, every day | largest gap Rs 0.00 |
| Look-ahead: signals from data cut at 6 dates | 153 paths a date, all the same (largest gap 2e-14, rounding) |
| Static match exposure against the overlay's average | within 0.001 of a point |
| O1 month-end on S8u against the frozen S8 | invested on the same days; growth 3.067 against 3.054. S8 picks afresh on re-entry, O1 buys back the shadow holdings |
| Placebos | 18,000 full-engine runs, no approximation |

**Limits**
- S11u trades 8 times its value a year. Its 1% order cap comes from the frozen book's size (Rs 5 to 18 crore), so it is about 90% invested here; a Rs 1 crore book could be fuller.
- Exits assume the day's average price. A real rush for the door would be worse.
- Six-year Sharpe ratios carry an error of about 0.4. Most gaps between the overlays and their static matches are not statistically meaningful; the direction is consistent.
