# Change log

## 2026-12-03, later (Kyle)
- Merged Patrick's review of slides 7-8 (PR #2). Slide 7 shows both strategies' returns in Jan 2001 and Apr 2009
  and the net drawdown gap as run (29.1 points) and at matched volatility (11.4 points, post hoc). Slide 8 shows
  the before-cost alpha with 95% intervals next to the after-cost Sharpe difference. The 21- and 252-day alpha
  intervals were not printed by `05_evaluate.py`; they are computed after the run with the script's formula
  (alpha ± 1.96 × alpha / t) from the estimates saved in `outputs/eval_headline.json`.
- Final slides for the results freeze: `Presentation/QMIM_Group1_Final_Presentation_v3.pdf` (exported from
  PowerPoint) and `.pptx`. Over Patrick's version, slide 8 adds a line on the course feedback (inverse-volatility
  vs equal weights inside the legs, before costs: Sharpe 0.31 vs 0.32) and the slide 7 notes keep the January 2001
  failure case. Replaces the v2 files, which remain in the history. No code, data or results changed.
- Slide 1 (edited in PowerPoint for v3): the alpha label now reads "annual alpha before costs relative to UMD",
  and the crash statistic compares the managed worst month (−10.6%) with the baseline at matched volatility
  (−13.3%, post hoc) instead of the raw baseline (−21.0%). The raw Test 3 comparison stays on slide 7.

## 2026-12-03 (Aryan; written on the `aryan` branch on Dec 1, merged Dec 3)
Review work that was not logged at the time: most of it did not require a push (reviews were sent to Kyle), so it is
recorded here.
- Dec 1 (backtest review):
  - Reviewed `05_evaluate.py` and the evaluation results against the frozen design specification, focusing on implementation correctness, statistical methodology, cost assumptions and performance measurement.
  - Identified backtest improvements concerning maximum drawdown calculations, synthetic-data testing and isolation of future evaluation reruns.
  - Reviewed the distinction between statistically significant gross alpha, inconclusive net Sharpe improvement and downside risk reduction.
  - Preserved the original evaluation results and the frozen research protocol; no evaluation rerun was performed.
- Nov 10-12 (design review):
  - Reviewed and refined the written research design, focusing on methodological consistency, statistical inference and alignment between the design specification and Python implementation.
  - Reviewed the Newey-West HAC lag-selection rule and clarified that the lag length depends on the sample size rather than remaining constant between the development and evaluation periods.
  - Reviewed Kyle's code and the reported results alongside the revised design review document, checking whether the implementation and results were consistent with the written research design. Proposed final methodological clarifications before submission and specification freeze.
- October (proposal and research plan):
  - Contributed to the selection and development of volatility-managed momentum as the primary research strategy, considering economic motivation, empirical testability and data availability.
  - Refined the primary research question and identified potential data sources and an alternative research strategy.
  - Contributed to the division of project responsibilities and initial research plan, including shared review and validation responsibilities.

## 2026-12-03 (Kyle)
- Added `ResearchPlan/QMIM_Group1_Research_Plan.pdf`: the one-page research plan as submitted on Oct 29, 2026,
  unchanged. It contains the recommendation rule applied in `cost_assumptions.md`. Added the `ResearchPlan/`,
  `DesignReview/` and `Presentation/` folders to the README folder list. Documentation only; no code, data or
  results changed.
- Merged Daniel's update to `research_methodology.md` (commit 1c4093b): how each of the three papers motivates
  the design, the 12% to 6% target change, and why the baseline k_bar is 0.601. Numbers checked against
  `outputs/dev_example.md` and `outputs/posthoc_diagnostics.md`; removed a stray "$". Documentation only.

## 2026-12-02 (Jai)
- Added `cost_assumptions.md`: the cost and financing assumptions (frozen Nov 12), their sources, how they changed before
  the freeze, what the evaluation shows about costs, and the recommendation from the rule in the research plan (Revise).
  Documentation only; no code, data or results changed. A few extra numbers (Sharpe-equal break-even c of about 85 bp and
  a financing sensitivity table) were computed from `outputs/eval_monthly_series.csv` and are labelled post hoc.

## 2026-12-01, later (Kyle)
- Added `Presentation/QMIM_Group1_Final_Presentation_v2.pdf`: presentation slides, version 2 (10 main slides and
  appendix A1-A6), exported from PowerPoint. Numbers come from `outputs/evaluation_results.md` and
  `outputs/posthoc_diagnostics.md`; no code, data or results changed. Draft for team confirmation before the
  Dec 3 results freeze. The earlier draft `QMIM_Group1_Presentatation_NewFinal.pptx` is kept for reference.

## 2026-12-01 (backtest review)
- Corrected maximum drawdown to include initial wealth as a peak and aligned the drawdown chart with the calculation.
  Added synthetic-data checks for strategy timing, exposure, baseline and cost mechanics, drawdown, and rerun isolation.
- Clarified that CSVs are read before development-period filtering. A future authorized evaluation rerun now writes all
  artifacts to a separate run folder rather than overwriting the original series, tables, or figures.
- The official evaluation was not rerun, and its report and artifacts were not changed by this review.
- Merged into main on 2026-12-01 (Kyle) after checks: unit tests pass; the development self-check
  passes; re-running steps 4 and 6 reproduces outputs/dev_example.md and outputs/posthoc_diagnostics.*
  unchanged. The drawdown correction does not change the drawdowns that can be recomputed from the
  saved monthly series (57.78, 38.71, 65.67, 13.01 and 36.53; 30.48 and 49.06 without the crash
  months). Drawdowns for the 21- and 252-day windows and the secondary table were not recomputed.
- Pinned package versions in requirements.txt to those used for the evaluation run
  (pandas 3.0.6, numpy 2.5.4, matplotlib 3.11.2, requests 2.34.2; Python 3.14.7).
- Merged `research_methodology.md` (Daniel): a methodology note. Documentation only; no code,
  data or results changed.

## 2026-11-30, later (Kyle)
- Added `06_posthoc_diagnostics.py` and `outputs/posthoc_diagnostics.md` / `.json`: post hoc diagnostics for the final
  slides (return decomposition, crash losses at equal volatility, underlying-cost thresholds, development-sample
  quintile chart). Computed from the saved monthly series `outputs/eval_monthly_series.csv` (and 1927-1999 data for the
  quintile chart). The evaluation was not re-run and `outputs/evaluation_results.md` is unchanged. These numbers are
  not pre-specified tests.

## 2026-11-30 (Kyle)
- Added `05_evaluate.py` (evaluation of the specification frozen at the design review, Nov 12) and the development
  self-check `outputs/selfcheck_dev*`, committed as `ed24db8` before the evaluation sample was read. The self-check on
  1927-1999 reproduces `outputs/dev_example.md` (k_bar 0.601, net Sharpe 0.36 vs 0.15, t(alpha) 4.43).
- **Evaluation run once**: 2026-11-30 08:56 EST, code at commit `ed24db8` (no uncommitted changes), bootstrap seed 5220,
  sample 2000-01 to 2026-08 (320 months). No `--rerun`. Results: `outputs/evaluation_results.md`, `outputs/eval_*`.
- Headline numbers (copied from `outputs/evaluation_results.md`):
  - Test 1 (gross spanning regression): alpha = 1.93% p.a., beta = 0.34, HAC t(alpha) = 2.90 (L = 5, T = 320);
    95% interval [0.62%, 3.23%] p.a. Interval above zero: supports the hypothesis.
  - Test 2 (net, c 10 bp, u 50 bp): Sharpe managed -0.14 vs baseline -0.26; difference 0.11; bootstrap 95% interval
    [-0.05, 0.27] (s.e. 0.08; 9.4% of resamples <= 0). Interval contains zero: inconclusive. Both net Sharpe ratios are
    negative at base costs (gross Sharpe: managed 0.40, UMD and baseline 0.13).
  - Test 3 (net): worst month managed -10.57% (2001-01) vs baseline -20.99% (2009-04); maximum drawdown 36.53% vs 65.67%.
  - Break-even: scaling cost c = 189 bp per dollar traded. Break-even u is not defined (the script prints nan): mean
    exposure is 0.52 for the managed strategy vs 0.60 for the baseline in this sample, so a higher u widens the mean gap
    (10.82 / 12.78 / 14.73 bp per month at u = 0 / 25 / 50, c = 10) instead of closing it.
  - Robustness 1 (volatility window; net Sharpe managed vs baseline, difference, bootstrap interval; alpha, t):
    21 days: -0.22 vs -0.26, 0.03, [-0.15, 0.21]; 1.97% p.a., t = 2.66.
    252 days: -0.13 vs -0.26, 0.13, [-0.03, 0.28]; 1.77% p.a., t = 2.79.
  - Robustness 2 (excluding 2001-01 and 2009-03 to 2009-05; 316 months): net Sharpe managed -0.03 vs baseline -0.08,
    difference 0.05, interval [-0.08, 0.17] (inconclusive); alpha = 1.39% p.a., t = 2.99; worst month -5.17% vs -10.22%;
    maximum drawdown 30.48% vs 49.06%.
  - Secondary (leg-level weights, gross Sharpe): EW legs constant 0.07, vol-managed 0.32; IV legs constant 0.06,
    vol-managed 0.31; IV minus EW (both vol-managed) -0.00, bootstrap interval [-0.03, 0.02].
- Implementation notes:
  (a) Each strategy starts in Jan 2000 and pays the cost of building its position in that month, as in step 4.
  (b) Break-even scaling cost uses the difference in trading between the two strategies (step 4 ignored the baseline's
      first-month trade: 115 vs 116 bp on 1927-1999).
  (c) For the 21- and 252-day windows, k_bar is re-matched on 1927-1999.
- Deviations from the design review: none in the specification (rule, baseline, tests, bootstrap, costs, robustness
  months and secondary comparison were checked against the design review text). Two points to keep in mind when reading
  the results: the pre-specified break-even u cannot be given as a number in this sample (above); and k_bar was matched
  on 1927-1999 and frozen, so gross volatility is not equal in the evaluation sample (managed 6.71% vs baseline 10.61%
  p.a.) and Test 3 compares losses at unequal volatility.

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
