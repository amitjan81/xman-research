# Can the high-return strategies keep their return with smaller falls? (owner request 2026-12-26)

Written before any overlay was tested. **v2: the owner ruled (2026-12-26) that only the latest 5-6 years may be used**, because markets have changed. The plan to test on
2001-2009 is dropped and that data was not looked at. Window: 2021-01 to 2026-12. Earlier prices only warm up the indicators.

## How to stay honest inside six years
- **Choose on 2021-2023, check once on 2024-2026.** The falls of 2024-25 and 2026 are known to us from the loss analysis, but no overlay has been run on any period.
- **Three books, not one:** an overlay must work on all three, with the same values.
- **Any check day:** monthly signals are read on each of the 20 possible sessions and weekly ones on each of the 5 weekdays; the MEDIAN is what counts. The independent checker found that
  today's month-end filter date was the luckiest of 20 (it left on 2020-02-28).
- **Placebo:** 500 random on/off schedules with the same number and length of absences. A signal must beat 90% of them on Calmar.

## Books
The three always-invested high-return books: **S8u** (calm then momentum), **S9u** (momentum), **S11u** (52-week high). Rules unchanged. Falls 2021-2026: S8u -24%, S9u -31%, S11u -25%; returns 21.2%, 25.2%, 23.0% a year.
An overlay only sets how much of the book is held; the rest is in the liquid fund. Comparators for every overlay:
- O0: no overlay. O1: today's filter (NIFTY above its 200-day average at month-end).
- **Static match:** the same book held at the overlay's own average exposure all the time. An exit signal is worth having only if it beats simply owning less.

## What the losses taught (LEARNINGS.md), and the overlay each lesson suggests
| Id | Lesson | Rule (textbook values, fixed now) |
|---|---|---|
| O2 | Mid-caps can fall while NIFTY holds up (2018-19, and late 2024 to early 2025) | O1, but on our own broad index: equal weight of size ranks 1-500, above its 200-day average |
| O3 | One yes/no switch sells everything near the low | Three votes, checked weekly: NIFTY > 200-day, broad index > 200-day, over 50% of ranks 1-500 above their own 200-day average. Exposure = votes / 3 |
| O4 | Falls come with rising volatility | Exposure = min(1, 15% / the book's own 60-day volatility), weekly, moved only when it changes by 10 points or more |
| O5 | Month-end checks react 13-14% late | O1 checked weekly, with a 2% band each side against whipsaw |
| O6 | The first leg down is fast | Halve when the broad index closes 10% below its 60-day high; restore when it closes above its 50-day average. Daily check |
| O7 | Single stocks collapse between checks | Weekly: sell a holding 25% below its highest close since purchase; hold cash until the next rebalance |
| O8 | The owner's own limit | Halve when the book is 10% below its peak; restore at -5% or after 6 months |
| O9 | O3 and O7 fix different problems | O3 + O7 together (the only combination allowed) |

Left out: futures hedges (S7 showed the cost, and NIFTY rose while mid-caps fell), VIX (one more signal than the falls can support), pledge data (no free history), an industry cap (no point-in-time map).

## Stage 1: choose, 2021-2023
All overlays on all three books, after costs, trades at the next session's VWAP. Report return, worst fall, Calmar, average exposure, switches a year, gap to the static match, spread over check
days, placebo percentile. **Choose at most two** by the median-day Calmar gain over the static match, averaged over the three books. Neighbour values shown, never chosen.

## Stage 2: check, 2024-2026, one run
The chosen overlays, O1 and static matches. An overlay **passes** if in at least two of three books, at the median check day, it (a) cuts the worst fall by a quarter or more against O0,
(b) costs no more than 2 points a year against O0, and (c) beats its static match on Calmar; and it beats 90% of random schedules on average. Otherwise it is rejected.

## Limits stated in advance
- The window has about four falls (2022, late 2024 to early 2025, early 2026 and smaller ones) and **no 2008 or COVID-type crash**. A pass is encouraging, not proof, and says little about a sudden crash.
- The main study's top 5 was chosen under its own frozen rules. A passing overlay is offered as an improved version, labelled as such, to be paper-traded beside the original.
