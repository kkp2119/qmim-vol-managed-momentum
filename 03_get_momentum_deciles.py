"""
QMIM Final Project - Step 3: momentum decile portfolios for the secondary (leg-level) specification.

Why: after the proposal, Prof. Botter suggested also scaling "based on each stock". Stock-level
returns (CRSP) are outside our data scope, so the secondary specification scales positions inside
each momentum leg using the Ken French 10 portfolios formed on prior (2-12) returns.

Downloads (same library and parser as 01_get_data.py):
  10_Portfolios_Prior_12_2_CSV.zip        monthly, first block = value-weighted returns
  10_Portfolios_Prior_12_2_Daily_CSV.zip  daily,   first block = value-weighted returns

Run:    python 03_get_momentum_deciles.py      (after 01_get_data.py)
Output: data/raw/*.zip, data/clean/mom10_monthly.csv, data/clean/mom10_daily.csv,
        and a "Momentum deciles" section appended to data/DATA_REPORT.md
Columns are renamed D1 (lowest prior return, "Lo PRIOR") ... D10 (highest, "Hi PRIOR").
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("get_data", HERE / "01_get_data.py")
gd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gd)          # reuse download(), parse_french_zip(), check(), RAW, CLEAN, ROOT

FILES = {
    "mom10_monthly": "10_Portfolios_Prior_12_2_CSV.zip",
    "mom10_daily": "10_Portfolios_Prior_12_2_Daily_CSV.zip",
}
DECILES = [f"D{i}" for i in range(1, 11)]


def load_deciles(name: str, fname: str) -> pd.DataFrame:
    df = gd.parse_french_zip(gd.download(name, fname))
    if df.shape[1] != 10:
        raise ValueError(f"{fname}: expected 10 decile columns, got {list(df.columns)}")
    first, last = df.columns[0].lower(), df.columns[-1].lower()
    if not (first.startswith("lo") and last.startswith("hi")):
        raise ValueError(f"{fname}: unexpected column order {list(df.columns)}")
    df.columns = DECILES
    return df


def main() -> None:
    gd.CLEAN.mkdir(parents=True, exist_ok=True)
    data, report = {}, []
    for name, fname in FILES.items():
        df = load_deciles(name, fname)
        report.append(gd.check(df, name))
        df.to_csv(gd.CLEAN / f"{name}.csv", float_format="%.6f")
        data[name] = df

    # Consistency with UMD: (D8+D9+D10)/3 - (D1+D2+D3)/3 is a decile-built momentum spread.
    # It is NOT identical to UMD (UMD uses 2x3 size-momentum portfolios with 30/70 breakpoints),
    # but the two should be highly correlated. Report the monthly correlation as a data check.
    m = data["mom10_monthly"]
    spread = m[["D8", "D9", "D10"]].mean(axis=1) - m[["D1", "D2", "D3"]].mean(axis=1)
    umd = pd.read_csv(gd.CLEAN / "merged_monthly.csv", index_col=0, parse_dates=True)["UMD"]
    both = pd.concat([spread.rename("decile_spread"), umd], axis=1).dropna()
    corr = both.corr().iloc[0, 1]

    lines = [
        "",
        "## Momentum deciles (secondary specification, added 2026-11-10)",
        "Files: " + ", ".join(FILES.values()) + " (first block = value-weighted returns).",
        "Columns renamed D1 (Lo PRIOR) ... D10 (Hi PRIOR); decimals; monthly rows at month end.",
        "",
        "```\n" + pd.DataFrame(report).to_string(index=False) + "\n```",
        "",
        f"Check: monthly correlation of (D8+D9+D10)/3 - (D1+D2+D3)/3 with UMD = {corr:.3f} "
        f"over {len(both)} common months (expected high but below 1: different breakpoints and size split).",
        "Daily decile returns are used only for volatility estimates, as for UMD.",
    ]
    report_path = gd.ROOT / "DATA_REPORT.md"
    old = report_path.read_text() if report_path.exists() else ""
    old = old.split("\n## Momentum deciles")[0].rstrip("\n")   # rerunning replaces this section
    report_path.write_text(old + "\n" + "\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
