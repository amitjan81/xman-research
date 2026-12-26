# Changes after the 2026-12-26 freeze (date | file | what | why: bug / data / clarification)
- 2026-12-26 | build_reference.py | data | Cash = DSP Liquid Fund NAV for ALL years. The ruled splice to the 1D rate failed its own check (0.90
  points a year in 2016-2018 against a 0.5 limit; 0.54 in 2019-2026). One series also sets a higher, stricter cash hurdle. Decided before any strategy ran.
- 2026-12-26 | DESIGN.md | data | Adjustment factors come from NSE's corporate-actions feed, not PREVCLOSE, which was checked to be unadjusted.
- 2026-12-26 | build_reference.py | data | NIFTYBEES 2012-2018 trails the built TRI by 1.07 points a year. Yahoo carries no NIFTYBEES dividends at all; 2019-2026
  agrees within 0.16. ETF dividends before that are therefore missing, which slightly understates S1 and S2 in the build period.
- 2026-12-26 | build_panel.py, common.py | data | Panel validated before any strategy ran: no missing cash days, 2 missing F&O days (2013-10-09, 2021-03-30), 1,162 split/bonus
  events of which 3 differ from the price move by over 25%. All 19 remaining liquid moves above 40% are real events. Eight splits added by hand (MANUAL).
  LTGILTBEES trades only about Rs 5-6 lakh a day at the median: a Rs 20 lakh gilt sleeve needs a feasibility note.
- 2026-12-26 | engine.py | data [A] | ETF opening prices contain stub prints: NIFTYBEES "opens" over 4% from both the previous close and the day's close on 150 of
  3,226 days, often by exactly 13%. ETF fills stay at the t+1 open, but an open more than 2% from the day's VWAP is replaced by the VWAP. Mode n_vwapfill uses VWAP throughout.
- 2026-12-26 | engine.py | data [A] | 30 renames of 2010-11 had split one company into two ids (files without ISIN, e.g. NAGARCONST -> NCC). Joined by hand table RENAMED.
- 2026-12-26 | engine.py | data [A] | M2's manual table of merger ratios did not exist; added as MERGED (scheme terms, used only if price parity is within 30%). First run used
  10% and refused true schemes (GRUH, STER, two with preference shares), so widened before any strategy result was read. Later-listing successors: value held at last price until then.
  Mergers after 2022 were entered from public terms, prices not looked at; the final run writes out/mergers_equity_final.csv for review. Cash buy-outs keep the half-price rule (mode n_scrapfull = full price).
- 2026-12-26 | engine.py | bug [A] | "Listed at least 252 sessions" now counts the signal day itself; the first version needed 253 and started stock books a month late.
- 2026-12-26 | run_equity.py | clarification [A] | Books start invested: signal on the last session of 2010, first trade 2011-01-03 (S1 at that day's close). S8 and S9 need a price 252
  sessions back, so their first signal is January 2011; S2a needs 12 month-ends, also January 2011.
- 2026-12-26 | engine.py | clarification [A] | The 1% order cap applies to stocks only. E1 and C1 call their ETFs unconstrained; the cap would leave JUNIORBEES, MON100 and gilt almost unbought. Mode n_etfcap applies it.
- 2026-12-26 | engine.py | clarification [A] | Cap applies per name per day, to sells too (the rest goes next session). Buys that do not fill lapse. Orders are sized in shares at the signal close; buys shrink pro rata if cash is short. Fractional shares.
- 2026-12-26 | run_equity.py | clarification [A] | Size rank is taken among eligible names. A holding outside its size band (top 200; 101-500 for S11) has no rank and is sold. A holding moved to BE keeps its rank but cannot be newly bought.
- 2026-12-26 | run_equity.py | clarification [A] | Volatility uses total returns; momentum and highs use split-adjusted prices without dividends. S9's 6-month leg = price 21 sessions ago / 126 sessions ago. S9 z-scores over the top 200, not trimmed.
- 2026-12-26 | run_equity.py | clarification [A] | S12: volume against the mean of the 60 sessions before the event; no second entry while a name is held; slots due for sale next session count as free.
- 2026-12-26 | engine.py | clarification [A] | MON100: a NAV dated t is published after the open of t+1, so signals and premium on day t use the NAV of t-1. Premium is tested at month-ends only. In S2a a blocked MON100 weight stays in cash.
- 2026-12-26 | run_equity.py | clarification [A] | S2b: a change in any sleeve resets every held sleeve to 20%. S1: the 5-point test covers the cash weight too.
- 2026-12-26 | run_equity.py | clarification [A] | Baselines: B_ERC = NIFTY/gold/gilt by inverse 252-day volatility, fully invested, reset each March, gilt from its 12th month-end. B_5ETF: an ETF joins at its 10th month-end, as in S2b; no premium rule.
- 2026-12-26 | engine.py | data | [PM] Added PEL -> PIRAMALFIN 1:1 (2025) to the merger table before the final run, from public scheme terms; no strategy result looked at.
