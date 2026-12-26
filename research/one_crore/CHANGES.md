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
- 2026-12-26 | derivs_engine.py, run_derivatives.py | new [B] | Futures, option and stock-leg engine and the trials S3 S4 S5 S7 S10 S13 S14 S15 with their baselines. Kill tests: kills_derivatives.py -> out/kills_derivatives.csv.
- 2026-12-26 | derivs_engine.py | bug [B] | Fixed after first dev results were seen, none for a better number: S3 could not see December 2009 and started a month late; F&O rows with contracts but no
  open/high/low carry a stale close and are no longer tradable; S7 age now counts the two 2010 sessions off the shared calendar, so the book starts invested on 2011-01-03 like S6 (this LOWERED S7);
  share-swap mergers and early symbol renames use the same public terms as the equity engine; a merged holding waits at its last price if the successor is not yet listed (removed a dependence on later data).
- 2026-12-26 | derivs_engine.py | data [B] | Extraordinary dividends: NSE adjusted the futures contract, so the drop is not a loss. Applied when the dividend is at least about 10% of price to 2018-08, 5% to 2022-06, 2% after,
  AND the futures price really fell by it (42 cases to 2022). Thresholds were inferred from prices, not from circulars. Ordinary dividends are left alone, as briefed.
- 2026-12-26 | derivs_engine.py | data [B] | fut.parquet has no turnover or lot size: futures turnover = contracts x lot x settlement, lot = greatest common divisor of open interest over the contract's last 21 sessions.
- 2026-12-26 | derivs_engine.py | clarification [B] | Sessions = common.calendar(). On the 2 missing F&O days nothing trades, marks are carried and orders wait. Contracts are keyed by expiry month (February 2014 changed its date).
  A lot is sized on last night's equity when it is opened or rolled. A stock with no next contract is closed at the roll; a contract withdrawn early settles at its last mark.
- 2026-12-26 | run_derivatives.py | clarification [B] | S3: size from the last weekly close, also at a month-end entry; nearest lot; resized only when the target is a full lot away. B_NIFTYconst and B_DELTA: fractional lots, reset monthly,
  at the average exposure of the whole run (hindsight, baseline only). S4: put chain on calendar-day time to expiry; margin = maximum loss + 2% of short notional. S5: 6 lots; the window that began in December 2010 is skipped.
- 2026-12-26 | run_derivatives.py | clarification [B] | S7 rolls one session before expiry (E4's own text) while all others roll two before (n_roll2 shows the difference); hedge resized at each month-end while TF is off.
  S10: 12 and 6 month returns end 21 sessions ago and start 273 and 147 ago; first book June 2011 (needs 13 months). S13-S15: beta shrunk 0.6b+0.4 for ranking and hedge, needs 240 of 252 days.
- 2026-12-26 | run_derivatives.py | clarification [B] | S14: beta is the shrunk one as of t-1; both the 60-day sd and the 60-day median exclude day t; no second trade in a name already held; exit at the close 20 sessions after entry.
  S15: the book's 126-day volatility is that of its own realised daily excess return. B_S10mid: beta to NIFTY MIDCAP 50 (MIDCAP SELECT has too little history), lot 17.1%, 2 bps.
- 2026-12-26 | verify_derivatives.py | data [B] | Check (e) could not be done as asked: the minute files hold only the front weekly expiry, so the monthly chain is absent on all 36 S4 entry days. Replaced by exits (monthly is then the front
  expiry) and by strike choice on the front weekly chain.
- 2026-12-26 | terms.py, engines, run_equity.py, common.py, evaluate.py, kills_all.py | [PM] Fable pre-final rulings applied, development data only: ETF books obey the 1% order cap
  (uncapped shown as n_nocap); cash buy-outs pay the documented offer price (within 2% of the last price in every case), half price kept as n_half; swap terms for
  9 more companies that disappeared after 2022, taken from a names-only list; extra 0.2% cash fee removed (regular plan NAV is already net); twin kill tests; S13 industry
  test only when profit is positive; ranks among passers only; drawdown bootstrap; S4 deflation counting in-house option trials; S1 hurdle flag.
- 2026-12-26 | after the final run | data | [PM] Errors found by the independent checker, NOT rerun (results stay as frozen): five splits missing from the feed (CAPLIPOINT 2016-10-19 1:5, BHAGERIA
  2016-10-26 1:2, KPRMILL 2016-11-29 1:2, KNRCON 2016-12-13 1:5, DAAWAT 2017-02-07 1:10): zero effect on S8 and S11u, other trials not tested. Three merger ratios fail price parity
  (JSLHISAR, TV18BRDCST, ISMTLTD): refused by the engine and held by neither. S8 skipped its January 2011 entry because prices start in 2010: with it, about 14.5% a year, not 15.4%.
  S8's month-end filter date is the best of 20 possible reading days: plan on about 13% a year. The gilt ETF now trades about Rs 4 crore a day; "Rs 5-6 lakh" was the median to 2022.
- 2026-12-26 | overlay.py | new [D] | Drawdown study (DRAWDOWN.md v3). Readings below were fixed before any overlay result was seen; no rule was changed.
- 2026-12-26 | overlay.py | clarification [D] | "Actual holdings = exposure x shadow holdings": the actual book copies the shadow's own fills, scaled by k = exposure x actual equity / shadow equity, then applies its own 1% cap, locks,
  lapsing buys, cash limit and costs to the net trades. So O0 is the frozen book at any size, including its cap (S11u is about 90% invested). k is set anew when the overlay changes, when the book itself
  rebalances (any tranche) and, for the static match, at each month-end; between those days exposure drifts with prices. Regression is exact at the frozen book's own size (Rs 3.8-5.2 crore at the end of 2020);
  at Rs 1 crore the flat Rs 15.34 fee per sale costs 0.03-0.12% in six years.
- 2026-12-26 | overlay.py | clarification [D] | Overlay states run from the start of the data, so the state on 2020-12-31 is already warmed up; O4 and O8 read the shadow's returns since 2011. Start holdings cost nothing to acquire.
- 2026-12-26 | overlay.py | clarification [D] | Weekly check on weekday d = the last session on or before each calendar d (holiday: previous session's close, trade at the next session). Monthly check = month-end and the 19 sessions before it,
  so the frozen S8 date is one of the 20; December 2026 has 4 sessions left after the 24th (28-31).
- 2026-12-26 | overlay.py | clarification [D] | O3 breadth: share of ranks 1-500 (eligible names, split-adjusted close, 200 closes needed) above their own average. O4: sample deviation x sqrt(252); moves when the new target is 10 points or more from the
  one in force. O6: 60 closes including today; after a restore the high counts the restore day's close and later ones. O8: at -5% the old peak stays; only the 126-session restore resets it.
- 2026-12-26 | overlay.py | clarification [D] | O7: split-adjusted closes; the spell is that of the actual book (first close after a fill, per tranche), starting for the 2020-12-31 holdings at their real entry date. A name that returns starts a new spell.
  A stop on the tranche's own rebalance day waits for the next one. A name already on its way out is not stopped again.
- 2026-12-26 | overlay.py | clarification [D] | Average exposure = 1 - cash/equity, daily mean. The static multiplier is solved so that its realised average equals the overlay's. Median check day = middle Martin ratio (lower middle for the 20 days of O1),
  chosen per book; every criterion is read on that one run. A book passes on (a) (b) (c) (e) together; an overlay needs 2 such books and (d). (e) = 5 of 6 removals. Leave-one-out years are scaled by sessions kept.
- 2026-12-26 | overlay.py | clarification [D] | Placebo: 1,000 different shifts of 63 to 1,421 sessions, full engine, no approximation. For O7 the random names come from those held and not already stopped; they return at their tranche's next rebalance.
- 2026-12-26 | overlay.py | clarification [D] | Tax: FIFO lots as in risk.py, start holdings bought on 2020-12-31, tax leaves the book on 31 March, dividends at 31.2%, losses carried 8 years. Shown with the last year accrued and also with everything sold on the last day.
- 2026-12-26 | capped.sh | ops | [PM] The first overlay.py run (40 workers, no memory cap) exhausted the box at about 17:10 UTC and was killed before any overlay result was written. Heavy runs now go through capped.sh.
- 2026-12-26 | overlay.py | bug [D] | Memory: the tax step imported risk.py, which loads the whole price panel (1.8-2.1 GB private) in every worker. The tax class is now copied; an ordinary worker needs about 10 MB of its own.
  10 workers, finished pieces kept on disk, always run through capped.sh. No rule or number depends on this.
- 2026-12-26 | overlay.py | bug [D] | Two faults in the checks, none in the tests: the first early-warning table compounded returns without the 1 (book columns were empty), and the look-ahead test asked for bit-equal O4 paths, where
  a different column count changes the last digit (largest gap 2e-14). It now reports the gap and flags anything above 1e-9.
- 2026-12-26 | overlay.py | clarification [D] | Early-warning description: a sign's level is the median over the six falls of its worst reading in the 20 sessions before the peak, and again of its reading when the broad index is
  first 5% down. Both levels use hindsight, which flatters the signs. Readings within 20 sessions of each other count as one alarm. A round trip is a "whipsaw" if the full book stood higher at the buy-back than at the sale.
- 2026-12-26 | final_size.py, final_split.py | data | [PM] Fable ruling D2: S11u rerun with its order cap at a Rs 15 lakh sleeve (99% invested, not 86-90%). 20/15/30/25/10 fails (-15.8% uncapped); stepped down to 18/12/30/30/10 (-14.7%).
