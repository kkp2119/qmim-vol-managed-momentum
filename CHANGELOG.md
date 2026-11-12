# Change log

## 2026-11-10, later (Kyle; from team review)
- Added an underlying cost u x k_t per month to 04_dev_example.py (UMD re-formation plus rebalancing after NAV drift),
  charged to both strategies in proportion to exposure. Base u = 50 bp (close to Novy-Marx and Velikov 2016, about
  48 bp/month for UMD); sensitivity 0 and 25 bp. Reason: mean exposure is 0.88 (managed) vs 0.60 (baseline), so these
  costs do not cancel. Removed the claim that the baseline trades only at inception.
- Dev result (design check): net Sharpe managed 0.36 vs baseline 0.15 at u = 50 (0.91 vs 0.53 at u = 0); break-even u ~ 108 bp.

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
