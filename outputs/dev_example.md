# Development-period example (1927-1999 only)

Rule: k_t = min(sigma*/sigma_hat_(t-1), k_max), sigma_hat from the last 126 daily UMD returns through the end of month t-1. Proposed sigma* = 6%, k_max = 2.
Baseline: constant k_bar x UMD, k_bar chosen so baseline volatility equals managed volatility on the same months.
Assumed costs: scaling 10 bp per $ traded on both legs (2|dk|); financing 0.75% p.a. x k, charged to both strategies.

## 1. Exposure diagnostics for sigma* and k_max (no performance used)
| strategy | months at cap % | mean k | realized vol % p.a. | realized / target |
|---|---|---|---|---|
| sigma*=6%, k_max=2 | 0.92 | 0.88 | 9.46 | 1.58 |
| sigma*=6%, k_max=3 | 0.00 | 0.88 | 9.46 | 1.58 |
| sigma*=8%, k_max=2 | 8.60 | 1.14 | 12.41 | 1.55 |
| sigma*=8%, k_max=3 | 0.11 | 1.17 | 12.61 | 1.58 |
| sigma*=10%, k_max=2 | 18.58 | 1.36 | 15.02 | 1.50 |
| sigma*=10%, k_max=3 | 3.33 | 1.46 | 15.72 | 1.57 |
| sigma*=12%, k_max=2 | 32.80 | 1.54 | 17.18 | 1.43 |
| sigma*=12%, k_max=3 | 8.60 | 1.71 | 18.61 | 1.55 |

Realized managed volatility is about 1.5-1.6 x sigma* because daily UMD returns are positively autocorrelated (lag-1 autocorrelation 0.17 in 1926-1999), so sqrt(252)-scaled daily volatility understates monthly volatility.

## 2. Primary specification (1927-05 to 1999-12, 872 months)
| strategy | mean % p.a. | vol % p.a. | Sharpe | worst month % | max drawdown % |
|---|---|---|---|---|---|
| UMD (k = 1) | 9.16 | 15.73 | 0.58 | -52.61 | 78.44 |
| Baseline k_bar = 0.601, net | 5.05 | 9.45 | 0.53 | -31.65 | 54.54 |
| Managed, gross | 9.47 | 9.46 | 1.00 | -14.54 | 22.90 |
| Managed, net (10 bp) | 8.62 | 9.44 | 0.91 | -14.58 | 24.08 |

- Mean k = 0.88; months at cap = 0.9%; mean |dk| per month = 0.075.
- Spanning regression (gross): r_M = 4.93% p.a. + 0.50 x UMD; HAC t(alpha) = 4.43 (Newey-West, L = 6).
- Net mean gap managed - baseline at 10 bp: 29.8 bp/month; break-even scaling cost ~ 206 bp per $ traded.
- Development statistics are for design checks only; inference is reported on 2000-2026 after the freeze.

## 3. Secondary leg-level specification (1927-05 to 1999-12)
Winner leg = deciles 8-10, loser leg = deciles 1-3 (value-weighted French deciles). EW = equal weights inside each leg; IV = weights proportional to 1/trailing volatility inside each leg (each leg still sums to $1, so the book stays dollar-neutral). Constant rows are scaled to the managed volatility.
| strategy | mean % p.a. | vol % p.a. | Sharpe | worst month % | max drawdown % |
|---|---|---|---|---|---|
| EW legs, constant (k_bar 0.51) | 4.93 | 9.37 | 0.53 | -29.05 | 51.56 |
| EW legs, vol-managed gross | 8.37 | 9.37 | 0.89 | -12.67 | 24.53 |
| IV legs, constant (k_bar 0.52) | 4.74 | 9.37 | 0.51 | -29.25 | 52.53 |
| IV legs, vol-managed gross | 8.22 | 9.37 | 0.88 | -12.65 | 23.97 |

- Average weight on the most extreme losers (D1) inside the loser leg: IV 0.293 vs EW 0.333; on D10 inside the winner leg: IV 0.290.
- Correlation of EW decile spread with UMD: 0.972.
