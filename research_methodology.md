## Why volatility-managed momentum might work:

Our project asks whether we can improve a momentum strategy by changing **how much momentum we hold each month**. We use the same UMD factor throughout, which goes long past winners and short past losers. The three papers motivate why we might cut exposure, how we size the position, and how we compare it with a fixed position.

### Daniel and Moskowitz (2016) — Why manage momentum risk?

Momentum can crash when the market rebounds after a major decline. Past losers can rally much faster than past winners, so the short leg can drive large losses even as the market rises. This motivates our question. **Could we reduce those losses by going into turbulent periods with less UMD exposure?** Daniel and Moskowitz forecast both momentum’s expected return and its risk. We use a simpler signal based on momentum’s own recent volatility.

### Barroso and Santa-Clara (2015) — How do we size the position?

They show that momentum volatility is persistent. When momentum has been turbulent recently, it tends to stay riskier going forward. Slide 2 illustrates this in our development data. UMD’s subsequent annualized volatility rose from **7.4% in the calmest quintile to 28.4% in the most turbulent**. We borrow their idea of using roughly six months of daily momentum returns to estimate risk, then dividing a volatility target by that estimate. If full-size UMD has **12% estimated volatility**, holding half of it gives us **6% estimated volatility**.

We started with the paper’s **12% target** and added a **k = 2 cap** to limit position size. At 12%, the cap kicked in during **32.8%** of development months, giving many calm months the same maximum position despite different risk estimates. Lowering the target to **6%** brought that figure down to **0.9%**. This let exposure respond to the volatility signal in more months while keeping leverage lower overall. We made that choice before evaluation.

### Moreira and Muir (2017) — Why might scaling be worth doing?

They show that across several factors, including momentum, higher volatility doesn’t necessarily come with enough extra expected return to justify holding the same position. That’s why Slide 2 looks at **average return as well as volatility**. Our most turbulent group had the highest subsequent risk and an average return close to zero. Their main strategy scales by **inverse variance**. We use Barroso and Santa-Clara’s **inverse-volatility** rule to size toward a specific risk target.

### Why is our baseline k = 0.601?

We want to test whether changing our UMD exposure month to month adds value compared with holding a smaller position all the time. A full-size UMD position took more risk in development, so it could have larger losses simply because the position was bigger.

To make the comparison fairer, we match the two strategies’ volatility in the development period. Full-size UMD had **15.73%** annualized volatility and the managed strategy had **9.46%**. A fixed position scales volatility in proportion to its size, so we set k = 9.46/15.73 = 0.601$.

We keep that weight fixed throughout evaluation, using only development data to choose it. The two strategies can end up with different realized volatilities during evaluation.

## What the tests establish:

The gross alpha test asks whether managed momentum earned more than a constant exposure to UMD would explain. The estimated alpha was 1.93% per year, with a 95% confidence interval above zero. This supports the case for volatility timing before costs and relative to UMD. After assumed costs, the managed strategy’s Sharpe was −0.14 versus −0.26 for the baseline. The estimated gain was 0.11, with a 95% interval of −0.05 to 0.27, so the after-cost comparison is inconclusive.

## Why a few crashes matter:

Excluding January 2001 and March through May 2009 reduced the estimated net Sharpe gain from 0.11 to 0.05. That suggests a few extreme months account for a meaningful share of the observed advantage. A rule based on past volatility can still carry substantial exposure into a sudden reversal, so protection in future crashes remains uncertain.

## Data and timing limitations:

We use daily UMD from the Kenneth R. French Data Library to estimate volatility over the last 126 trading days through the previous month-end. We use the published monthly UMD series to measure the following month’s return. This keeps the holding month’s returns out of the signal. A live test would also need to verify when the daily inputs were actually available and when the position could first have been traded. The published factor is a research benchmark, and implementation costs are modeled assumptions.

### Future research:

A follow-up could build a tradable large-cap momentum portfolio using stock-level CRSP data, apply the signal using only information available at the time, and simulate execution after the signal is available. That would let us estimate turnover and model bid–ask spreads, market impact, financing, and short-borrow costs using the actual holdings and trades. This implementation test remains future work.
