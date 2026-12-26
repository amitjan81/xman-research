# Can the high-return strategies keep their return with smaller falls? (owner request 2026-12-26)

Written before any overlay was tested. Draft v1, for Fable design review.

## Why a new test period
2011-2026 is fully used: we know where the falls were, so any exit tuned on it will look good. It is the DESIGN sample here.
**The sealed test is 2001-2009** (NSE cash files, never looked at): the 2001 and 2004 falls, the 2006 mid-cap crash and 2008. One run.

## Books
The three always-invested high-return books: **S8u** (calm then momentum), **S9u** (momentum), **S11u** (52-week high). Rules unchanged. Falls 2011-2026: -37%, -41%, -26%.
An overlay only sets how much of the book is held; the rest is in the liquid fund. Comparators for every overlay:
- O0: no overlay. O1: today's filter (NIFTY above its 200-day average at month-end).
- **Static match:** the same book held at the overlay's own average exposure all the time. An exit signal is worth having only if it beats simply owning less.

## What the losses taught (LEARNINGS.md), and the overlay each lesson suggests
| Id | Lesson | Rule (textbook values, fixed now) |
|---|---|---|
| O2 | Mid-caps fell 28% in 2018-19 while NIFTY rose | O1, but on our own broad index: equal weight of size ranks 1-500, above its 200-day average |
| O3 | One yes/no switch sells everything near the low | Three votes, checked weekly: NIFTY > 200-day, broad index > 200-day, over 50% of ranks 1-500 above their own 200-day average. Exposure = votes / 3 |
| O4 | Falls come with rising volatility | Exposure = min(1, 15% / the book's own 60-day volatility), weekly, moved only when it changes by 10 points or more |
| O5 | Month-end checks react 13-14% late | O1 checked weekly, with a 2% band each side against whipsaw |
| O6 | The first leg down is fast | Halve when the broad index closes 10% below its 60-day high; restore when it closes above its 50-day average. Daily check |
| O7 | Single stocks collapse between checks | Weekly: sell a holding 25% below its highest close since purchase; hold cash until the next rebalance |
| O8 | The owner's own limit | Halve when the book is 10% below its peak; restore at -5% or after 6 months |
| O9 | O3 and O7 fix different problems | O3 + O7 together (the only combination allowed) |

Left out: futures hedges (S7 showed the cost, and NIFTY rose while mid-caps fell), VIX (no history before 2008), pledge data (no free history), an industry cap (no point-in-time map).

## Stage 1: design sample, 2011-2026
All overlays on all three books, after costs, trades at the next session's VWAP. Report return, worst fall, Calmar (excess return / worst fall), average exposure, switches a year, and the
gap to the static match. **Choose at most two** by one number: the Calmar gain over the static match, averaged over the three books. Neighbour values shown, never chosen.

## Stage 2: sealed test, 2001-2009, one run
The chosen overlays, O1 and static matches, on all three books. An overlay **passes** if in at least two of three books it (a) cuts the worst fall by a third or more against O0,
(b) costs no more than 2 points a year of return against O0, and (c) beats its static match on Calmar. Otherwise it is rejected, whatever 2011-2026 showed.

## Limits stated in advance
- Few crashes: about four in each sample. A pass is encouraging, not proof.
- Before 2010: no ISIN in the files (identity by symbol), patchy corporate-action records (splits rebuilt from clean overnight price ratios), missing dividends, far lower turnover in mid-caps, higher real costs.
  The comparison is always the same book with and without the overlay, so these errors mostly cancel. Absolute returns before 2010 will not be quoted as achievable.
- The main study's top 5 was chosen under its own frozen rules. A passing overlay is offered as an improved version, labelled as such.
