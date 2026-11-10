# Data report
Downloaded/parsed: 2026-10-22 02:58 UTC. Source: Kenneth R. French Data Library (https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/).
Units: decimal returns (French files are in percent; divided by 100). Monthly rows are labelled by month end. French missing codes (-99.99, -999) set to NaN.

```
          file      start        end  rows                   columns  missing values  |value| > 50%
     mom_daily 1926-11-03 2026-08-31 26216                       Mom               0              0
   mom_monthly 1927-01-31 2026-08-31  1196                       Mom               0              1
     ff3_daily 1926-07-01 2026-08-31 26317      Mkt_RF, SMB, HML, RF               0              0
   ff3_monthly 1926-07-31 2026-08-31  1202      Mkt_RF, SMB, HML, RF               0              0
  merged_daily 1926-11-03 2026-08-31 26216 UMD, Mkt_RF, SMB, HML, RF               0              0
merged_monthly 1927-01-31 2026-08-31  1196 UMD, Mkt_RF, SMB, HML, RF               0              1
```

## Daily-vs-monthly UMD cross-check
Months compared: 1196; median |difference| = 0.00527; max = 0.25796 (in 1932-08).
Differences are expected: compounding a daily long-short return is not the same as the monthly long-short return (the monthly factor is the difference of compounded legs), and the gap grows with return size (largest in the 1932 crash). Design implication: use daily UMD only to estimate volatility, and monthly UMD for strategy returns.

## Known limitations to document
- UMD is a published factor, not a directly investable fund; no trading costs inside it.
- The library is revised over time (CRSP updates); keep the raw zips and this date stamp.
- UMD = average of two high prior-return portfolios minus two low ones (2-12 month formation, skip 1).

## Momentum deciles (secondary specification, added 2026-11-10)
Files: 10_Portfolios_Prior_12_2_CSV.zip, 10_Portfolios_Prior_12_2_Daily_CSV.zip (first block = value-weighted returns).
Columns renamed D1 (Lo PRIOR) ... D10 (Hi PRIOR); decimals; monthly rows at month end.

```
         file      start        end  rows                                 columns  missing values  |value| > 50%
mom10_monthly 1927-01-31 2026-09-30  1197 D1, D2, D3, D4, D5, D6, D7, D8, D9, D10               0             14
  mom10_daily 1926-11-03 2026-09-30 26237 D1, D2, D3, D4, D5, D6, D7, D8, D9, D10               0              0
```

Check: monthly correlation of (D8+D9+D10)/3 - (D1+D2+D3)/3 with UMD = 0.968 over 1196 common months (expected high but below 1: different breakpoints and size split).
Daily decile returns are used only for volatility estimates, as for UMD.
