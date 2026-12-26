# ₹1 crore portfolio — charter (written 2026-12-26, before any strategy was tested)

## Mandate (owner)
- ₹1 crore cash, India market. Target 15–30% a year. **Max drawdown the owner can sit through: 15% (₹15 lakh).**
- Instruments: stocks and ETFs, index futures, stock futures, hedged options only (max loss known upfront).
- Execution: fully automated, intraday allowed. Research only: no orders are placed.
- Deliverable: **top 5 strategies**, ranked, with a suggested split of the ₹1 crore. Loop until that exists.
- Earlier studies are reference only; they do not limit the search.
- Learn from every loss: each finalist gets a dissection of its losing periods and their root cause.

## Team
Portfolio manager (orchestrator), quant strategist, stock analyst, back tester, risk manager (Opus);
independent senior quant reviewer (Fable) signs off the design before results and the results after.

## Data
- NSE bhavcopies, cash and F&O, 2010 → 2026-12-24 (`fetch_bhavcopy.py`): all listed names, incl. later-delisted.
- NSE F&O membership by month (2016-01 →); Dhan 1-min candles for ~317 F&O names 2018 →.
- NIFTY option minute chains 2020-01 → 2026-03 (`/home/ranjab/niftyoption/data`).
- Yahoo daily: indices, India VIX, ETFs (gold, NASDAQ, liquid, gilt), adjusted prices.
- niftyindices.com factor-index history where available.

## Rules
- **No survivorship:** universes are built from what traded on that day (bhavcopy), never today's lists.
- **No look-ahead:** signals from data up to day t trade at day t+1 open or later.
- **Periods:** build 2011–2018 (2010 is warm-up), check 2019–2022, final check 2023-01 → 2026-12. The final period is run ONCE
  per frozen strategy. It is not pristine: published factors and earlier studies have seen part of it.
- **Few parameters:** textbook values fixed in advance, neighbours shown for sensitivity. No searching for the best cell.
- **Every trial is logged,** including failures, and the count is used to deflate Sharpe.
- **Costs:** brokerage, STT, stamp, exchange fee, GST, slippage by liquidity; current rates applied to
  all history (conservative) unless stated. Futures and options on actual lot sizes at ₹1 crore.
- **Returns:** after costs, before and after tax (STCG 20%, LTCG 12.5%, F&O at 30% slab, plus cess).
  Idle cash earns the liquid-fund rate, shown separately from strategy profit.
- **Benchmarks:** NIFTY 50 total return, and the same capital in liquid funds.

## Ranking (fixed now)
Primary: net Sharpe (excess over cash) and return ÷ max drawdown (Calmar), both on 2019–2026.
Must also: be positive in the final period; survive doubled slippage; not depend on one year or one trade;
fit ₹1 crore in whole lots; add something to the other four (low correlation).
Every strategy is also shown **scaled to a 15% drawdown**, with a block-bootstrap range for drawdown.
If fewer than five pass, say so. Do not lower the bar to fill the list.
