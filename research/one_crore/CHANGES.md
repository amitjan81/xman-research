# Changes after the 2026-12-26 freeze (date | file | what | why: bug / data / clarification)
- 2026-12-26 | build_reference.py | data | Cash = DSP Liquid Fund NAV for ALL years. The ruled splice to the 1D rate failed its own check (0.90
  points a year in 2016-2018 against a 0.5 limit; 0.54 in 2019-2026). One series also sets a higher, stricter cash hurdle. Decided before any strategy ran.
- 2026-12-26 | DESIGN.md | data | Adjustment factors come from NSE's corporate-actions feed, not PREVCLOSE, which was checked to be unadjusted.
- 2026-12-26 | build_reference.py | data | NIFTYBEES 2012-2018 trails the built TRI by 1.07 points a year. Yahoo carries no NIFTYBEES dividends at all; 2019-2026
  agrees within 0.16. ETF dividends before that are therefore missing, which slightly understates S1 and S2 in the build period.
- 2026-12-26 | build_panel.py, common.py | data | Panel validated before any strategy ran: no missing cash days, 2 missing F&O days (2013-10-09, 2021-03-30), 1,162 split/bonus
  events of which 3 differ from the price move by over 25%. All 19 remaining liquid moves above 40% are real events. Eight splits added by hand (MANUAL).
  LTGILTBEES trades only about Rs 5-6 lakh a day at the median: a Rs 20 lakh gilt sleeve needs a feasibility note.
