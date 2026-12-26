# Can the high-return strategies keep their return with smaller falls? (owner request 2026-12-26)

**v3, FROZEN before any overlay was run.** Fable design review: APPROVE WITH CHANGES, all applied. No rule changes after the run.
Window 2021-01 to 2026-12 (owner: latest 5-6 years only); older prices only warm up the indicators. **This is seen data:** nothing here is out of sample.
**What it cannot show:** six years with a handful of corrections and no crash cannot prove that an exit rule works, or that it protects in a 2008- or 2020-type crash. Only forward paper trading can.
**Expected result, stated first:** nothing passes. If so, the answer is that owning less does as well as timing exits.

## Books and comparators
S8u (calm then momentum), S9u (momentum), S11u (52-week high), all always invested. O0 = no overlay. O1 = today's filter (NIFTY above its 200-day average, monthly). **Static match** =
constant exposure equal to the overlay's own average, reset monthly, with costs. An exit signal is worth having only if it beats simply owning less.

## Falls (rule: broad index, equal weight of size ranks 1-500, 10% or more below its peak; `falls.py`, run before any overlay)
| # | Peak | Low | Recovered | Broad | NIFTY | Gold |
|---|---|---|---|---|---|---|
| 1 | 2021-10-18 | 2021-12-20 | 2022-01-14 | -10.9 | -9.9 | +2.1 |
| 2 | 2022-01-17 | 2022-06-20 | 2022-12-02 | -22.7 | -15.7 | +5.5 |
| 3 | 2022-12-14 | 2023-03-28 | 2023-05-23 | -13.3 | -8.8 | +8.3 |
| 4 | 2024-02-07 | 2024-03-13 | 2024-04-05 | -10.9 | +0.4 | +4.2 |
| 5 | 2024-09-24 | 2025-03-03 | 2026-06-19 | -24.4 | -14.2 | +13.3 |
| 6 | 2026-08-28 | 2026-10-23 | not yet | -11.4 | -6.3 | -11.4 |

## Overlays (five; O2, O5 and O9 of the draft were dropped as redundant or overfitted)
- **O3 votes:** weekly; one vote each for NIFTY above its 200-day average, the broad index above its own, and over 50% of ranks 1-500 above their own. Exposure 0, 1/3, 2/3 or 1; trade only when the count changes.
- **O4 volatility target:** weekly; min(1, 15% / 60-day volatility of the shadow book's daily returns); moved only when it changes by 10 points or more.
- **O6 fast first leg:** daily; halve when the broad index closes 10% below its 60-day high; restore when it closes above its 50-day average; after a restore the high counts only closes since then.
- **O7 single-stock stop:** weekly; sell a holding 25% below its highest close since the start of its current holding spell. The money stays in cash until that name's next scheduled rebalance (its tranche for
  S9u); it returns only if the shadow book still selects it.
- **O8 book limit:** daily; halve when the shadow book is 10% below its running peak; restore at -5% or after 126 sessions, when the peak resets to that day.

## Mechanics
- Shadow book: each book runs at full exposure, continuing from the frozen 2011 run. Actual holdings = exposure x shadow holdings, pro rata. Re-entry buys back the shadow holdings. Book and overlay trades
  net into one order per name; frozen cost model and 1% cap on actual net trades; cash earns the frozen cash series.
- Signal at the close, trade at the next session's VWAP. Weekly signals run on each of 5 weekdays; monthly ones on each of 20 sessions of the month. Books' own rebalance dates never move. **The median check day decides.**
- Regression first: O0 must reproduce the frozen S8u, S9u and S11u returns exactly. O1 on S8u is reconciled with the frozen S8.

## Pass rule (median check day, same values for all books, at least 2 of 3 books)
(a) worst fall smaller by a quarter or more against O0; (b) costs at most 2 points a year against O0; (c) higher Martin ratio (excess over cash / ulcer index) than the static match;
(d) placebo percentile of 98 or more on the Martin ratio, median over the books (bar = 1 - 0.10/5): 1,000 circular shifts of the overlay's own exposure path, at least 63 sessions, same costs; for O7, the same
number of random held names sold on each stop date; (e) (c) still holds with any one fall removed, in all but at most one case.
Every passing overlay is reported; only the one with the highest median Martin gain is offered. Calmar, each fall on its own, switches a year, average exposure and after-tax differences are shown for all.

## Presentation
A pass = "candidate for paper trading, designed and evaluated on the same seen six years", shown beside the original, never in its place; at least 6 months of paper trading before capital.
No claim that the 15% limit is met, nor of protection against crashes, overnight gaps, locked limits or regulator news. The 2021-2026 re-ranking of the main study is descriptive: the frozen selection is
S8, S2b and S1, killed trials stay killed, and six-year Sharpe ratios carry an error of about 0.4.
