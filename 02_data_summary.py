"""
QMIM Final Project - Step 2: data summary (descriptive only; no strategy / backtest).

Summarises the clean factor data produced by 01_get_data.py: return statistics,
the worst UMD months, and how persistent UMD volatility is.

Run:   python 02_data_summary.py        (after python 01_get_data.py)
Needs: pandas, matplotlib  (pip install pandas matplotlib)
Input (read only):
    data/clean/merged_monthly.csv   monthly UMD, Mkt_RF, ... (decimal returns, month-end dates)
    data/clean/merged_daily.csv     daily UMD, ... (used ONLY for volatility estimates)
Output:
    outputs/data_summary.md         all tables
    outputs/umd_cumulative.png      cumulative monthly UMD, log scale
    outputs/umd_realized_vol.png    monthly realized vol of daily UMD, 1932 / 2009 shaded

Conventions:
- Return statistics use MONTHLY UMD (daily compounding != the monthly long-short return).
- Realized vol of month t = std of daily UMD within month t, x sqrt(252).
- Trailing 6-month vol "for month t" uses only the last 126 trading days BEFORE month t starts
  (i.e. information available at the end of t-1).
- Sharpe = annualised mean / annualised vol, with no RF deducted (UMD and Mkt_RF are already excess/long-short).
- Kurtosis is excess kurtosis (normal = 0).
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CLEAN = HERE / "data" / "clean"
OUT = HERE / "outputs"

MONTHS_PER_YEAR = 12
DAYS_PER_YEAR = 252
TRAIL_DAYS = 126  # ~6 months of trading days
N_WORST = 10
SUBPERIODS = {"Full": (None, None), "1927-1999": (None, "1999-12-31"), "2000-present": ("2000-01-01", None)}
CRASH_YEARS = (1932, 2009)


def load(name: str) -> pd.DataFrame:
    df = pd.read_csv(CLEAN / f"merged_{name}.csv", parse_dates=["date"]).set_index("date").sort_index()
    return df


def describe(r: pd.Series) -> dict:
    """Return statistics for one monthly series."""
    r = r.dropna()
    mean = r.mean() * MONTHS_PER_YEAR
    vol = r.std() * np.sqrt(MONTHS_PER_YEAR)
    return {
        "start": r.index[0].strftime("%Y-%m"),
        "end": r.index[-1].strftime("%Y-%m"),
        "months": len(r),
        "ann_mean": mean,
        "ann_vol": vol,
        "sharpe": mean / vol,
        "skew": r.skew(),
        "ex_kurt": r.kurt(),
        "worst": r.min(),
        "worst_month": r.idxmin().strftime("%Y-%m"),
        "best": r.max(),
        "best_month": r.idxmax().strftime("%Y-%m"),
    }


def stats_table(monthly: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for period, (start, end) in SUBPERIODS.items():
        sub = monthly.loc[start:end]
        for col in ("UMD", "Mkt_RF"):
            rows.append({"period": period, "series": col, **describe(sub[col])})
    return pd.DataFrame(rows)


def monthly_realized_vol(daily_umd: pd.Series) -> pd.Series:
    """Std of daily UMD within each calendar month, annualised. Indexed by monthly Period."""
    rv = daily_umd.groupby(daily_umd.index.to_period("M")).std() * np.sqrt(DAYS_PER_YEAR)
    rv.name = "rv_month"
    return rv


def trailing_vol_before_month(daily_umd: pd.Series) -> pd.Series:
    """Vol of the last TRAIL_DAYS daily returns up to the end of month t-1, assigned to month t."""
    roll = daily_umd.rolling(TRAIL_DAYS).std() * np.sqrt(DAYS_PER_YEAR)
    at_month_end = roll.groupby(roll.index.to_period("M")).last()  # value known at end of month t-1 ...
    at_month_end.index = at_month_end.index + 1  # ... used for month t
    at_month_end.name = "trail_vol_6m"
    return at_month_end


def persistence_table(rv: pd.Series, trail: pd.Series) -> pd.DataFrame:
    pair = pd.DataFrame({"rv_t": rv, "rv_t1": rv.shift(-1)}).dropna()
    # rv.shift(-1) is safe only if months are contiguous; check rather than assume.
    assert (pd.Series(rv.index[1:] - rv.index[:-1]).map(lambda x: x.n) == 1).all(), "gap in monthly rv index"
    slope = np.cov(pair["rv_t"], pair["rv_t1"])[0, 1] / pair["rv_t"].var()
    intercept = pair["rv_t1"].mean() - slope * pair["rv_t"].mean()

    tr = pd.DataFrame({"trail_6m": trail, "rv_t": rv}).dropna()
    rows = [
        {"measure": "corr(rv_t, rv_t+1)", "value": pair["rv_t"].corr(pair["rv_t1"]), "n_months": len(pair)},
        {"measure": "AR(1) slope: rv_t+1 = a + b*rv_t", "value": slope, "n_months": len(pair)},
        {"measure": "AR(1) intercept a (annualised vol)", "value": intercept, "n_months": len(pair)},
        {"measure": "corr(trailing 126d vol known at t-1, rv_t)", "value": tr["trail_6m"].corr(tr["rv_t"]), "n_months": len(tr)},
        {"measure": "corr(log rv_t, log rv_t+1)", "value": np.log(pair["rv_t"]).corr(np.log(pair["rv_t1"])), "n_months": len(pair)},
    ]
    return pd.DataFrame(rows)


def worst_months(monthly: pd.DataFrame, trail: pd.Series) -> pd.DataFrame:
    worst = monthly["UMD"].nsmallest(N_WORST)
    out = pd.DataFrame({
        "month": worst.index.strftime("%Y-%m"),
        "UMD": worst.values,
        "Mkt_RF": monthly.loc[worst.index, "Mkt_RF"].values,
        "trail_vol_6m_before": trail.reindex(worst.index.to_period("M")).values,
    })
    out.index = range(1, len(out) + 1)
    return out


def plot_cumulative(monthly: pd.DataFrame) -> Path:
    wealth = (1 + monthly["UMD"]).cumprod()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(wealth.index, wealth.values, lw=1.2, color="#1f4e79")
    ax.set_yscale("log")
    ax.set_title("Cumulative monthly UMD (growth of $1, no RF added), log scale")
    ax.set_ylabel("Value of $1")
    ax.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    path = OUT / "umd_cumulative.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_realized_vol(rv: pd.Series) -> Path:
    ts = rv.to_timestamp(how="end")
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(ts.index, ts.values, lw=0.9, color="#1f4e79", label="Monthly realized vol (daily UMD)")
    for year in CRASH_YEARS:
        ax.axvspan(pd.Timestamp(f"{year}-01-01"), pd.Timestamp(f"{year}-12-31"), color="#c0392b", alpha=0.2)
        ax.annotate(str(year), xy=(pd.Timestamp(f"{year}-07-01"), ts.max()), ha="center", va="top", color="#c0392b")
    ax.set_title("UMD monthly realized volatility (annualised)")
    ax.set_ylabel("Annualised vol")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper center")
    fig.tight_layout()
    path = OUT / "umd_realized_vol.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def fmt(df: pd.DataFrame) -> str:
    return "```\n" + df.to_string(float_format=lambda x: f"{x:.4f}") + "\n```"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    monthly = load("monthly")
    daily_umd = load("daily")["UMD"].dropna()

    stats = stats_table(monthly)
    rv = monthly_realized_vol(daily_umd)
    trail = trailing_vol_before_month(daily_umd)
    persist = persistence_table(rv, trail)
    worst = worst_months(monthly, trail)
    figs = [plot_cumulative(monthly), plot_realized_vol(rv)]

    report = [
        "# Data summary",
        f"Inputs: data/clean/merged_monthly.csv ({monthly.index[0]:%Y-%m} to {monthly.index[-1]:%Y-%m}), "
        f"data/clean/merged_daily.csv ({daily_umd.index[0]:%Y-%m-%d} to {daily_umd.index[-1]:%Y-%m-%d}).",
        "Return statistics use monthly returns; daily UMD is used only for volatility estimates.",
        "",
        "## 1. Monthly return statistics",
        "Annualised mean = 12 x mean; annualised vol = sqrt(12) x std; Sharpe = mean/vol (no RF deducted); "
        "ex_kurt = excess kurtosis.",
        fmt(stats.set_index(["period", "series"])),
        "",
        f"## 2. Worst {N_WORST} UMD months",
        f"trail_vol_6m_before = annualised std of the last {TRAIL_DAYS} daily UMD returns before the month starts.",
        fmt(worst),
        "",
        "## 3. Volatility persistence",
        "rv_t = annualised std of daily UMD within month t. Trailing vol for month t uses daily data up to the "
        "end of month t-1 only.",
        fmt(persist.set_index("measure")),
        "",
        "## 4. Figures",
        *[f"- outputs/{p.name}" for p in figs],
        "",
    ]
    (OUT / "data_summary.md").write_text("\n".join(report))
    print("\n".join(report))


if __name__ == "__main__":
    main()
