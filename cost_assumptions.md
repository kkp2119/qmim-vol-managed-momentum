# Costs, financing and recommendation

Owner: Jai Kamdar. Reviewer: Aryan Mishra. Written Dec 2, 2026, before the Dec 3 results freeze.

This is a documentation note. It does not change any code, data or results. Numbers come from
`outputs/evaluation_results.md` (the single evaluation run, Nov 30, 2026) and `outputs/posthoc_diagnostics.md`.
A few extra numbers were computed for this note from the saved series `outputs/eval_monthly_series.csv`. Each one is marked
**[post hoc, this note]**. None of them is a pre-specified test.

All cost and financing figures below are **assumptions**, not measurements.

## 1. Summary
- The cost model was frozen at the design review on Nov 12 and applied unchanged in the evaluation.
- Scaling trades are cheap. The managed strategy trades 0.99x NAV a year to change k, which costs 0.10% a year at c = 10 bp.
  The mean-gap break-even is c = 189 bp, and the Sharpe-equal break-even is about 85 bp [post hoc, this note]. Both are far
  above the 50 bp stress case.
- The cost that matters is u, the cost of running UMD itself. At u = 50 bp it takes 3.1% a year from the managed strategy and
  3.6% from the baseline, so both net Sharpe ratios are negative. The managed net Sharpe ratio is positive only if u is
  below about 35 bp a month. We do not measure u, and published estimates disagree widely (Section 3).
- Applying the recommendation rule fixed in the research plan gives **Revise**: no rejection condition is met, but the
  pilot conditions are not met either (Section 6). This matches slide 10.

## 2. The cost model (frozen Nov 12, 2026)
Exposure convention: k is the dollar value of the long leg, and of the short leg, per $1 of NAV. Gross exposure = 2k and
net exposure is about 0. Both strategies pay every cost below. Each strategy also pays the cost of building its position
in Jan 2000.

| Component | Formula, per month | Base | Sensitivity | Code |
|---|---|---|---|---|
| Scaling cost | c x 2\|k_t - k_t-1\| (both legs trade when k changes) | c = 10 bp per $ traded | 25, 50 bp | `COST_BP`, `net_of_costs` in `04_dev_example.py` |
| Underlying cost | u x k_t (UMD's own re-formation, plus trades that restore k after NAV drift) | u = 50 bp per unit of k | 0, 25 bp | `UNDERLYING_BP` |
| Long-leg financing | k_t x 0.50% / 12 (long leg pays RF + 0.50% p.a.) | 0.50% p.a. | none pre-specified | `FIN_SPREAD` |
| Short borrow fee | k_t x 0.25% / 12 | 0.25% p.a. | none pre-specified | `BORROW_FEE` |

Net excess return: r_t = k_t x UMD_t - scaling cost - u x k_t - k_t x 0.75% / 12. NAV and short proceeds earn RF, and RF
nets out of the excess return. The components are not netted against each other, which is conservative.

Independent check [this note]: re-implementing the formula from scratch reproduces the saved `managed_net` and
`baseline_net` series to within 1e-6 (rounding in the CSV), and gives the break-even c of 189 bp shown in the results.

## 3. Why these values

**Scaling cost, c = 10 bp per dollar traded.** This is a one-way cost on the dollars traded in both legs when k changes.
Because a change in k scales the whole UMD book up or down, the trade is a basket trade across the same stocks UMD holds.
Frazzini, Israel and Moskowitz (2018) use live institutional trades and find costs an order of magnitude below many academic
estimates. Spread-based academic estimates are higher for the small-cap losers in the short leg. The stress cases of 25 and
50 bp cover that range. As Section 5 shows, the conclusion does not depend on c.

**Underlying cost, u = 50 bp per unit of exposure per month.** UMD is a paper portfolio. It is re-formed monthly and its
own turnover is not in our data, so any holder of UMD, including the constant baseline, pays to run it. The base value is
close to Novy-Marx and Velikov's (2016) estimate of about 48 bp a month for UMD, based on effective bid-ask spreads.
Other evidence points both ways. Frazzini, Israel and Moskowitz (2018) find much lower costs for a large, cost-aware
trader. Patton and Weller (2020) find that, after implementation costs, typical mutual funds earn no return to momentum.
That spread of estimates is why we report u = 0, 25 and 50 bp and the u thresholds.

**Financing, RF + 0.50% on the long leg.** This is an assumed prime-broker spread. It is a simplification: it charges the
spread on the whole long leg, even though NAV could fund part of it.

**Borrow fee, 0.25% a year on the short leg.** This is the general-collateral rate. D'Avolio (2002) reports that borrowing a
value-weighted portfolio of all US stocks costs about 25 bp a year, and that most borrowed stocks are general collateral.
UMD's loser leg is tilted toward small, falling stocks, which are more often hard to borrow, so this value may be low.
Section 5 shows that financing has little effect on the comparison.

**Not modelled.** Price impact that grows with fund size (capacity), hard-to-borrow fees and recalls on specific stocks,
margin haircuts, management fees, taxes, and trading within the month. A live test would need these (see
`research_methodology.md`, future research).

## 4. How the assumptions changed before the freeze
| Date | Change | Reason |
|---|---|---|
| Oct 29 (proposal) | Scaling cost c (10, 25, 50 bp) and financing 0.75% p.a. x k | Initial assumptions |
| Nov 10 | Added the underlying cost u x k (base 50, sensitivity 0 and 25 bp) | Team review: the baseline is not costless after inception, and in development the managed strategy had higher mean exposure (0.88 vs 0.60), so these costs do not cancel |
| Nov 12 | sigma* changed from 12% to 6% | Exposure feasibility (the cap bound in 33% of development months), not performance; see the design review |

No cost parameter changed after the Nov 12 freeze.

## 5. What the evaluation says about costs (Jan 2000 to Aug 2026, 320 months)

**Where the return goes** (% a year; c = 10 bp, u = 50 bp; from `posthoc_diagnostics.md`, post hoc):

| Strategy | Gross | Scaling | Underlying | Financing | Net |
|---|---|---|---|---|---|
| Managed | 2.69 | -0.10 | -3.14 | -0.39 | -0.94 |
| Baseline | 1.35 | -0.00 | -3.61 | -0.45 | -2.71 |

**Scaling cost is small.** Mean |dk| is 0.041 a month, so scaling trades 0.99x NAV a year across both legs. That costs
0.86 bp a month at c = 10 bp [this note]. The pre-specified mean-gap break-even is c = 189 bp. The c at which the two net
Sharpe ratios are equal is lower, about 85 bp [post hoc, this note]. It is lower because both net means are negative: an
extra cost lowers the Sharpe ratio of the lower-volatility strategy (6.7% vs 10.6%) by more per bp. Either way, c would have
to be about 8x the base case to remove the gain.

**Underlying cost dominates, and it changes sign between samples.** Costs proportional to k favour whichever strategy has
the lower average exposure. In development the managed strategy had more exposure (0.88 vs 0.60). In evaluation it had less
(0.52 vs 0.60). So a higher u widens the mean gap in evaluation, and the pre-specified break-even u is not defined (the
script prints nan). The Sharpe-based thresholds replace it (post hoc, `posthoc_diagnostics.md`):
- The two net Sharpe ratios are equal at u = 94 bp.
- The managed net Sharpe ratio is zero at u = 35 bp; the baseline's is zero at u = 12 bp.

**Cost grid** (net Sharpe, managed vs baseline; from `evaluation_results.md`, Section 6). The difference is positive in all
nine cells and ranges from 0.05 (c 50, u 50) to 0.24 (c 10, u 0). Managed net Sharpe is positive only when u = 0 or 25.

**Financing sensitivity** [post hoc, this note] (c = 10 bp, u = 50 bp; financing is the long-leg spread plus borrow fee):

| Financing, % p.a. x k | Sharpe managed | Sharpe baseline | Difference |
|---|---|---|---|
| 0.00 | -0.08 | -0.21 | 0.13 |
| 0.75 (base) | -0.14 | -0.26 | 0.11 |
| 1.50 | -0.20 | -0.30 | 0.10 |
| 3.00 | -0.32 | -0.38 | 0.07 |

Even with free financing, both net Sharpe ratios are negative at u = 50 bp. Financing moves the difference by a few
hundredths.

**Reading.** The relative result (managed beats baseline) holds across every cost assumption we tried. The absolute result
(whether either strategy earns more than cash) depends almost entirely on u, which we do not measure. The managed net Sharpe
ratio is positive only if u is below about 35 bp a month. That is lower than the Novy-Marx and Velikov estimate and higher
than what Frazzini, Israel and Moskowitz report for a large, cost-aware trader.

## 6. Recommendation

The research plan (Oct 29, Section 6) fixed the rule in advance:
pilot if H1 holds at the base cost and survives both robustness checks; revise if estimates are favourable but
inconclusive or event-dependent; reject if the net Sharpe difference is <= 0 at the base cost or the break-even cost is
below 10 bp.

| Condition in the rule | Result (base costs) | Met? |
|---|---|---|
| Reject: net Sharpe difference <= 0 | 0.11 (95% interval -0.05 to 0.27) | No |
| Reject: break-even cost below 10 bp | c = 189 bp (Sharpe-equal about 85 bp, post hoc) | No |
| Pilot: H1 holds at base cost | Test 1 supports (alpha 1.93%, interval 0.62% to 3.23%). Test 2 inconclusive. Test 3: smaller crash losses, but at unequal volatility; still smaller at equal volatility (post hoc) | Not fully |
| Pilot: survives volatility-window check | Gain 0.03 (21 days) and 0.13 (252 days); both intervals contain zero | Not shown |
| Pilot: survives crash-exclusion check | Gain falls from 0.11 to 0.05 (interval -0.08 to 0.17) | No: event-dependent |

**Decision: Revise. No pilot at our assumed costs.** The estimates are favourable (positive gross alpha in every variant,
smaller crash losses, positive net Sharpe difference in every cost cell), but the net comparison is inconclusive and about
half the gain comes from four crash months.

Two points for anyone reading the recommendation:
1. "Revise" is a relative statement. At u = 50 bp, both strategies lose money after costs (net Sharpe -0.14 and -0.26). The
   managed version loses less. It does not show that holding momentum is worthwhile at those costs.
2. The revision should target the cost of running momentum, not the timing rule. Scaling costs are only 0.10% a year, so a
   no-trade band on k could save at most that much. The open question is u. The next step on slide 10 (testing the rule on
   implementable CRSP large-cap momentum and measuring its turnover and costs) addresses that directly. The plan's fallback,
   30-industry momentum with a no-trade band, would also need its own measured costs.

**Pilot hurdle for a revised test** (as on slide 10): a positive net Sharpe ratio and positive alpha on a pre-specified
benchmark, cost model and test period. Reject if net Sharpe with measured costs is not positive; pause if inconclusive.

## References
- D'Avolio, G. (2002). The market for borrowing stock. *Journal of Financial Economics* 66, 271-306.
- Frazzini, A., Israel, R. and Moskowitz, T. J. (2018). Trading costs. Working paper, SSRN 3229719.
- Novy-Marx, R. and Velikov, M. (2016). A taxonomy of anomalies and their trading costs. *Review of Financial Studies* 29(1), 104-147.
- Patton, A. J. and Weller, B. M. (2020). What you see is not what you get: The costs of trading market anomalies. *Journal of Financial Economics*.
