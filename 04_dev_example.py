"""
QMIM Final Project - Step 4: small working data-to-result example (DEVELOPMENT PERIOD ONLY).

For the data and research-design review (due Nov 12). Runs the full pipeline once on 1927-1999:
  daily UMD -> trailing volatility (known at end of month t-1) -> exposure k_t -> managed return
  -> volatility-matched constant baseline -> assumed costs and financing -> primary test statistics.
If data/clean/mom10_*.csv exist (03_get_momentum_deciles.py), it also runs the secondary
leg-level specification (inverse-volatility weights inside each momentum leg).

Each full input CSV is read into memory and immediately filtered to DEV_END; the resulting
data used in the development calculations excludes the evaluation period.

Run:    python 04_dev_example.py
Output: outputs/dev_example.md (and printed to the console)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- frozen design choices
DEV_END = "1999-12-31"   # development sample ends here; evaluation 2000-01 .. 2026-08 is untouched
WINDOW = 126             # trailing daily returns for volatility (about 6 months)
SIGMA_STAR = 0.06        # PROPOSED target in daily-annualized units (team to confirm; see grid)
K_MAX = 2.0              # exposure cap: k = $ in each leg per $1 NAV, gross = 2k
COST_BP = (10, 25, 50)   # ASSUMED scaling cost per dollar traded (both legs); base case 10 bp
FIN_SPREAD = 0.0050      # ASSUMED long-leg financing spread over RF, per year
BORROW_FEE = 0.0025      # ASSUMED short-leg borrow fee, per year
UNDERLYING_BP = (50, 0, 25)  # ASSUMED underlying cost per unit of k per month: UMD re-formation plus rebalancing
                             # after NAV drift; base case 50 bp ~ Novy-Marx and Velikov (2016) estimate of ~48 bp/month
                             # for UMD. Charged to BOTH strategies in proportion to exposure, so it does not cancel.
GRID = [(s, c) for s in (0.06, 0.08, 0.10, 0.12) for c in (2.0, 3.0)]

HERE = Path(__file__).resolve().parent
CLEAN, OUT = HERE / "data" / "clean", HERE / "outputs"


def load(name: str, col: str | None = None) -> pd.DataFrame | pd.Series:
    df = pd.read_csv(CLEAN / f"{name}.csv", index_col=0, parse_dates=True).loc[:DEV_END]
    assert df.index.max() <= pd.Timestamp(DEV_END), "development data must end by DEV_END"
    return df[col] if col else df


def trailing_vol(daily: pd.Series) -> pd.Series:
    """Annualized std of the last WINDOW daily returns through the last trading day of each month,
    re-indexed to the NEXT month (the month in which the exposure is held)."""
    last_day = daily.groupby(daily.index.to_period("M")).apply(lambda s: s.index[-1])
    out = {}
    for p, d in last_day.items():
        x = daily.loc[:d].iloc[-WINDOW:]
        if len(x) == WINDOW:
            out[p + 1] = x.std() * np.sqrt(252)
    return pd.Series(out)


def to_period(s: pd.Series) -> pd.Series:
    s = s.copy()
    s.index = s.index.to_period("M")
    return s


def newey_west_alpha(y: pd.Series, x: pd.Series) -> tuple[float, float, float, int]:
    """OLS y = a + b x with Bartlett-kernel HAC standard error for a. Returns (a, b, t_a, L)."""
    X = np.column_stack([np.ones(len(x)), x.values])
    yv = y.values
    beta = np.linalg.lstsq(X, yv, rcond=None)[0]
    u = yv - X @ beta
    T = len(yv)
    L = int(np.floor(4 * (T / 100) ** (2 / 9)))
    Xu = X * u[:, None]
    S = Xu.T @ Xu
    for k in range(1, L + 1):
        G = Xu[k:].T @ Xu[:-k]
        S += (1 - k / (L + 1)) * (G + G.T)
    XtX_inv = np.linalg.inv(X.T @ X)
    V = XtX_inv @ S @ XtX_inv
    return beta[0], beta[1], beta[0] / np.sqrt(V[0, 0]), L


def stats(r: pd.Series) -> dict:
    wealth = (1 + r).cumprod()
    # Include the starting value of 1 as a possible peak, even if month one loses money.
    peak = wealth.cummax().clip(lower=1.0)
    return {
        "mean % p.a.": 1200 * r.mean(),
        "vol % p.a.": 100 * np.sqrt(12) * r.std(),
        "Sharpe": np.sqrt(12) * r.mean() / r.std(),
        "worst month %": 100 * r.min(),
        "max drawdown %": 100 * (1 - wealth / peak).max(),
    }


def run_rule(r: pd.Series, sig: pd.Series, sigma_star: float, k_max: float) -> pd.DataFrame:
    df = pd.DataFrame({"r": r, "sig": sig}).dropna()
    df["k"] = np.minimum(sigma_star / df["sig"], k_max)
    df["gross"] = df["k"] * df["r"]
    return df


def net_of_costs(df: pd.DataFrame, k_col: str, ret_col: str, cost_bp: float,
                 underlying_bp: float = UNDERLYING_BP[0]) -> pd.Series:
    dk = df[k_col].diff().abs().fillna(df[k_col].abs())          # first month: build the position
    scaling_cost = (cost_bp / 1e4) * 2 * dk                       # both legs traded when k changes
    underlying = df[k_col] * underlying_bp / 1e4                   # re-formation + drift rebalancing, per month
    financing = df[k_col] * (FIN_SPREAD + BORROW_FEE) / 12
    return df[ret_col] - scaling_cost - underlying - financing   # no netting between components (conservative)


def md_table(rows: list[dict], fmt: str = "{:.2f}") -> str:
    df = pd.DataFrame(rows).set_index("strategy")
    head = "| strategy | " + " | ".join(df.columns) + " |"
    sep = "|---|" + "---|" * len(df.columns)
    body = ["| " + i + " | " + " | ".join(fmt.format(v) for v in row) + " |" for i, row in df.iterrows()]
    return "\n".join([head, sep] + body)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    daily = load("merged_daily", "UMD")
    umd = to_period(load("merged_monthly", "UMD"))
    sig = trailing_vol(daily)

    lines = ["# Development-period example (1927-1999 only)", "",
             f"Rule: k_t = min(sigma*/sigma_hat_(t-1), k_max), sigma_hat from the last {WINDOW} daily UMD returns "
             f"through the end of month t-1. Proposed sigma* = {SIGMA_STAR:.0%}, k_max = {K_MAX:g}.",
             "Baseline: constant k_bar x UMD, k_bar chosen so baseline volatility equals managed volatility on the same months.",
             f"Assumed costs: scaling {COST_BP[0]} bp per $ traded on both legs (2|dk|); underlying {UNDERLYING_BP[0]} bp per "
             f"unit of k per month (UMD re-formation and NAV-drift rebalancing); financing {(FIN_SPREAD + BORROW_FEE):.2%} p.a. x k. "
             "Underlying and financing costs are charged to both strategies in proportion to exposure.", ""]

    # ---- 1. parameter diagnostics (exposure feasibility only; no return-based tuning)
    grid = []
    for s, c in GRID:
        g = run_rule(umd, sig, s, c)
        grid.append({"strategy": f"sigma*={s:.0%}, k_max={c:g}", "months at cap %": 100 * (g.k >= c - 1e-12).mean(),
                     "mean k": g.k.mean(), "realized vol % p.a.": 100 * np.sqrt(12) * g.gross.std(),
                     "realized / target": np.sqrt(12) * g.gross.std() / s})
    lines += ["## 1. Exposure diagnostics for sigma* and k_max (no performance used)", md_table(grid), "",
              "Realized managed volatility is about 1.5-1.6 x sigma* because daily UMD returns are positively "
              f"autocorrelated (lag-1 autocorrelation {daily.autocorr(1):.2f} in 1926-1999), so sqrt(252)-scaled daily "
              "volatility understates monthly volatility.", ""]

    # ---- 2. primary specification
    df = run_rule(umd, sig, SIGMA_STAR, K_MAX)
    k_bar = df.gross.std() / df.r.std()
    df["k_bar"] = k_bar
    df["base"] = k_bar * df.r
    df["net_M"] = net_of_costs(df, "k", "gross", COST_BP[0])
    df["net_B"] = net_of_costs(df, "k_bar", "base", COST_BP[0])
    rows = [dict(strategy="UMD (k = 1)", **stats(df.r)),
            dict(strategy=f"Baseline k_bar = {k_bar:.3f}, net", **stats(df.net_B)),
            dict(strategy="Managed, gross", **stats(df.gross)),
            dict(strategy=f"Managed, net (c {COST_BP[0]}, u {UNDERLYING_BP[0]})", **stats(df.net_M))]
    a, b, t_a, L = newey_west_alpha(df.gross, df.r)
    turnover = df.k.diff().abs().mean()
    breakeven = None
    gap = (df.net_M.mean() - df.net_B.mean()) * 1e4                       # bp per month at base costs
    per_bp = (2 * df.k.diff().abs().fillna(df.k.abs())).mean()            # cost per 1 bp of c, in bp/month
    if per_bp > 0:
        breakeven = COST_BP[0] + gap / per_bp
    sens = []
    for u in sorted(UNDERLYING_BP):
        m, bb = net_of_costs(df, "k", "gross", COST_BP[0], u), net_of_costs(df, "k_bar", "base", COST_BP[0], u)
        sens.append(f"u = {u} bp: Sharpe managed {np.sqrt(12) * m.mean() / m.std():.2f} vs baseline "
                    f"{np.sqrt(12) * bb.mean() / bb.std():.2f}, gap {(m.mean() - bb.mean()) * 1e4:.1f} bp/month")
    be_u = UNDERLYING_BP[0] + gap / (df.k.mean() - k_bar) if df.k.mean() > k_bar else float("nan")
    lines += [f"## 2. Primary specification ({df.index[0]} to {df.index[-1]}, {len(df)} months)", md_table(rows), "",
              f"- Mean k = {df.k.mean():.2f}; months at cap = {100 * (df.k >= K_MAX - 1e-12).mean():.1f}%; "
              f"mean |dk| per month = {turnover:.3f}.",
              f"- Spanning regression (gross): r_M = {1200 * a:.2f}% p.a. + {b:.2f} x UMD; HAC t(alpha) = {t_a:.2f} "
              f"(Newey-West, L = {L}).",
              f"- Mean exposure: managed {df.k.mean():.2f} vs baseline {k_bar:.2f}, so the managed strategy bears more of the "
              "underlying cost; costs do not cancel.",
              f"- Net mean gap managed - baseline at base costs: {gap:.1f} bp/month; "
              + (f"break-even scaling cost ~ {breakeven:.0f} bp per $ traded; " if breakeven is not None else "")
              + f"break-even underlying cost ~ {be_u:.0f} bp per unit of k per month.",
              "- Underlying-cost sensitivity: " + "; ".join(sens) + ".",
              "- Development statistics are for design checks only; inference is reported on 2000-2026 after the freeze.", ""]

    # ---- 3. secondary leg-level specification (if decile data present)
    if (CLEAN / "mom10_monthly.csv").exists() and (CLEAN / "mom10_daily.csv").exists():
        dm = to_period(load("mom10_monthly"))
        dd = load("mom10_daily")
        win, los = ["D8", "D9", "D10"], ["D1", "D2", "D3"]
        last_day = dd.groupby(dd.index.to_period("M")).apply(lambda s: s.index[-1])
        rec = []
        for p, d in last_day.items():
            x = dd.loc[:d].iloc[-WINDOW:]
            if len(x) < WINDOW or (p + 1) not in dm.index:
                continue
            vol = x.std() * np.sqrt(252)
            w_w = (1 / vol[win]) / (1 / vol[win]).sum()          # inverse-vol weights inside winner leg
            w_l = (1 / vol[los]) / (1 / vol[los]).sum()          # ... and inside loser leg (each sums to 1)
            ew_d = x[win].mean(axis=1) - x[los].mean(axis=1)
            iv_d = x[win] @ w_w - x[los] @ w_l
            nxt = dm.loc[p + 1]
            rec.append({"month": p + 1,
                        "EW": nxt[win].mean() - nxt[los].mean(), "IV": nxt[win] @ w_w - nxt[los] @ w_l,
                        "sig_EW": ew_d.std() * np.sqrt(252), "sig_IV": iv_d.std() * np.sqrt(252),
                        "wD1": w_l["D1"], "wD10": w_w["D10"]})
        leg = pd.DataFrame(rec).set_index("month")
        out = []
        for name in ("EW", "IV"):
            g = run_rule(leg[name], leg[f"sig_{name}"], SIGMA_STAR, K_MAX)
            kb = g.gross.std() / g.r.std()
            out.append(dict(strategy=f"{name} legs, constant (k_bar {kb:.2f})", **stats(kb * g.r)))
            out.append(dict(strategy=f"{name} legs, vol-managed gross", **stats(g.gross)))
        lines += [f"## 3. Secondary leg-level specification ({leg.index[0]} to {leg.index[-1]})",
                  "Winner leg = deciles 8-10, loser leg = deciles 1-3 (value-weighted French deciles). EW = equal weights "
                  "inside each leg; IV = weights proportional to 1/trailing volatility inside each leg (each leg still "
                  "sums to $1, so the book stays dollar-neutral). Constant rows are scaled to the managed volatility.",
                  md_table(out), "",
                  f"- Average weight on the most extreme losers (D1) inside the loser leg: IV {leg.wD1.mean():.3f} vs EW 0.333; "
                  f"on D10 inside the winner leg: IV {leg.wD10.mean():.3f}.",
                  f"- Correlation of EW decile spread with UMD: {leg.EW.corr(umd.reindex(leg.index)):.3f}.", ""]
    else:
        lines += ["## 3. Secondary leg-level specification", "Skipped: run 03_get_momentum_deciles.py first.", ""]

    text = "\n".join(lines)
    (OUT / "dev_example.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
