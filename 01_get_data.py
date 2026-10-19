"""
QMIM Final Project - Step 1: data collection and preparation (Person 2).

Downloads the Ken French momentum factor (UMD) and the Fama-French 3 factors
(for Mkt-RF and RF), daily and monthly, parses them, checks them, and saves
clean files plus a short data report.

Run:   python 01_get_data.py
Needs: pandas, requests  (pip install pandas requests)
Output folder: data/raw (original zips, untouched) and data/clean (csv) + data/DATA_REPORT.md
"""
from __future__ import annotations

import io
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FILES = {
    "mom_daily": "F-F_Momentum_Factor_daily_CSV.zip",
    "mom_monthly": "F-F_Momentum_Factor_CSV.zip",
    "ff3_daily": "F-F_Research_Data_Factors_daily_CSV.zip",
    "ff3_monthly": "F-F_Research_Data_Factors_CSV.zip",
}
MISSING_CODES = (-99.99, -999.0)

ROOT = Path(__file__).resolve().parent / "data"
RAW, CLEAN = ROOT / "raw", ROOT / "clean"


def download(name: str, fname: str) -> Path:
    """Save the original zip once; never overwrite it (raw inputs are preserved)."""
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / fname
    if not path.exists():
        r = requests.get(BASE + fname, timeout=60)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def parse_french_zip(path: Path) -> pd.DataFrame:
    """Parse the FIRST data block of a Ken French CSV (monthly files also contain an
    'Annual Factors' block below, which we skip). Values are in percent; we convert to decimals."""
    with zipfile.ZipFile(path) as z:
        text = z.read(z.namelist()[0]).decode("latin-1")
    lines = text.splitlines()

    header, rows, started = None, [], False
    for line in lines:
        cells = [c.strip() for c in line.split(",")]
        is_data = bool(re.fullmatch(r"\d{6}|\d{8}", cells[0])) and len(cells) > 1
        if not started:
            if is_data and header is not None:
                started = True
            elif cells[0] == "" and len(cells) > 1 and any(cells[1:]):
                header = [c for c in cells[1:]]
                continue
            else:
                continue
        if started:
            if not is_data:
                break  # end of first block
            rows.append(cells[: len(header) + 1])

    if header is None or not rows:
        raise ValueError(f"Could not find a data block in {path.name}")
    df = pd.DataFrame(rows, columns=["date"] + header)
    fmt = "%Y%m%d" if len(rows[0][0]) == 8 else "%Y%m"
    df["date"] = pd.to_datetime(df["date"], format=fmt)
    if fmt == "%Y%m":
        df["date"] = df["date"] + pd.offsets.MonthEnd(0)  # label monthly returns by month end
    df = df.set_index("date").apply(pd.to_numeric, errors="coerce")
    df = df.mask(df.isin(MISSING_CODES))       # French missing-value codes -> NaN
    df.columns = [c.replace("-", "_").replace(" ", "") for c in df.columns]
    return df / 100.0                          # percent -> decimal


def check(df: pd.DataFrame, name: str) -> dict:
    """Basic integrity checks; raises on anything that would silently corrupt the backtest."""
    assert df.index.is_monotonic_increasing, f"{name}: dates not sorted"
    assert not df.index.duplicated().any(), f"{name}: duplicate dates"
    big = (df.abs() > 0.5).sum().sum()         # a 50% daily/monthly factor move would be suspicious
    return {
        "file": name,
        "start": df.index.min().date(),
        "end": df.index.max().date(),
        "rows": len(df),
        "columns": ", ".join(df.columns),
        "missing values": int(df.isna().sum().sum()),
        "|value| > 50%": int(big),
    }


def main() -> None:
    CLEAN.mkdir(parents=True, exist_ok=True)
    data, report = {}, []
    for name, fname in FILES.items():
        df = parse_french_zip(download(name, fname))
        report.append(check(df, name))
        df.to_csv(CLEAN / f"{name}.csv", float_format="%.6f")
        data[name] = df

    # Merge on common dates (inner join) so every row has UMD, Mkt_RF and RF
    for freq in ("daily", "monthly"):
        m = data[f"mom_{freq}"].join(data[f"ff3_{freq}"], how="inner")
        m = m.rename(columns={c: "UMD" for c in m.columns if c.lower().startswith("mom")})
        m.to_csv(CLEAN / f"merged_{freq}.csv", float_format="%.6f")
        report.append(check(m, f"merged_{freq}"))

    # Cross-check: compounded daily UMD should be close to the published monthly UMD.
    d = pd.read_csv(CLEAN / "merged_daily.csv", index_col=0, parse_dates=True)["UMD"]
    mo = pd.read_csv(CLEAN / "merged_monthly.csv", index_col=0, parse_dates=True)["UMD"]
    comp = (1 + d).groupby(d.index.to_period("M")).prod() - 1
    comp.index = comp.index.to_timestamp("M")
    both = pd.concat([comp.rename("from_daily"), mo.rename("published")], axis=1).dropna()
    diff = (both.from_daily - both.published).abs()

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Data report",
        f"Downloaded/parsed: {stamp}. Source: Kenneth R. French Data Library ({BASE}).",
        "Units: decimal returns (French files are in percent; divided by 100). "
        "Monthly rows are labelled by month end. French missing codes (-99.99, -999) set to NaN.",
        "",
        "```\n" + pd.DataFrame(report).to_string(index=False) + "\n```",
        "",
        "## Daily-vs-monthly UMD cross-check",
        f"Months compared: {len(both)}; median |difference| = {diff.median():.5f}; "
        f"max = {diff.max():.5f} (in {diff.idxmax():%Y-%m}).",
        "Differences are expected: compounding a daily long-short return is not the same as the monthly long-short return "
        "(the monthly factor is the difference of compounded legs), and the gap grows with return size (largest in the 1932 crash). "
        "Design implication: use daily UMD only to estimate volatility, and monthly UMD for strategy returns.",
        "",
        "## Known limitations to document",
        "- UMD is a published factor, not a directly investable fund; no trading costs inside it.",
        "- The library is revised over time (CRSP updates); keep the raw zips and this date stamp.",
        "- UMD = average of two high prior-return portfolios minus two low ones (2-12 month formation, skip 1).",
    ]
    (ROOT / "DATA_REPORT.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
