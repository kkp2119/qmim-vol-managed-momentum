### Why volatility-managed momentum might work:

Momentum goes long past winners and short past losers. Daniel and Moskowitz (2016) show that momentum can suffer sharp losses when past losers rebound after a market decline. Barroso and Santa-Clara (2015) find that momentum volatility is persistent enough for recent volatility to help forecast future risk. Moreira and Muir (2017) explain why scaling can improve risk-adjusted returns when expected returns fail to rise in proportion to volatility. Our rule applies that idea by reducing UMD exposure when its own recent volatility is high and capping exposure when volatility is low.

### What the tests establish:

The gross alpha test asks whether managed momentum earned more than a constant exposure to UMD would explain. The estimated alpha was 1.93% per year, with a 95% confidence interval above zero. This supports the case for volatility timing before costs and relative to UMD. After assumed costs, the managed strategy’s Sharpe was −0.14 versus −0.26 for the baseline. The estimated gain was 0.11, with a 95% interval of −0.05 to 0.27, so the after-cost comparison is inconclusive.

### Why a few crashes matter:

Excluding January 2001 and March through May 2009 reduced the estimated net Sharpe gain from 0.11 to 0.05. That suggests a few extreme months account for a meaningful share of the observed advantage. A rule based on past volatility can still carry substantial exposure into a sudden reversal, so protection in future crashes remains uncertain.

### Data and timing limitations:

We use daily UMD from the Kenneth R. French Data Library to estimate volatility over the last 126 trading days through the previous month-end. We use the published monthly UMD series to measure the following month’s return. This keeps the holding month’s returns out of the signal. A live test would also need to verify when the daily inputs were actually available and when the position could first have been traded. The published factor is a research benchmark, and implementation costs are modeled assumptions. Detail for Daily Momentum Factor (Mom)

### Future research:

A follow-up could build a tradable large-cap momentum portfolio using stock-level CRSP data, apply the signal using only information available at the time, and simulate execution after the signal is available. That would let us estimate turnover and model bid–ask spreads, market impact, financing, and short-borrow costs using the actual holdings and trades. This implementation test remains future work.
