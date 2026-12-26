# Does a steady climb beat a lottery jump? Quality score for the 52-week-high strategy (S11u)
Owner idea, 2026-12-26: "consistent performer vs lottery stock jump ... a stock makes two moves to reach 52 week high compared to other stock which makes 50 moves then the one with 50 moves is better".
**v2, FROZEN before any run; Fable review APPROVE WITH CHANGES, all applied (section at the end wins).** Window 2021-01 to 2026-12 (seen data; older prices only for warm-up). A pass is a candidate for paper trading, not proof.

## Measures (past 252 sessions ending at the signal close, adjusted prices, textbook definitions)
| | Measure | Better when |
|---|---|---|
| M1 steps | sign(12-month return) x (share of down days - share of up days): the "frog in the pan" measure of Da, Gurun and Warachka (2014) | lower |
| M2 jump share | the 5 best daily log returns / the sum of all positive daily log returns | lower |
| M3 smooth trend | R-squared of log price on time | higher |
| M4 recent lottery | mean of the 5 best daily returns of the last 21 sessions (MAX effect) | lower |

## Selection
Everything else stays as in S11u (ranks 101-500, monthly, 30 names, equal weight, costs, 1% cap, Rs 15 lakh sleeve). At each month-end take the 90 names closest to their high, then rank those 90 by quality:
buy the best 30; keep a holding while it is in the 90 and in the best 60 on quality.
- **V1 (primary):** average rank of M1 to M4. **V2 (the owner's idea alone):** M1.
- Reverse check: the WORST 30 on V1 (jumpy names). If quality matters, it should do clearly worse.
Single measures M2, M3 and M4 are shown, never chosen. Weights are equal and not tuned.

## Judged against
S11u as frozen, and 500 random picks of 30 from the same 90 with the same keep rate (isolates quality from the change of pool).

## Pass rule (V1 or V2, each on its own)
(a) Sharpe above S11u; (b) worst fall no deeper than S11u; (c) 95th percentile or better against the random picks on Sharpe (97.5th, as two versions are tried); (d) higher return than the reverse portfolio in both 2021-23 and
2024-26; (e) (a) still holds at doubled slippage. Also shown: after-tax return, turnover, alpha, October 2024 onward, win rate, and the single-stock collapses avoided or missed.

## Not possible
Business quality (profit growth, debt, cash flow, pledging) needs figures as known on each past date. We have no free source, and today's figures would leak the future.

## Fable rulings (frozen)
- **Definitions:** 252 sessions to the signal close, on adjusted returns. Zero-return days count as neither up nor down but stay in the 252. Fewer than 200 traded days = worst quality rank, not removed. M1 includes the last month
  (skip-month version shown only). M3 = R-squared x sign of the slope. V1 = mean of the four ranks within the 90; ties by the 12-1 return.
- **Comparator S11u\*:** rerun on the same basis as every variant: Rs 15 lakh start, fresh on the last close of 2020, 1% cap at that size. A trade day that is a special session (market traded value under 40% of its 20-session median)
  moves to the next normal session.
- **Placebo:** same pool, buy and keep rules, quality order replaced by a random order redrawn every month; 1,000 runs per version, fixed seed, same costs.
- **Pass = all of:** (a) Sharpe above S11u\*; (b) worst fall no deeper; (c) 97.5th percentile or better on Sharpe (the main evidence); (d) higher return than its own reverse (worst 30) in 2021-23 and in 2024-26;
  (e) (a) at doubled slippage; (f) (a) at the median of 20 monthly reading days. If both pass, V1 is offered.
- **Power:** if a version shares more than 20 of 30 names with S11u\* on average, say the test is weak. Six seen years cannot show that the tilt works out of sample; a pass earns paper trading, not capital.
