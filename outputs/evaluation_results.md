# Evaluation results, frozen specification (Jan 2000 - Aug 2026)

Run: 2026-11-30 08:56 EST; code: commit ed24db8; python 3.14.7, pandas 3.0.6, numpy 2.5.4; bootstrap seed 5220.

## 0. Specification (frozen at the design review, Nov 12, 2026; nothing is chosen in this script)
- Managed: r_M,t = k_t x UMD_t, k_t = min(sigma*/sigma_hat_(t-1), k_max), sigma* = 6%, k_max = 2; sigma_hat = sqrt(252) x std of the last 126 daily UMD returns through the last trading day of month t-1.
- Baseline: constant k_bar x UMD with k_bar = 0.601, set on 1927-1999 and held fixed.
- Costs (assumptions): scaling c x 2|dk| (base c = 10 bp); underlying u x k per month (base u = 50 bp); financing 0.75% p.a. x k. Both strategies pay all three. Each strategy starts in the first month of the sample and pays the cost of building its position in that month.
- Sample: 2000-01 to 2026-08, 320 months. Returns are monthly excess returns.

## 1. Main results
| strategy | mean % p.a. | vol % p.a. | Sharpe | worst month % | max drawdown % | mean k |
|---|---|---|---|---|---|---|
| UMD (k = 1), gross | 2.25 | 17.65 | 0.13 | -34.36 | 57.78 | 1.00 |
| Baseline k_bar = 0.601, gross | 1.35 | 10.61 | 0.13 | -20.65 | 38.71 | 0.60 |
| Baseline k_bar = 0.601, net (c 10, u 50) | -2.71 | 10.61 | -0.26 | -20.99 | 65.67 | 0.60 |
| Managed, gross | 2.69 | 6.71 | 0.40 | -10.34 | 13.01 | 0.52 |
| Managed, net (c 10, u 50) | -0.94 | 6.67 | -0.14 | -10.57 | 36.53 | 0.52 |

## 2. Test 1: value beyond constant exposure (gross)
- r_M = alpha + beta x UMD: alpha = 1.93% p.a., beta = 0.34, HAC t(alpha) = 2.90 (Newey-West, L = 5, T = 320).
- 95% interval for alpha: [0.62%, 3.23%] p.a. Reading: 95% interval above zero: supports the hypothesis.

## 3. Test 2: risk-matched Sharpe-ratio difference (net, base costs)
- Sharpe managed -0.14 vs baseline -0.26; difference = 0.11.
- Circular block bootstrap (12-month blocks, 10,000 resamples, seed 5220): 95% interval [-0.05, 0.27], bootstrap s.e. 0.08, share of resamples with difference <= 0: 9.4%. Reading: 95% interval contains zero: inconclusive (pre-specified reading, not evidence against).
- Average exposure: managed 0.52, baseline 0.60. Gross volatility: managed 6.71%, baseline 10.61% p.a. (k_bar was matched on 1927-1999, so the two need not be equal here; a Sharpe ratio does not depend on the level of k_bar apart from the first-month cost).

## 4. Test 3: crash losses (net, base costs)
- Worst month: managed -10.57% (2001-01) vs baseline -20.99% (2009-04).
- Maximum drawdown: managed 36.53% vs baseline 65.67%.

## 5. Exposure and implementation
- k: mean 0.52, min 0.13, max 1.63; months at the cap: 0.0%; gross exposure = 2k, so on average 1.05x NAV (cap 4x).
- Mean |dk| per month = 0.041; trading from scaling = 0.99x NAV per year (both legs), on top of UMD's own turnover, which the underlying cost u stands for.
- Realized managed volatility / sigma* = 1.12.

## 6. Cost sensitivity
| strategy | Sharpe managed | Sharpe baseline | difference | mean gap bp/month |
|---|---|---|---|---|
| c = 10 bp, u = 0 bp | 0.33 | 0.08 | 0.24 | 10.82 |
| c = 10 bp, u = 25 bp | 0.09 | -0.09 | 0.18 | 12.78 |
| c = 10 bp, u = 50 bp | -0.14 | -0.26 | 0.11 | 14.73 |
| c = 25 bp, u = 0 bp | 0.30 | 0.08 | 0.22 | 9.59 |
| c = 25 bp, u = 25 bp | 0.07 | -0.09 | 0.16 | 11.54 |
| c = 25 bp, u = 50 bp | -0.16 | -0.26 | 0.09 | 13.50 |
| c = 50 bp, u = 0 bp | 0.27 | 0.08 | 0.18 | 7.53 |
| c = 50 bp, u = 25 bp | 0.03 | -0.09 | 0.12 | 9.49 |
| c = 50 bp, u = 50 bp | -0.20 | -0.26 | 0.05 | 11.44 |

- Net mean gap, managed minus baseline, at base costs: 14.7 bp per month.
- Break-even scaling cost c: 189 bp per dollar traded; break-even underlying cost u: nan bp per unit of k per month (the cost level at which the mean gap is zero, the other cost at its base value; a value below the base case means the managed strategy does not cover its extra cost at base assumptions; nan means the managed strategy has no higher exposure or trading than the baseline).

## 7. Robustness 1: volatility window (k_bar re-matched on 1927-1999 for each window)
| strategy | k_bar | mean k | Sharpe managed net | Sharpe baseline net | difference | boot 2.5% | boot 97.5% | alpha % p.a. | t(alpha) | worst month % | max drawdown % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 126 days (primary) | 0.60 | 0.52 | -0.14 | -0.26 | 0.11 | -0.05 | 0.27 | 1.93 | 2.90 | -10.57 | 36.53 |
| 21 days | 0.65 | 0.59 | -0.22 | -0.26 | 0.03 | -0.15 | 0.21 | 1.97 | 2.66 | -8.69 | 49.73 |
| 252 days | 0.59 | 0.49 | -0.13 | -0.26 | 0.13 | -0.03 | 0.28 | 1.77 | 2.79 | -7.13 | 34.56 |

## 8. Robustness 2: excluding the largest crash months
Months removed (net returns are computed on the full series first, then these months are dropped):
| strategy | UMD % | k | managed net % | baseline net % |
|---|---|---|---|---|
| 2001-01 | -25.36 | 0.41 | -10.57 | -15.58 |
| 2009-03 | -11.80 | 0.16 | -2.03 | -7.43 |
| 2009-04 | -34.36 | 0.15 | -5.14 | -20.99 |
| 2009-05 | -12.54 | 0.13 | -1.76 | -7.87 |

- 316 months remain. Sharpe net: managed -0.03 vs baseline -0.08; difference 0.05, 95% bootstrap interval [-0.08, 0.17]. Reading: 95% interval contains zero: inconclusive (pre-specified reading, not evidence against).
- Spanning regression without these months: alpha = 1.39% p.a., t = 2.99 (L = 5; the remaining months are treated as consecutive).
- Worst month: managed -5.17% vs baseline -10.22%; maximum drawdown: managed 30.48% vs baseline 49.06%.

## 9. Secondary: leg-level weights (2000-01 to 2026-08; gross, reported separately from the primary test)
| strategy | mean % p.a. | vol % p.a. | Sharpe | worst month % | max drawdown % | mean k |
|---|---|---|---|---|---|---|
| EW legs, constant (k_bar 0.51), gross | 0.73 | 10.51 | 0.07 | -18.12 | 36.59 | 0.51 |
| EW legs, vol-managed, gross | 2.03 | 6.42 | 0.32 | -8.79 | 14.35 | 0.42 |
| IV legs, constant (k_bar 0.52), gross | 0.58 | 9.94 | 0.06 | -18.00 | 35.95 | 0.52 |
| IV legs, vol-managed, gross | 2.00 | 6.41 | 0.31 | -8.79 | 14.16 | 0.44 |

- Sharpe difference, IV vol-managed minus EW vol-managed: -0.00, 95% bootstrap interval [-0.03, 0.02].
- Average weight on D1 inside the loser leg: IV 0.266 vs EW 0.333; on D10 inside the winner leg: IV 0.273. Correlation of the EW decile spread with UMD: 0.958.

## 10. Files written
- outputs/eval_results_table.csv, outputs/eval_monthly_series.csv, outputs/eval_headline.json
- outputs/eval_cumulative.png, outputs/eval_exposure.png, outputs/eval_drawdown.png
