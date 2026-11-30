# Post hoc diagnostics for the final slides

**Post hoc.** Computed after the evaluation run (Nov 30, 2026) from `outputs/eval_monthly_series.csv`. None of this is a pre-specified test; it does not re-run or change the evaluation. Slides label these numbers "post hoc".

## A. Development sample (1927-1999): next-month UMD by trailing-volatility quintile
| strategy | months | trailing vol % p.a. | next-month mean % p.a. | next-month vol % p.a. |
|---|---|---|---|---|
| Q1 | 175.00 | 4.10 | 11.38 | 7.38 |
| Q2 | 174.00 | 5.79 | 14.78 | 9.15 |
| Q3 | 174.00 | 7.15 | 11.33 | 10.68 |
| Q4 | 174.00 | 9.64 | 7.49 | 13.14 |
| Q5 | 175.00 | 17.37 | 0.87 | 28.41 |

## B. Where the return goes, 2000-01 to 2026-08 (% p.a.; c = 10 bp, u = 50 bp)
| strategy | gross | scaling cost | underlying cost | financing | net |
|---|---|---|---|---|---|
| managed | 2.69 | -0.10 | -3.14 | -0.39 | -0.94 |
| baseline | 1.35 | -0.00 | -3.61 | -0.45 | -2.71 |

- Growth of $1, gross: managed 1.93, baseline 1.23; net: managed 0.73, baseline 0.42.

## C. Crash losses at equal volatility
The frozen k_bar was matched on 1927-1999. Here the baseline is rescaled by 0.633 (k_bar 0.380) so that its gross volatility equals the managed strategy's in this sample.
| strategy | mean % p.a. | vol % p.a. | Sharpe | worst month % | max drawdown % |
|---|---|---|---|---|---|
| Managed, gross | 2.69 | 6.71 | 0.40 | -10.34 | 13.01 |
| Baseline at equal volatility, gross | 0.86 | 6.71 | 0.13 | -13.07 | 26.02 |
| Managed, net | -0.94 | 6.67 | -0.14 | -10.57 | 36.53 |
| Baseline at equal volatility, net | -1.72 | 6.71 | -0.26 | -13.29 | 47.91 |

- Worst month, net: managed -10.57% (2001-01) vs baseline at equal volatility -13.29% (2009-04).

## D. Underlying cost thresholds (bp per unit of k per month, c at its base value)
- Net Sharpe ratios are equal at u = 94 bp (a Sharpe-based break-even; the pre-specified break-even, based on the mean gap, is not defined in this sample because the managed strategy has the lower average exposure).
- Managed net Sharpe is zero at u = 35 bp; baseline net Sharpe is zero at u = 12 bp.
