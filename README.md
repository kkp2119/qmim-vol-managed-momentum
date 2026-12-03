# QMIM Final Project: Volatility-Managed Momentum

MATH5220 Quantitative Methods in Investment Management, Fall 2026.
Fallback topic: industry momentum with a no-trade band.

## Setup
```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
The results in this repository were produced with Python 3.14.7 and the package versions pinned in `requirements.txt`.

## Run sequence
| Step | Script | Owner | Input | Output |
|---|---|---|---|---|
| 1 | `01_get_data.py` | Kyle (Person 2) | Ken French Data Library (download) | `data/raw/*.zip`, `data/clean/*.csv`, `data/DATA_REPORT.md` |
| 2 | `02_data_summary.py` | Kyle (Person 2) | `data/clean/merged_*.csv` | `outputs/data_summary.md`, `outputs/*.png` |
| 3 | `03_get_momentum_deciles.py` | Kyle (Person 2) | Ken French 10 momentum deciles (download) | `data/clean/mom10_*.csv`, section in `DATA_REPORT.md` |
| 4 | `04_dev_example.py` | Kyle (Person 2), Aryan (Person 3) review and changes| `data/clean/*.csv`, **1927-1999 only** | `outputs/dev_example.md` |
| 5 | `05_evaluate.py` | Kyle (Person 2), run Nov 30; Aryan (Person 3) to review | `data/clean/*.csv` | `outputs/evaluation_results.md`, `outputs/eval_*` |
| 6 | `06_posthoc_diagnostics.py` | Kyle (Person 2) | `outputs/eval_monthly_series.csv` (and `data/clean/merged_*.csv`, 1927-1999 only) | `outputs/posthoc_diagnostics.md`, `outputs/posthoc_diagnostics.json` |

Step 5 evaluates the specification frozen at the design review (Nov 12, 2026):
```bash
python 05_evaluate.py --sample dev    # self-check on 1927-1999 only; must print SELF-CHECK PASSED (writes outputs/selfcheck_dev*)
python 05_evaluate.py --sample eval   # evaluation run, 2000-01 to 2026-08; repeats the self-check first
```
The evaluation is run once: if `outputs/evaluation_results.md` exists, the script refuses to run. A correction needs
`--rerun "reason"` and a CHANGELOG entry. Any authorized rerun writes its report, series, table, headline JSON, and
figures to a new `outputs/runs/evaluation-*/` directory; the original evaluation artifacts remain in place.

Run the focused strategy and backtest checks without running the evaluation:
```bash
python -m unittest discover -s tests -v
```
These tests use synthetic data and check timing, exposure, the baseline, costs, drawdown, and output isolation.

The numbers from step 6 are post hoc: they were computed after the evaluation run from the saved monthly series and
are not pre-specified tests.

## Data conventions (please follow in later scripts)
- Returns are **decimals** (0.01 = 1%). Monthly rows are dated at **month end**.
- `UMD` is already a long-short (excess) return; do not subtract RF from it.
- Use **daily UMD only to estimate volatility**; compute strategy returns from **monthly UMD**
  (compounded daily long-short returns differ from the published monthly factor).
- A signal or exposure used in month t may only use data available at the end of month t-1.
- `data/raw/` holds the original downloads and is never edited.
- **Development period = 1927-1999; evaluation period = 2000-01 to 2026-08.** The specification was frozen at the design
  review (Nov 12, 2026). The evaluation sample was opened on 2026-11-30 by `05_evaluate.py` (one run, code at commit
  `ed24db8`; results in `outputs/evaluation_results.md`). `04_dev_example.py` still truncates every input at 1999-12-31
  and asserts it. Both step 4 and step 5 read each full CSV into memory before filtering the development inputs;
  observations after the development cutoff are excluded from the development calculations.

## Folders
- `ResearchPlan/`: one-page research plan as submitted on Oct 29, 2026
- `DesignReview/`: data and research-design review (Nov 12, 2026); the specification was frozen here
- `Presentation/`: final presentation slides
- `data/raw/`: original Ken French zip files (public data, kept for reproducibility)
- `data/clean/`: parsed CSVs
- `outputs/`: tables and figures
- `research_methodology.md`: plain-language note on the rationale, what the tests establish,
  limitations and future work (Daniel)
- `cost_assumptions.md`: cost and financing assumptions, their sources, cost results and the
  recommendation (Jai)

## Disclosure
Generative AI tools (Claude) were used to help draft code and documentation; all outputs were checked by the team.
