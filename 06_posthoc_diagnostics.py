"""
QMIM Final Project - Step 6: descriptive numbers used on the final slides that are NOT in outputs/evaluation_results.md.

POST HOC. Everything here was computed AFTER the evaluation run (Nov 30, 2026) from the monthly series that run saved
(outputs/eval_monthly_series.csv). Nothing here is one of the pre-specified tests, nothing re-runs or changes the
evaluation, and no design choice depends on it. The slides label these numbers "post hoc".

  A. Development-sample motivation chart: next-month UMD mean and volatility by trailing-volatility quintile (1927-1999)
  B. Where the return goes: gross return, scaling cost, underlying cost, financing, net return (% p.a.)
  C. Crash losses at EQUAL volatility: baseline rescaled so its gross volatility equals the managed strategy's
     in the evaluation sample (the frozen k_bar was matched on 1927-1999, so volatilities differ in 2000-2026)
  D. Underlying cost u at which (i) the two net Sharpe ratios are equal, (ii) each net Sharpe ratio is zero

Run:    python 06_posthoc_diagnostics.py      (after 05_evaluate.py --sample eval)
Output: outputs/posthoc_diagnostics.md, outputs/posthoc_diagnostics.json
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("dev_example", HERE / "04_dev_example.py")
dv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dv)

C0, U0 = dv.COST_BP[0], dv.UNDERLYING_BP[0]
OUT = HERE / "outputs"


def sharpe(r: pd.Series) -> float:
    return float(np.sqrt(12) * r.mean() / r.std())


def net(k: pd.Series, gross: pd.Series, u: float) -> pd.Series:
    return dv.net_of_costs(pd.DataFrame({"k": k, "g": gross}), "k", "g", C0, u)


def root(f, lo: float, hi: float) -> float:
    """Bisection for a decreasing function with f(lo) > 0 > f(hi); nan if there is no sign change."""
    if not (f(lo) > 0 > f(hi)):
        return float("nan")
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
    return (lo + hi) / 2


def main() -> None:
    s = pd.read_csv(OUT / "eval_monthly_series.csv", index_col=0)
    k, kb, gM, gB = s["k"], s["k_bar"], s["managed_gross"], s["baseline_gross"]
    assert np.abs(net(k, gM, U0) - s["managed_net"]).max() < 1e-5, "cannot reproduce the saved managed net series"
    assert np.abs(net(kb, gB, U0) - s["baseline_net"]).max() < 1e-5, "cannot reproduce the saved baseline net series"
    res = {"months": len(s), "first": str(s.index[0]), "last": str(s.index[-1])}

    # A. development-sample motivation (1927-1999 only)
    daily = dv.load("merged_daily", "UMD")
    umd = dv.to_period(dv.load("merged_monthly", "UMD"))
    d = pd.DataFrame({"r": umd, "sig": dv.trailing_vol(daily)}).dropna()
    d["q"] = pd.qcut(d.sig, 5, labels=False) + 1
    res["dev_quintiles"] = [{"quintile": int(q), "months": int(len(g)), "trailing vol % p.a.": float(100 * g.sig.mean()),
                             "next-month mean % p.a.": float(1200 * g.r.mean()),
                             "next-month vol % p.a.": float(100 * np.sqrt(12) * g.r.std())} for q, g in d.groupby("q")]

    # B. where the return goes (% p.a., base costs)
    def parts(kk: pd.Series, g: pd.Series) -> dict:
        dk = kk.diff().abs().fillna(kk.abs())
        return {"gross": 1200 * g.mean(), "scaling cost": -1200 * (C0 / 1e4 * 2 * dk).mean(),
                "underlying cost": -1200 * (kk * U0 / 1e4).mean(),
                "financing": -1200 * (kk * (dv.FIN_SPREAD + dv.BORROW_FEE) / 12).mean(),
                "net": 1200 * net(kk, g, U0).mean()}
    res["decomposition"] = {"managed": parts(k, gM), "baseline": parts(kb, gB)}
    res["wealth"] = {"managed gross": float((1 + gM).prod()), "baseline gross": float((1 + gB).prod()),
                     "managed net": float((1 + s.managed_net).prod()), "baseline net": float((1 + s.baseline_net).prod())}

    # C. crash losses at equal volatility (baseline rescaled inside the evaluation sample)
    f = float(gM.std() / gB.std())
    eq_g, eq_n = gB * f, net(kb * f, gB * f, U0)
    res["equal_vol"] = {"scale": f, "k_bar_equal_vol": float(kb.iloc[0] * f),
                        "baseline gross": dv.stats(eq_g), "baseline net": dv.stats(eq_n),
                        "managed gross": dv.stats(gM), "managed net": dv.stats(s.managed_net),
                        "baseline net worst month": str(eq_n.idxmin()), "managed net worst month": str(s.managed_net.idxmin())}

    # D. underlying cost thresholds (c at its base value)
    res["u_thresholds"] = {
        "net Sharpe equal (managed = baseline)": root(lambda u: sharpe(net(k, gM, u)) - sharpe(net(kb, gB, u)), 0, 500),
        "managed net Sharpe = 0": root(lambda u: sharpe(net(k, gM, u)), 0, 500),
        "baseline net Sharpe = 0": root(lambda u: sharpe(net(kb, gB, u)), 0, 500)}

    e, t, w = res["equal_vol"], res["u_thresholds"], res["wealth"]
    dec = [dict(strategy=n, **v) for n, v in res["decomposition"].items()]
    eq = [dict(strategy="Managed, gross", **e["managed gross"]), dict(strategy="Baseline at equal volatility, gross", **e["baseline gross"]),
          dict(strategy="Managed, net", **e["managed net"]), dict(strategy="Baseline at equal volatility, net", **e["baseline net"])]
    lines = ["# Post hoc diagnostics for the final slides", "",
             "**Post hoc.** Computed after the evaluation run (Nov 30, 2026) from `outputs/eval_monthly_series.csv`. None of this "
             "is a pre-specified test; it does not re-run or change the evaluation. Slides label these numbers \"post hoc\".", "",
             "## A. Development sample (1927-1999): next-month UMD by trailing-volatility quintile",
             dv.md_table([dict(strategy=f"Q{r['quintile']}", **{k2: v for k2, v in r.items() if k2 != "quintile"})
                          for r in res["dev_quintiles"]]), "",
             f"## B. Where the return goes, {res['first']} to {res['last']} (% p.a.; c = {C0} bp, u = {U0} bp)", dv.md_table(dec), "",
             f"- Growth of $1, gross: managed {w['managed gross']:.2f}, baseline {w['baseline gross']:.2f}; "
             f"net: managed {w['managed net']:.2f}, baseline {w['baseline net']:.2f}.", "",
             "## C. Crash losses at equal volatility",
             f"The frozen k_bar was matched on 1927-1999. Here the baseline is rescaled by {e['scale']:.3f} "
             f"(k_bar {e['k_bar_equal_vol']:.3f}) so that its gross volatility equals the managed strategy's in this sample.",
             dv.md_table(eq), "",
             f"- Worst month, net: managed {e['managed net']['worst month %']:.2f}% ({e['managed net worst month']}) vs "
             f"baseline at equal volatility {e['baseline net']['worst month %']:.2f}% ({e['baseline net worst month']}).", "",
             "## D. Underlying cost thresholds (bp per unit of k per month, c at its base value)",
             f"- Net Sharpe ratios are equal at u = {t['net Sharpe equal (managed = baseline)']:.0f} bp "
             "(a Sharpe-based break-even; the pre-specified break-even, based on the mean gap, is not defined in this sample "
             "because the managed strategy has the lower average exposure).",
             f"- Managed net Sharpe is zero at u = {t['managed net Sharpe = 0']:.0f} bp; baseline net Sharpe is zero at "
             f"u = {t['baseline net Sharpe = 0']:.0f} bp.", ""]
    text = "\n".join(lines)
    (OUT / "posthoc_diagnostics.md").write_text(text)
    (OUT / "posthoc_diagnostics.json").write_text(json.dumps(res, indent=2, default=float))
    print(text)


if __name__ == "__main__":
    main()
