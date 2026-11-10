# QMIM Final Project: Volatility-Managed Momentum

MATH5220 Quantitative Methods in Investment Management, Fall 2026.
Fallback topic: industry momentum with a no-trade band.

## Setup
```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run sequence
| Step | Script | Owner | Input | Output |
|---|---|---|---|---|
| 1 | `01_get_data.py` | Kyle (Person 2) | Ken French Data Library (download) | `data/raw/*.zip`, `data/clean/*.csv`, `data/DATA_REPORT.md` |
| 2 | `02_data_summary.py` | Kyle (Person 2) | `data/clean/merged_*.csv` | `outputs/data_summary.md`, `outputs/*.png` |
| 3 | `03_get_momentum_deciles.py` | Kyle (Person 2) | Ken French 10 momentum deciles (download) | `data/clean/mom10_*.csv`, section in `DATA_REPORT.md` |
| 4 | `04_dev_example.py` | Kyle (Person 2) | `data/clean/*.csv`, **1927-1999 only** | `outputs/dev_example.md` |
| 5 | *(full backtest, evaluation run after freeze)* | Aryan (Person 3) | `data/clean/*.csv` | TBD |

## Data conventions (please follow in later scripts)
- Returns are **decimals** (0.01 = 1%). Monthly rows are dated at **month end**.
- `UMD` is already a long-short (excess) return; do not subtract RF from it.
- Use **daily UMD only to estimate volatility**; compute strategy returns from **monthly UMD**
  (compounded daily long-short returns differ from the published monthly factor).
- A signal or exposure used in month t may only use data available at the end of month t-1.
- `data/raw/` holds the original downloads and is never edited.
- **Development period = 1927-1999.** No script may load 2000-2026 returns for the managed strategy until the
  specification is frozen (design review, Nov 12). `04_dev_example.py` truncates every input at 1999-12-31 and asserts it.

## Folders
- `data/raw/`: original Ken French zip files (public data, kept for reproducibility)
- `data/clean/`: parsed CSVs
- `outputs/`: tables and figures

## Disclosure
Generative AI tools (Claude) were used to help draft code and documentation; all outputs were checked by the team.
