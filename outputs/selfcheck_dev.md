# Self-check on the development sample (1927-1999 only)

Run: 2026-11-30 08:48 EST; code: commit e579992; python 3.14.7, pandas 3.0.6, numpy 2.5.4; bootstrap seed 5220.
Development sample only. These numbers check the code; they are not evaluation evidence.

## 0. Specification (frozen at the design review, Nov 12, 2026; nothing is chosen in this script)
- Managed: r_M,t = k_t x UMD_t, k_t = min(sigma*/sigma_hat_(t-1), k_max), sigma* = 6%, k_max = 2; sigma_hat = sqrt(252) x std of the last 126 daily UMD returns through the last trading day of month t-1.
- Baseline: constant k_bar x UMD with k_bar = 0.601, set on 1927-1999 and held fixed.
- Costs (assumptions): scaling c x 2|dk| (base c = 10 bp); underlying u x k per month (base u = 50 bp); financing 0.75% p.a. x k. Both strategies pay all three. Each strategy starts in the first month of the sample and pays the cost of building its position in that month.
- Sample: 1927-05 to 1999-12, 872 months. Returns are monthly excess returns.

## 1. Main results
| strategy | mean % p.a. | vol % p.a. | Sharpe | worst month % | max drawdown % | mean k |
|---|---|---|---|---|---|---|
| UMD (k = 1), gross | 9.16 | 15.73 | 0.58 | -52.61 | 78.44 | 1.00 |
| Baseline k_bar = 0.601, gross | 5.51 | 9.46 | 0.58 | -31.62 | 53.01 | 0.60 |
| Baseline k_bar = 0.601, net (c 10, u 50) | 1.45 | 9.45 | 0.15 | -31.95 | 67.74 | 0.60 |
| Managed, gross | 9.47 | 9.46 | 1.00 | -14.54 | 22.90 | 0.88 |
| Managed, net (c 10, u 50) | 3.36 | 9.34 | 0.36 | -14.82 | 44.81 | 0.88 |

## 2. Test 1: value beyond constant exposure (gross)
- r_M = alpha + beta x UMD: alpha = 4.93% p.a., beta = 0.50, HAC t(alpha) = 4.43 (Newey-West, L = 6, T = 872).
- 95% interval for alpha: [2.75%, 7.11%] p.a. Reading: 95% interval above zero: supports the hypothesis.

## 3. Test 2: risk-matched Sharpe-ratio difference (net, base costs)
- Sharpe managed 0.36 vs baseline 0.15; difference = 0.21.
- Circular block bootstrap (12-month blocks, 10,000 resamples, seed 5220): 95% interval [0.06, 0.34], bootstrap s.e. 0.07, share of resamples with difference <= 0: 0.2%. Reading: 95% interval above zero: supports the hypothesis.
- Average exposure: managed 0.88, baseline 0.60. Gross volatility: managed 9.46%, baseline 9.46% p.a. (k_bar was matched on 1927-1999, so the two need not be equal here; a Sharpe ratio does not depend on the level of k_bar apart from the first-month cost).

## 4. Test 3: crash losses (net, base costs)
- Worst month: managed -14.82% (1939-09) vs baseline -31.95% (1932-08).
- Maximum drawdown: managed 44.81% vs baseline 67.74%.

## 5. Exposure and implementation
- k: mean 0.88, min 0.19, max 2.00; months at the cap: 0.9%; gross exposure = 2k, so on average 1.76x NAV (cap 4x).
- Mean |dk| per month = 0.075; trading from scaling = 1.80x NAV per year (both legs), on top of UMD's own turnover, which the underlying cost u stands for.
- Realized managed volatility / sigma* = 1.58.

## 6. Cost sensitivity
| strategy | Sharpe managed | Sharpe baseline | difference | mean gap bp/month |
|---|---|---|---|---|
| c = 10 bp, u = 0 bp | 0.91 | 0.53 | 0.38 | 29.76 |
| c = 10 bp, u = 25 bp | 0.64 | 0.34 | 0.29 | 22.84 |
| c = 10 bp, u = 50 bp | 0.36 | 0.15 | 0.21 | 15.92 |
| c = 25 bp, u = 0 bp | 0.88 | 0.53 | 0.35 | 27.50 |
| c = 25 bp, u = 25 bp | 0.61 | 0.34 | 0.27 | 20.58 |
| c = 25 bp, u = 50 bp | 0.33 | 0.15 | 0.18 | 13.66 |
| c = 50 bp, u = 0 bp | 0.84 | 0.53 | 0.30 | 23.73 |
| c = 50 bp, u = 25 bp | 0.56 | 0.34 | 0.22 | 16.81 |
| c = 50 bp, u = 50 bp | 0.28 | 0.15 | 0.13 | 9.89 |

- Net mean gap, managed minus baseline, at base costs: 15.9 bp per month.
- Break-even scaling cost c: 116 bp per dollar traded; break-even underlying cost u: 108 bp per unit of k per month (the cost level at which the mean gap is zero, the other cost at its base value; a value below the base case means the managed strategy does not cover its extra cost at base assumptions; nan means the managed strategy has no higher exposure or trading than the baseline).

## 7. Robustness 1: volatility window (k_bar re-matched on 1927-1999 for each window)
| strategy | k_bar | mean k | Sharpe managed net | Sharpe baseline net | difference | boot 2.5% | boot 97.5% | alpha % p.a. | t(alpha) | worst month % | max drawdown % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 126 days (primary) | 0.60 | 0.88 | 0.36 | 0.15 | 0.21 | 0.06 | 0.34 | 4.93 | 4.43 | -14.82 | 44.81 |
| 21 days | 0.65 | 1.02 | 0.29 | 0.16 | 0.13 | -0.04 | 0.29 | 5.66 | 4.53 | -16.98 | 56.31 |
| 252 days | 0.59 | 0.83 | 0.35 | 0.15 | 0.21 | 0.06 | 0.33 | 4.46 | 4.07 | -13.37 | 42.95 |

## 8. Robustness 2: excluding the largest crash months
Months removed (net returns are computed on the full series first, then these months are dropped):
| strategy | UMD % | k | managed net % | baseline net % |
|---|---|---|---|---|
| 1932-07 | -45.63 | 0.23 | -10.45 | -27.76 |
| 1932-08 | -52.61 | 0.21 | -11.14 | -31.95 |

- 870 months remain. Sharpe net: managed 0.40 vs baseline 0.28; difference 0.12, 95% bootstrap interval [0.01, 0.22]. Reading: 95% interval above zero: supports the hypothesis.
- Spanning regression without these months: alpha = 3.48% p.a., t = 5.19 (L = 6; the remaining months are treated as consecutive).
- Worst month: managed -14.82% vs baseline -19.24%; maximum drawdown: managed 38.14% vs baseline 45.22%.

## 9. Secondary: leg-level weights (1927-05 to 1999-12; gross, reported separately from the primary test)
| strategy | mean % p.a. | vol % p.a. | Sharpe | worst month % | max drawdown % | mean k |
|---|---|---|---|---|---|---|
| EW legs, constant (k_bar 0.51), gross | 4.93 | 9.37 | 0.53 | -29.05 | 51.56 | 0.51 |
| EW legs, vol-managed, gross | 8.37 | 9.37 | 0.89 | -12.67 | 24.53 | 0.72 |
| IV legs, constant (k_bar 0.52), gross | 4.74 | 9.37 | 0.51 | -29.25 | 52.53 | 0.52 |
| IV legs, vol-managed, gross | 8.22 | 9.37 | 0.88 | -12.65 | 23.97 | 0.74 |

- Sharpe difference, IV vol-managed minus EW vol-managed: -0.02, 95% bootstrap interval [-0.03, -0.00].
- Average weight on D1 inside the loser leg: IV 0.293 vs EW 0.333; on D10 inside the winner leg: IV 0.290. Correlation of the EW decile spread with UMD: 0.972.

## 10. Files written
- outputs/selfcheck_dev_results_table.csv, outputs/selfcheck_dev_monthly_series.csv, outputs/selfcheck_dev_headline.json
- outputs/selfcheck_dev_cumulative.png, outputs/selfcheck_dev_exposure.png, outputs/selfcheck_dev_drawdown.png
