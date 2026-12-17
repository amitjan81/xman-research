# NIFTY weekly iron condor — backtest (owner request 2026-12-17)

## Rules (owner-specified; written before any result)
- **Data (owner: use ranjab's option data):** `/home/ranjab/niftyoption/data/`
  - `kaggle_2020_2024/nifty_options` (minute OHLC, full chain) for expiries ≤ 2024-10-31;
  - `corrected/expiry_date=*` (minute ltp, full chain) for later expiries, to 2026-03-24.
  - `dhanData/` (to Dec 2026) holds only ATM ± 10 strikes (±500 pts): cannot price the 700-pt wing → not used.
- **Cycle:** weekly. Open on the first trading day after each weekly expiry, trade the next weekly expiry.
- **Entry:** 09:20 minute close. ATM = NIFTY spot at 09:20 rounded to 50.
  Sell ATM+300 CE and ATM−300 PE; buy ATM+700 CE and ATM−700 PE (400-pt wings).
- **Stop:** whole condor; exit all 4 legs at the first minute (close prices, last-known price for a
  leg with no print) where loss ≥ net credit, i.e. cost to close ≥ 2 × credit. Then flat until next cycle.
- **Otherwise** hold to expiry; settle at intrinsic on NIFTY's last minute close of expiry day.
- **Costs:** 0.5 pt slippage per leg per transaction; ₹20/order + 18% GST; STT 0.0625% (0.1% from
  2024-10-01) on sold premium, 0.125% of intrinsic on exercised ITM legs; exchange 0.05% of premium;
  converted to points at a fixed 75-unit lot. P&L reported per unit (points) and ₹ per 75-lot.
- **Report:** trades, win rate, mean, total, max drawdown, by year, return on max risk (400 − credit),
  and a dissection of every losing trade (owner's standing rule).

## Fable design review (round 1) — changes applied before results
- Settlement on NSE official close (Kite daily close), not the last minute bar.
- Entry legs priced from same-day prints in 09:15–09:20 (else ≤ 5 min after); print ages logged.
- Entry day = first FULL regular session after expiry (has 09:20 bar, ≥ 300 bars): Muhurat days skipped forward.
- Expiries from listed contracts; Tuesday switch (2025-09) handled; gap check logged.
- Stop tagged gap (09:15 bar) / stale (any leg's last trade > 5 min); sensitivities: 2-minute confirm,
  fresh-only trigger, next-minute fill, stop-exit slippage 1/2/3 pts per leg, no stop.
- Costs: exercise STT only on ITM long legs; exchange 0.035% from 2024-10-01; GST on brokerage+exchange;
  stamp on buys; no brokerage on legs settled at expiry.
- Spot = Kite 1-min for both eras (the `corrected` chain's spot is Kite already).
- Stitch check on Oct 2024 (both sources): credit within 0.7 pt, same exits, P&L within 0.5 pt.

## Result (primary, owner's rules) — 314 weekly trades, Jan 2020 – Mar 2026
- Skipped 12 cycles: 9 in Jan–Apr 2020 (700-pt wing never printed by 09:25), 2 others with a missing
  short strike, 1 data artefact (two expiries a day apart in Jun 2023).
- **Net +8.5 pts/trade (t 1.9), win 57%, total +2,681 pts (≈ ₹2.0 lakh per 75-lot over 6.2 yrs),
  max drawdown −464 pts, worst trade −218.** Credit median 60 pts; max risk ≈ 332 pts.
- By year (pts/trade): 2020 +14.4, 2021 +1.4, 2022 +13.8, 2023 +5.5, 2024 +7.0, 2025 +18.5, 2026 (Q1) −28.6.
- After the Tuesday-expiry switch (Sep 2025): −7.2/trade (30 trades).
- Exits: 189 at expiry (+61 avg), 125 stopped (−71 avg). Stops: 65 put side, 60 call side; 24 at the
  09:15 open (gap), avg −88 (1.3× credit). No stop fired on a stale leg (max leg age 5 min).
- Sensitivities (pts/trade): 2-min confirm +8.3; next-minute fill +8.1; stop-exit slippage 1/2/3 pts per
  leg +7.7 / +6.2 / +4.6; **no stop −2.3** (win 71%).

## Loss dissection (owner's rule)
- 136 losing trades: 125 stops, 11 expiry losses (all settled beyond a short strike, avg −31).
- **The stop earns its keep:** stopped trades would have averaged −98 if held vs −71 stopped; but 37%
  of them would have ended profitable (stop regret).
- **Gap risk is the tail:** 19 of 24 gap stops lost > 1.2× credit; the worst trades are overnight gaps
  or trend weeks (e.g. 2026-03-02 −218 gap-down, Apr 2025 tariff weeks, Feb 2022 war, Oct 2022).
- **Credit is the strongest descriptor:** top-quartile credit (> 91 pts) +28.6/trade, 32% stopped;
  bottom quartile (< 37) −1.1, 48% stopped. Equivalently short strike ≤ 0.9 ATM straddles away: +27.2;
  > 1.3 straddles: −1.1. A 300-pt short is far in calm weeks (tiny credit, stop only ~2× tiny) and
  near in volatile weeks. Descriptive only — candidates for a separate pre-registered test.
