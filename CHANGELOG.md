# Change log

## 2026-11-10 (Kyle)
- Added `03_get_momentum_deciles.py`: downloads the Ken French 10 portfolios formed on prior (2-12) returns,
  daily and monthly, for the secondary leg-level specification (response to proposal feedback on stock-level scaling).
- Added `04_dev_example.py`: data-to-result example for the design review, development period (1927-1999) only:
  trailing volatility, exposure k, volatility-matched baseline, assumed costs/financing, HAC spanning regression,
  exposure diagnostics for sigma* and k_max, and the secondary leg-level specification.
- Finding: daily UMD is positively autocorrelated (lag-1 0.17), so sqrt(252)-scaled daily volatility understates
  monthly volatility; realized managed volatility is about 1.5-1.6 x sigma*. With sigma* = 12% and k_max = 2 the cap
  binds in 33% of development months; proposed sigma* = 6% (cap binds in 0.9%). Team to confirm before the freeze.

## 2026-10-19 (Kyle)
- Added `01_get_data.py`: downloads UMD and FF3 (daily, monthly), parses, checks, writes `DATA_REPORT.md`.
- Clarified in the data report why daily-compounded UMD differs from monthly UMD; design rule: daily data for volatility only.
- Added `02_data_summary.py`: descriptive statistics, worst 10 UMD months, volatility persistence, two figures.
- Added README, requirements, .gitignore.
