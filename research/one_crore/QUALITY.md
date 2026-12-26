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

## Result (2026-12-26): neither version passes. Fable: signed off with wording changes, applied
| 2021-26, before tax | S11u* now | V1 combined | V2 steps only | Jumpiest on V1 | Jumpiest on M1 | Random picks, median (95% range) |
|---|---|---|---|---|---|---|
| Return a year | 23.8 | 25.6 | 22.1 | 23.6 | 24.1 | 21.2 (16.1 to 26.7) |
| Sharpe | 0.96 | 1.03 | 0.80 | 0.86 | 0.93 | 0.81 (0.58 to 1.04) |
| Worst fall | -26.0 | -27.2 | -31.0 | -27.2 | -26.9 | -27.7 |
| After tax | 19.5 | 20.9 | 18.0 | 18.8 | 19.2 | |
| Since October 2024 | 8.6 | 6.6 | -0.4 | 8.7 | 13.0 | |
| Closed trades losing over 30% | 4 | 2 | 5 | 10 | 10 | |
- **V1** passes (a), (e), (f) and fails (b) worst fall, (c) 96.6th percentile against 97.5, and (d): level with the jumpy names in 2021-23.
- **V2** passes only (f). It is an ordinary random pick (45th percentile).
- **All of V1's edge came from 2021.** V1 less S11u*, points by year: +17.5, 0, -4.2, +8.4, -1.6, -5.8. Without 2021 it trails S11u* (2.34x against 2.40x), and since October 2024 it is behind.
- Against the jumpy names, steady ones led in 2021 and lagged in 2022, 2023 and 2026.
- Closed trades losing over 30%: V1 2, S11u* 4, jumpiest names 10. Too few to prove anything, and V1's worst fall was no smaller.
- M2 alone (jump share) shows the best figures (27.1%, Sharpe 1.05). It was shown only, so promoting it now would be choosing after the result. It is not a candidate.
- **Decision: S11u* stays unchanged; V1 is dropped, with no shadow paper trade.** If the owner wants to watch it, log it as "failed test, not a candidate"; it could replace S11u* only after 36 months of live data that beat S11u* and 97.5% of random picks.
- Special sessions moved: 2021-11-04, 2022-10-24, 2023-11-12, 2024-03-02, 2024-05-18, 2024-11-01, 2025-10-21, 2026-11-08.
- Names shared with S11u*: 13 to 15 of 30, so the test had room to show a difference.
