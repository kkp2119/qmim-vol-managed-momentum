# Change log

## 2026-10-19 (Kyle)
- Added `01_get_data.py`: downloads UMD and FF3 (daily, monthly), parses, checks, writes `DATA_REPORT.md`.
- Clarified in the data report why daily-compounded UMD differs from monthly UMD; design rule: daily data for volatility only.
- Added `02_data_summary.py`: descriptive statistics, worst 10 UMD months, volatility persistence, two figures.
- Added README, requirements, .gitignore.
