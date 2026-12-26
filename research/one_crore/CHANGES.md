# Changes after the 2026-12-26 freeze (date | file | what | why: bug / data / clarification)
- 2026-12-26 | build_reference.py | data | Cash = DSP Liquid Fund NAV for ALL years. The ruled splice to the 1D rate failed its own check (0.90
  points a year in 2016-2018 against a 0.5 limit; 0.54 in 2019-2026). One series also sets a higher, stricter cash hurdle. Decided before any strategy ran.
- 2026-12-26 | DESIGN.md | data | Adjustment factors come from NSE's corporate-actions feed, not PREVCLOSE, which was checked to be unadjusted.
- 2026-12-26 | build_reference.py | data | NIFTYBEES 2012-2018 trails the built TRI by 1.07 points a year. Yahoo carries no NIFTYBEES dividends at all; 2019-2026
  agrees within 0.16. ETF dividends before that are therefore missing, which slightly understates S1 and S2 in the build period.
