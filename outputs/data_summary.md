# Data summary
Inputs: data/clean/merged_monthly.csv (1927-01 to 2026-08), data/clean/merged_daily.csv (1926-11-03 to 2026-08-31).
Return statistics use monthly returns; daily UMD is used only for volatility estimates.

## 1. Monthly return statistics
Annualised mean = 12 x mean; annualised vol = sqrt(12) x std; Sharpe = mean/vol (no RF deducted); ex_kurt = excess kurtosis.
```
                       start      end  months  ann_mean  ann_vol  sharpe    skew  ex_kurt   worst worst_month   best best_month
period       series                                                                                                            
Full         UMD     1927-01  2026-08    1196    0.0735   0.1627  0.4519 -3.0198  27.4724 -0.5261     1932-08 0.1805    2000-02
             Mkt_RF  1927-01  2026-08    1196    0.0831   0.1840  0.4516  0.1547   7.3751 -0.2874     1931-09 0.3881    1933-04
1927-1999    UMD     1927-01  1999-12     876    0.0922   0.1571  0.5867 -3.8146  38.2769 -0.5261     1932-08 0.1578    1938-03
             Mkt_RF  1927-01  1999-12     876    0.0859   0.1931  0.4447  0.2714   8.1092 -0.2874     1931-09 0.3881    1933-04
2000-present UMD     2000-01  2026-08     320    0.0225   0.1765  0.1275 -1.4390   8.9661 -0.3436     2009-04 0.1805    2000-02
             Mkt_RF  2000-01  2026-08     320    0.0756   0.1569  0.4817 -0.4739   0.7909 -0.1720     2008-10 0.1360    2020-04
```

## 2. Worst 10 UMD months
trail_vol_6m_before = annualised std of the last 126 daily UMD returns before the month starts.
```
      month     UMD  Mkt_RF  trail_vol_6m_before
1   1932-08 -0.5261  0.3712               0.2865
2   1932-07 -0.4563  0.3361               0.2652
3   2009-04 -0.3436  0.1017               0.4077
4   1939-09 -0.3145  0.1689               0.1298
5   2001-01 -0.2536  0.0325               0.1472
6   1938-06 -0.2487  0.2389               0.2709
7   1931-06 -0.1754  0.1393               0.2067
8   1933-04 -0.1705  0.3881               0.1768
9   2002-11 -0.1645  0.0596               0.1977
10  2023-01 -0.1621  0.0661               0.2525
```

## 3. Volatility persistence
rv_t = annualised std of daily UMD within month t. Trailing vol for month t uses daily data up to the end of month t-1 only.
```
                                            value  n_months
measure                                                    
corr(rv_t, rv_t+1)                         0.7275      1197
AR(1) slope: rv_t+1 = a + b*rv_t           0.7278      1197
AR(1) intercept a (annualised vol)         0.0268      1197
corr(trailing 126d vol known at t-1, rv_t) 0.6883      1192
corr(log rv_t, log rv_t+1)                 0.7829      1197
```

## 4. Figures
- outputs/umd_cumulative.png
- outputs/umd_realized_vol.png
