"""
QMIM Final Project - Step 5: evaluation run of the FROZEN specification (design review, Nov 12, 2026).

Opens the evaluation sample (Jan 2000 - Aug 2026) and produces every pre-specified result in one pass:
  Test 1      spanning regression r_M = a + b * UMD (gross), Newey-West (Bartlett) HAC, L = floor(4 (T/100)^(2/9))
  Test 2      net Sharpe-ratio difference, managed minus baseline, on matching months;
              circular block bootstrap (12-month blocks, 10,000 resamples)
  Test 3      worst month and maximum drawdown versus the baseline
  Costs       scaling c in {10, 25, 50} bp x underlying u in {0, 25, 50} bp; break-even c and u
  Robustness  (1) volatility windows of 21 and 252 days; (2) excluding the largest crash months
  Secondary   leg-level inverse-volatility weights inside each momentum leg (French deciles)

Nothing is chosen in this script. Every design constant is imported from 04_dev_example.py, and the
baseline exposure k_bar is computed on the development sample (1927-1999) only and then held fixed.

Run:
  python 05_evaluate.py --sample dev    # self-check on 1927-1999 ONLY; must reproduce outputs/dev_example.md
  python 05_evaluate.py --sample eval   # the evaluation run; it first repeats the self-check and stops if it fails
The evaluation is run once. If outputs/evaluation_results.md already exists the script refuses to run;
a correction needs  --rerun "reason"  and a CHANGELOG entry. A rerun writes all artifacts to a new
directory under outputs/runs/, preserving the original report, series, tables, and figures.

Output (eval): outputs/evaluation_results.md, eval_results_table.csv, eval_monthly_series.csv,
               eval_headline.json, eval_cumulative.png, eval_exposure.png, eval_drawdown.png
Output (dev):  the same files with the prefix selfcheck_dev (report: outputs/selfcheck_dev.md)
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("dev_example", HERE / "04_dev_example.py")
dv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dv)     # frozen constants and functions: run_rule, net_of_costs, newey_west_alpha, stats

# ---------------------------------------------------------------- frozen design (imported, not set here)
SIGMA_STAR, K_MAX, WINDOW = dv.SIGMA_STAR, dv.K_MAX, dv.WINDOW
COST_BP, UNDERLYING_BP = sorted(dv.COST_BP), sorted(dv.UNDERLYING_BP)
C0, U0 = dv.COST_BP[0], dv.UNDERLYING_BP[0]                 # base case: c = 10 bp, u = 50 bp
FIN = dv.FIN_SPREAD + dv.BORROW_FEE

# ---------------------------------------------------------------- sample and test design (design review, Section 3)
DEV_END, EVAL_START, EVAL_END = pd.Period("1999-12", "M"), pd.Period("2000-01", "M"), pd.Period("2026-08", "M")
DATA_END = {"dev": "1999-12-31", "eval": "2026-08-31"}       # analysis is filtered to these end dates
ROBUST_WINDOWS = (21, 252)
CRASH = {"dev": ["1932-07", "1932-08"], "eval": ["2001-01", "2009-03", "2009-04", "2009-05"]}
BLOCK, N_BOOT, SEED = 12, 10_000, 5220
T_EVAL, L_EVAL = 320, 5                                      # stated in the design review; asserted below

# Development numbers as printed in outputs/dev_example.md at commit e579992 (regression test for this script)
DEV_EXPECTED = {"months": "872", "k_bar": "0.601", "sr_gross_M": "1.00", "sr_net_M": "0.36", "sr_net_B": "0.15",
                "alpha_pa": "4.93", "beta": "0.50", "t_alpha": "4.43", "L": "6", "breakeven_u": "108",
                "sec_EW_const": "0.53", "sec_EW_managed": "0.89", "sec_IV_const": "0.51", "sec_IV_managed": "0.88"}

CLEAN, OUT = HERE / "data" / "clean", HERE / "outputs"
RESULT = OUT / "evaluation_results.md"


# ---------------------------------------------------------------- helpers
def read(name: str, end: str) -> pd.DataFrame:
    df = pd.read_csv(CLEAN / f"{name}.csv", index_col=0, parse_dates=True).loc[:end]
    assert df.index.max() <= pd.Timestamp(end), f"{name}: filtered data must end by {end}"
    return df


def trailing_vol(daily: pd.Series, window: int) -> pd.Series:
    """Annualized std of the last `window` daily returns through the last trading day of each month,
    indexed by the NEXT month (the month in which the exposure is held)."""
    roll = daily.rolling(window).std() * np.sqrt(252)
    last = roll.groupby(roll.index.to_period("M")).tail(1)
    last.index = last.index.to_period("M") + 1
    return last.dropna()


def sharpe(r) -> float:
    r = pd.Series(np.asarray(r, dtype=float))
    return float(np.sqrt(12) * r.mean() / r.std())


def sr_diff_bootstrap(a, b) -> dict:
    """Circular block bootstrap of SR(a) - SR(b); the same resampled months are used for both series."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    T = len(a)
    rng = np.random.default_rng(SEED)
    starts = rng.integers(0, T, size=(N_BOOT, int(np.ceil(T / BLOCK))))
    idx = ((starts[:, :, None] + np.arange(BLOCK)) % T).reshape(N_BOOT, -1)[:, :T]
    A, B = a[idx], b[idx]
    d = np.sqrt(12) * (A.mean(1) / A.std(1, ddof=1) - B.mean(1) / B.std(1, ddof=1))
    lo, hi = np.percentile(d, [2.5, 97.5])
    return {"diff": sharpe(a) - sharpe(b), "lo": float(lo), "hi": float(hi), "se": float(d.std(ddof=1)),
            "share_le_0": float((d <= 0).mean())}


def reading(lo: float, hi: float) -> str:
    if lo > 0:
        return "95% interval above zero: supports the hypothesis"
    if hi < 0:
        return "95% interval below zero: evidence against the hypothesis"
    return "95% interval contains zero: inconclusive (pre-specified reading, not evidence against)"


def spanning(gross: pd.Series, umd: pd.Series) -> dict:
    a, b, t, L = dv.newey_west_alpha(gross, umd)
    se = a / t
    return {"alpha_pa": 1200 * a, "beta": float(b), "t_alpha": float(t), "L": int(L),
            "lo": 1200 * (a - 1.96 * se), "hi": 1200 * (a + 1.96 * se), "T": len(gross)}


def build(umd: pd.Series, daily: pd.Series, window: int) -> tuple[pd.DataFrame, float]:
    """Managed strategy on all loaded months, and k_bar from the DEVELOPMENT months only."""
    df = dv.run_rule(umd, trailing_vol(daily, window), SIGMA_STAR, K_MAX)        # columns r, sig, k, gross
    d = df.loc[:DEV_END]
    return df, float(d.gross.std() / d.r.std())


def frame(df: pd.DataFrame, k_bar: float, sample: str) -> pd.DataFrame:
    """Rows of the requested sample with the frozen baseline and base-case net returns. Each strategy starts
    at the first month of the sample, so that month pays the cost of building the position (as in step 4)."""
    s = (df.loc[:DEV_END] if sample == "dev" else df.loc[EVAL_START:EVAL_END]).copy()
    s["k_bar"] = k_bar
    s["base"] = k_bar * s.r
    s["net_M"] = dv.net_of_costs(s, "k", "gross", C0, U0)
    s["net_B"] = dv.net_of_costs(s, "k_bar", "base", C0, U0)
    return s


def row(name: str, r: pd.Series, k) -> dict:
    return dict(strategy=name, **dv.stats(r), **{"mean k": float(np.mean(k))})


def legs(dm: pd.DataFrame, dd: pd.DataFrame) -> pd.DataFrame:
    """Secondary specification, same construction as 04_dev_example.py: winner leg D8-D10, loser leg D1-D3,
    equal weights (EW) or inverse trailing-volatility weights (IV) inside each leg, known at t-1."""
    win, los = ["D8", "D9", "D10"], ["D1", "D2", "D3"]
    last_day = dd.groupby(dd.index.to_period("M")).apply(lambda s: s.index[-1])
    rec = []
    for p, d in last_day.items():
        x = dd.loc[:d].iloc[-WINDOW:]
        if len(x) < WINDOW or (p + 1) not in dm.index:
            continue
        vol = x.std() * np.sqrt(252)
        w_w = (1 / vol[win]) / (1 / vol[win]).sum()
        w_l = (1 / vol[los]) / (1 / vol[los]).sum()
        nxt = dm.loc[p + 1]
        rec.append({"month": p + 1,
                    "EW": nxt[win].mean() - nxt[los].mean(), "IV": nxt[win] @ w_w - nxt[los] @ w_l,
                    "sig_EW": (x[win].mean(axis=1) - x[los].mean(axis=1)).std() * np.sqrt(252),
                    "sig_IV": (x[win] @ w_w - x[los] @ w_l).std() * np.sqrt(252),
                    "wD1": w_l["D1"], "wD10": w_w["D10"]})
    return pd.DataFrame(rec).set_index("month")


def git_state() -> str:
    try:
        run = lambda *a: subprocess.run(["git", *a], cwd=HERE, capture_output=True, text=True).stdout.strip()
        return (run("rev-parse", "--short", "HEAD") or "unknown") + \
               (" + uncommitted changes" if run("status", "--porcelain", "--untracked-files=no") else "")
    except Exception:
        return "unknown"


# ---------------------------------------------------------------- the analysis (identical code for dev and eval)
def analyse(sample: str) -> dict:
    end = DATA_END[sample]
    daily = read("merged_daily", end)["UMD"]
    umd = dv.to_period(read("merged_monthly", end)["UMD"])

    df, k_bar = build(umd, daily, WINDOW)
    s = frame(df, k_bar, sample)
    res = {"sample": sample, "first": str(s.index[0]), "last": str(s.index[-1]), "months": len(s), "k_bar": k_bar}

    # primary table
    res["table"] = [row("UMD (k = 1), gross", s.r, 1.0),
                    row(f"Baseline k_bar = {k_bar:.3f}, gross", s.base, s.k_bar),
                    row(f"Baseline k_bar = {k_bar:.3f}, net (c {C0}, u {U0})", s.net_B, s.k_bar),
                    row("Managed, gross", s.gross, s.k),
                    row(f"Managed, net (c {C0}, u {U0})", s.net_M, s.k)]
    res["sr"] = {"umd": sharpe(s.r), "gross_M": sharpe(s.gross), "net_M": sharpe(s.net_M), "net_B": sharpe(s.net_B)}

    # Test 1, Test 2, Test 3
    res["test1"] = spanning(s.gross, s.r)
    res["test2"] = sr_diff_bootstrap(s.net_M, s.net_B)
    st_M, st_B = dv.stats(s.net_M), dv.stats(s.net_B)
    res["test3"] = {"worst_M": st_M["worst month %"], "worst_B": st_B["worst month %"],
                    "worst_M_month": str(s.net_M.idxmin()), "worst_B_month": str(s.net_B.idxmin()),
                    "mdd_M": st_M["max drawdown %"], "mdd_B": st_B["max drawdown %"]}

    # exposure and implementation
    dk = s.k.diff().abs()
    res["exposure"] = {"mean_k": float(s.k.mean()), "min_k": float(s.k.min()), "max_k": float(s.k.max()),
                       "at_cap_pct": float(100 * (s.k >= K_MAX - 1e-12).mean()), "mean_abs_dk": float(dk.mean()),
                       "scaling_turnover_pa": float(12 * 2 * dk.mean()),
                       "vol_M": dv.stats(s.gross)["vol % p.a."], "vol_B": dv.stats(s.base)["vol % p.a."],
                       "realized_over_target": float(np.sqrt(12) * s.gross.std() / SIGMA_STAR)}

    # cost grid and break-evens
    grid = []
    for c in COST_BP:
        for u in UNDERLYING_BP:
            m, b = dv.net_of_costs(s, "k", "gross", c, u), dv.net_of_costs(s, "k_bar", "base", c, u)
            grid.append({"strategy": f"c = {c} bp, u = {u} bp", "Sharpe managed": sharpe(m), "Sharpe baseline": sharpe(b),
                         "difference": sharpe(m) - sharpe(b), "mean gap bp/month": float((m.mean() - b.mean()) * 1e4)})
    res["cost_grid"] = grid
    gap = float((s.net_M.mean() - s.net_B.mean()) * 1e4)                          # bp per month at base costs
    traded = lambda k: (2 * k.diff().abs().fillna(k.abs())).mean()                # $ traded per $ NAV per month
    # Break-even c uses the DIFFERENCE in trading between the strategies (step 4 ignored the baseline's one
    # first-month trade, which is why it printed 115 bp where this script gives 116 bp on 1927-1999).
    d_trade, d_k = float(traded(s.k) - traded(s.k_bar)), float(s.k.mean() - k_bar)
    res["breakeven"] = {"gap_bp": gap, "c": C0 + gap / d_trade if d_trade > 0 else float("nan"),
                        "u": U0 + gap / d_k if d_k > 0 else float("nan")}

    # robustness 1: volatility windows
    rob = [{"strategy": f"{WINDOW} days (primary)", "k_bar": k_bar, "mean k": float(s.k.mean()),
            "Sharpe managed net": sharpe(s.net_M), "Sharpe baseline net": sharpe(s.net_B),
            "difference": res["test2"]["diff"], "boot 2.5%": res["test2"]["lo"], "boot 97.5%": res["test2"]["hi"],
            "alpha % p.a.": res["test1"]["alpha_pa"], "t(alpha)": res["test1"]["t_alpha"],
            "worst month %": st_M["worst month %"], "max drawdown %": st_M["max drawdown %"]}]
    for w in ROBUST_WINDOWS:
        dfw, kw = build(umd, daily, w)
        sw = frame(dfw, kw, sample)
        bw, tw, stw = sr_diff_bootstrap(sw.net_M, sw.net_B), spanning(sw.gross, sw.r), dv.stats(sw.net_M)
        rob.append({"strategy": f"{w} days", "k_bar": kw, "mean k": float(sw.k.mean()),
                    "Sharpe managed net": sharpe(sw.net_M), "Sharpe baseline net": sharpe(sw.net_B),
                    "difference": bw["diff"], "boot 2.5%": bw["lo"], "boot 97.5%": bw["hi"],
                    "alpha % p.a.": tw["alpha_pa"], "t(alpha)": tw["t_alpha"],
                    "worst month %": stw["worst month %"], "max drawdown %": stw["max drawdown %"]})
    res["robust_windows"] = rob

    # robustness 2: excluding the largest crash months (returns and costs computed on the full series, then dropped)
    drop = [p for p in (pd.Period(m, "M") for m in CRASH[sample]) if p in s.index]
    x = s.drop(index=drop)
    res["excluded_months"] = [{"strategy": str(p), "UMD %": 100 * s.r[p], "k": s.k[p], "managed net %": 100 * s.net_M[p],
                               "baseline net %": 100 * s.net_B[p]} for p in drop]
    res["robust_ex"] = {"months": len(x), "sr_net_M": sharpe(x.net_M), "sr_net_B": sharpe(x.net_B),
                        "boot": sr_diff_bootstrap(x.net_M, x.net_B), "span": spanning(x.gross, x.r),
                        "stats_M": dv.stats(x.net_M), "stats_B": dv.stats(x.net_B)}

    # secondary: leg-level weights
    lg = legs(dv.to_period(read("mom10_monthly", end)), read("mom10_daily", end))
    sec, managed = [], {}
    for name in ("EW", "IV"):
        g = dv.run_rule(lg[name], lg[f"sig_{name}"], SIGMA_STAR, K_MAX)
        gd = g.loc[:DEV_END]
        kb = float(gd.gross.std() / gd.r.std())                                   # frozen on development months
        gs = g.loc[:DEV_END] if sample == "dev" else g.loc[EVAL_START:EVAL_END]
        sec.append(row(f"{name} legs, constant (k_bar {kb:.2f}), gross", kb * gs.r, kb))
        sec.append(row(f"{name} legs, vol-managed, gross", gs.gross, gs.k))
        managed[name] = gs.gross
    ls = lg.loc[:DEV_END] if sample == "dev" else lg.loc[EVAL_START:EVAL_END]
    res["secondary"] = {"table": sec, "first": str(ls.index[0]), "last": str(ls.index[-1]),
                        "wD1": float(ls.wD1.mean()), "wD10": float(ls.wD10.mean()),
                        "corr_umd": float(ls.EW.corr(umd.reindex(ls.index))),
                        "boot_IV_minus_EW": sr_diff_bootstrap(managed["IV"], managed["EW"])}
    res["_series"] = s
    return res


# ---------------------------------------------------------------- self-check against the committed development output
def selfcheck(res: dict) -> list[str]:
    sec = {r["strategy"].split(",")[0] + ("_const" if "constant" in r["strategy"] else "_managed"): r["Sharpe"]
           for r in res["secondary"]["table"]}
    got = {"months": f"{res['months']}", "k_bar": f"{res['k_bar']:.3f}", "sr_gross_M": f"{res['sr']['gross_M']:.2f}",
           "sr_net_M": f"{res['sr']['net_M']:.2f}", "sr_net_B": f"{res['sr']['net_B']:.2f}",
           "alpha_pa": f"{res['test1']['alpha_pa']:.2f}", "beta": f"{res['test1']['beta']:.2f}",
           "t_alpha": f"{res['test1']['t_alpha']:.2f}", "L": f"{res['test1']['L']}",
           "breakeven_u": f"{res['breakeven']['u']:.0f}",
           "sec_EW_const": f"{sec['EW legs_const']:.2f}", "sec_EW_managed": f"{sec['EW legs_managed']:.2f}",
           "sec_IV_const": f"{sec['IV legs_const']:.2f}", "sec_IV_managed": f"{sec['IV legs_managed']:.2f}"}
    return [f"{k}: got {got[k]}, expected {v}" for k, v in DEV_EXPECTED.items() if got[k] != v]


# ---------------------------------------------------------------- report
def table(rows: list[dict], fmt: str = "{:.2f}") -> str:
    return dv.md_table(rows, fmt)


def report(res: dict, meta: list[str]) -> str:
    t1, t2, t3, ex, be, rx, sec = (res[k] for k in ("test1", "test2", "test3", "exposure", "breakeven", "robust_ex", "secondary"))
    dev = res["sample"] == "dev"
    title = ("# Self-check on the development sample (1927-1999 only)" if dev
             else "# Evaluation results, frozen specification (Jan 2000 - Aug 2026)")
    L = [title, "", *meta, "",
         "## 0. Specification (frozen at the design review, Nov 12, 2026; nothing is chosen in this script)",
         f"- Managed: r_M,t = k_t x UMD_t, k_t = min(sigma*/sigma_hat_(t-1), k_max), sigma* = {SIGMA_STAR:.0%}, k_max = {K_MAX:g}; "
         f"sigma_hat = sqrt(252) x std of the last {WINDOW} daily UMD returns through the last trading day of month t-1.",
         f"- Baseline: constant k_bar x UMD with k_bar = {res['k_bar']:.3f}, set on 1927-1999 and held fixed.",
         f"- Costs (assumptions): scaling c x 2|dk| (base c = {C0} bp); underlying u x k per month (base u = {U0} bp); "
         f"financing {FIN:.2%} p.a. x k. Both strategies pay all three. Each strategy starts in the first month of the "
         "sample and pays the cost of building its position in that month.",
         f"- Sample: {res['first']} to {res['last']}, {res['months']} months. Returns are monthly excess returns.", "",
         "## 1. Main results", table(res["table"]), "",
         "## 2. Test 1: value beyond constant exposure (gross)",
         f"- r_M = alpha + beta x UMD: alpha = {t1['alpha_pa']:.2f}% p.a., beta = {t1['beta']:.2f}, "
         f"HAC t(alpha) = {t1['t_alpha']:.2f} (Newey-West, L = {t1['L']}, T = {t1['T']}).",
         f"- 95% interval for alpha: [{t1['lo']:.2f}%, {t1['hi']:.2f}%] p.a. Reading: {reading(t1['lo'], t1['hi'])}.", "",
         "## 3. Test 2: risk-matched Sharpe-ratio difference (net, base costs)",
         f"- Sharpe managed {res['sr']['net_M']:.2f} vs baseline {res['sr']['net_B']:.2f}; difference = {t2['diff']:.2f}.",
         f"- Circular block bootstrap ({BLOCK}-month blocks, {N_BOOT:,} resamples, seed {SEED}): 95% interval "
         f"[{t2['lo']:.2f}, {t2['hi']:.2f}], bootstrap s.e. {t2['se']:.2f}, share of resamples with difference <= 0: "
         f"{100 * t2['share_le_0']:.1f}%. Reading: {reading(t2['lo'], t2['hi'])}.",
         f"- Average exposure: managed {ex['mean_k']:.2f}, baseline {res['k_bar']:.2f}. Gross volatility: managed "
         f"{ex['vol_M']:.2f}%, baseline {ex['vol_B']:.2f}% p.a. (k_bar was matched on 1927-1999, so the two need not be "
         "equal here; a Sharpe ratio does not depend on the level of k_bar apart from the first-month cost).", "",
         "## 4. Test 3: crash losses (net, base costs)",
         f"- Worst month: managed {t3['worst_M']:.2f}% ({t3['worst_M_month']}) vs baseline {t3['worst_B']:.2f}% ({t3['worst_B_month']}).",
         f"- Maximum drawdown: managed {t3['mdd_M']:.2f}% vs baseline {t3['mdd_B']:.2f}%.", "",
         "## 5. Exposure and implementation",
         f"- k: mean {ex['mean_k']:.2f}, min {ex['min_k']:.2f}, max {ex['max_k']:.2f}; months at the cap: {ex['at_cap_pct']:.1f}%; "
         f"gross exposure = 2k, so on average {2 * ex['mean_k']:.2f}x NAV (cap {2 * K_MAX:g}x).",
         f"- Mean |dk| per month = {ex['mean_abs_dk']:.3f}; trading from scaling = {ex['scaling_turnover_pa']:.2f}x NAV per year "
         "(both legs), on top of UMD's own turnover, which the underlying cost u stands for.",
         f"- Realized managed volatility / sigma* = {ex['realized_over_target']:.2f}.", "",
         "## 6. Cost sensitivity", table(res["cost_grid"]), "",
         f"- Net mean gap, managed minus baseline, at base costs: {be['gap_bp']:.1f} bp per month.",
         f"- Break-even scaling cost c: {be['c']:.0f} bp per dollar traded; break-even underlying cost u: {be['u']:.0f} bp "
         "per unit of k per month (the cost level at which the mean gap is zero, the other cost at its base value; "
         "a value below the base case means the managed strategy does not cover its extra cost at base assumptions; "
         "nan means the managed strategy has no higher exposure or trading than the baseline).", "",
         "## 7. Robustness 1: volatility window (k_bar re-matched on 1927-1999 for each window)",
         table(res["robust_windows"]), "",
         "## 8. Robustness 2: excluding the largest crash months",
         "Months removed (net returns are computed on the full series first, then these months are dropped):",
         table(res["excluded_months"]) if res["excluded_months"] else "(none of the listed months is in this sample)", "",
         f"- {rx['months']} months remain. Sharpe net: managed {rx['sr_net_M']:.2f} vs baseline {rx['sr_net_B']:.2f}; "
         f"difference {rx['boot']['diff']:.2f}, 95% bootstrap interval [{rx['boot']['lo']:.2f}, {rx['boot']['hi']:.2f}]. "
         f"Reading: {reading(rx['boot']['lo'], rx['boot']['hi'])}.",
         f"- Spanning regression without these months: alpha = {rx['span']['alpha_pa']:.2f}% p.a., t = {rx['span']['t_alpha']:.2f} "
         f"(L = {rx['span']['L']}; the remaining months are treated as consecutive).",
         f"- Worst month: managed {rx['stats_M']['worst month %']:.2f}% vs baseline {rx['stats_B']['worst month %']:.2f}%; "
         f"maximum drawdown: managed {rx['stats_M']['max drawdown %']:.2f}% vs baseline {rx['stats_B']['max drawdown %']:.2f}%.", "",
         f"## 9. Secondary: leg-level weights ({sec['first']} to {sec['last']}; gross, reported separately from the primary test)",
         table(sec["table"]), "",
         f"- Sharpe difference, IV vol-managed minus EW vol-managed: {sec['boot_IV_minus_EW']['diff']:.2f}, 95% bootstrap interval "
         f"[{sec['boot_IV_minus_EW']['lo']:.2f}, {sec['boot_IV_minus_EW']['hi']:.2f}].",
         f"- Average weight on D1 inside the loser leg: IV {sec['wD1']:.3f} vs EW 0.333; on D10 inside the winner leg: IV {sec['wD10']:.3f}. "
         f"Correlation of the EW decile spread with UMD: {sec['corr_umd']:.3f}.", ""]
    return "\n".join(L)


# ---------------------------------------------------------------- figures
INK, INK2, GRID, AXIS, BLUE, ORANGE, BAND = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#257de0", "#f47230", "#efefef"


def figures(res: dict, prefix: str, output_dir: Path = OUT) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import ticker

    s = res["_series"]
    t = s.index.to_timestamp(how="end")
    crash = [pd.Period(m, "M") for m in CRASH[res["sample"]] if pd.Period(m, "M") in s.index]
    shaded = "\nShaded: crash months excluded in the second robustness check" if crash else ""
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": INK2,
                         "ytick.color": INK2, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
                         "font.family": "DejaVu Sans"})

    def base(title: str, subtitle: str):
        fig, ax = plt.subplots(figsize=(9, 4.8), dpi=200)
        fig.text(0.07, 0.96, title, fontsize=12.5, fontweight="bold", color=INK, va="top")
        fig.text(0.07, 0.905, subtitle + shaded, fontsize=9.5, color=INK2, va="top", linespacing=1.35)
        fig.subplots_adjust(left=0.07, right=0.78, top=0.79, bottom=0.09)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(which="both", length=0)
        for p in crash:
            ax.axvspan(p.to_timestamp(how="start"), p.to_timestamp(how="end"), color=BAND, zorder=0)
        return fig, ax

    def end_labels(ax, items):
        """Direct labels at the right edge; nudged apart if two would collide."""
        lo, hi = ax.get_ylim()
        log = ax.get_yscale() == "log"
        pos = lambda v: (np.log(v) - np.log(lo)) / (np.log(hi) - np.log(lo)) if log else (v - lo) / (hi - lo)
        ys = sorted(([min(max(pos(v), 0.03), 0.97), name, c] for v, name, c in items), key=lambda z: z[0])
        for i in range(1, len(ys)):
            ys[i][0] = max(ys[i][0], ys[i - 1][0] + 0.075)
        over = ys[-1][0] - 0.97
        if over > 0:                                    # keep the labels inside the plot height
            for z in ys:
                z[0] -= over
        for y, name, c in ys:
            ax.plot([1.012], [y], marker="o", markersize=5, color=c, transform=ax.transAxes, clip_on=False)
            ax.text(1.028, y, name, transform=ax.transAxes, va="center", ha="left", fontsize=9.5, color=INK)

    costs = f"net of assumed costs (c {C0} bp, u {U0} bp, financing {FIN:.2%} p.a.)"
    files = []

    # 1. growth of $1
    wM, wB = (1 + s.net_M).cumprod(), (1 + s.net_B).cumprod()
    fig, ax = base("Growth of $1: volatility-managed momentum vs constant exposure", f"Log scale, {costs}")
    ax.plot(t, wM, color=BLUE, linewidth=2)
    ax.plot(t, wB, color=ORANGE, linewidth=2)
    ax.set_yscale("log")
    lo, hi = ax.get_ylim()
    ax.yaxis.set_major_locator(ticker.FixedLocator([2.0 ** j for j in range(-8, 12) if lo <= 2.0 ** j <= hi]))
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"${v:g}"))
    ax.yaxis.set_minor_locator(ticker.NullLocator())
    end_labels(ax, [(wM.iloc[-1], f"Managed ${wM.iloc[-1]:.2f}", BLUE), (wB.iloc[-1], f"Baseline ${wB.iloc[-1]:.2f}", ORANGE)])
    files.append(f"{prefix}_cumulative.png")
    fig.savefig(output_dir / files[-1], facecolor="white")
    plt.close(fig)

    # 2. exposure
    fig, ax = base("Exposure k of the managed strategy",
                   f"Dollars in each leg per $1 of NAV (gross exposure = 2k); baseline holds k_bar = {res['k_bar']:.3f}")
    ax.plot(t, s.k, color=BLUE, linewidth=2)
    ax.axhline(res["k_bar"], color=ORANGE, linewidth=2)
    ax.axhline(K_MAX, color=AXIS, linewidth=1.2, linestyle=(0, (4, 3)))
    ax.set_ylim(0, K_MAX * 1.08)
    end_labels(ax, [(s.k.iloc[-1], "Managed k", BLUE), (res["k_bar"], "Baseline k_bar", ORANGE)])
    ax.text(t[0], K_MAX * 1.015, f"cap k_max = {K_MAX:g}", fontsize=9, color=INK2, va="bottom", ha="left")
    files.append(f"{prefix}_exposure.png")
    fig.savefig(output_dir / files[-1], facecolor="white")
    plt.close(fig)

    # 3. drawdown
    dd = lambda w: 100 * (w / w.cummax().clip(lower=1.0) - 1)
    fig, ax = base("Drawdown from the previous peak", f"Percent, {costs}")
    ax.plot(t, dd(wM), color=BLUE, linewidth=2)
    ax.plot(t, dd(wB), color=ORANGE, linewidth=2)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    end_labels(ax, [(dd(wM).iloc[-1], f"Managed, max {res['test3']['mdd_M']:.0f}%", BLUE),
                    (dd(wB).iloc[-1] - 1e-9, f"Baseline, max {res['test3']['mdd_B']:.0f}%", ORANGE)])
    files.append(f"{prefix}_drawdown.png")
    fig.savefig(output_dir / files[-1], facecolor="white")
    plt.close(fig)
    return files


# ---------------------------------------------------------------- output
def write(res: dict, prefix: str, report_path: Path, meta: list[str]) -> None:
    output_dir = report_path.parent
    output_dir.mkdir(parents=True, exist_ok=True)
    s = res.pop("_series")
    pd.DataFrame(res["table"]).set_index("strategy").to_csv(output_dir / f"{prefix}_results_table.csv", float_format="%.4f")
    out = s[["r", "sig", "k", "gross", "net_M", "k_bar", "base", "net_B"]].rename(
        columns={"r": "UMD", "sig": "sigma_hat", "gross": "managed_gross", "net_M": "managed_net",
                 "base": "baseline_gross", "net_B": "baseline_net"})
    out.index.name = "month"
    out.to_csv(output_dir / f"{prefix}_monthly_series.csv", float_format="%.6f")
    res["_series"] = s
    figs = figures(res, prefix, output_dir)
    res.pop("_series")
    (output_dir / f"{prefix}_headline.json").write_text(json.dumps(res, indent=2, default=float))
    display_dir = output_dir.relative_to(HERE).as_posix()
    text = report(res, meta) + "\n" + "\n".join(
        ["## 10. Files written", f"- {display_dir}/{prefix}_results_table.csv, {display_dir}/{prefix}_monthly_series.csv, "
         f"{display_dir}/{prefix}_headline.json", "- " + ", ".join(f"{display_dir}/{f}" for f in figs), ""])
    report_path.write_text(text)
    print(text)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", choices=["dev", "eval"], required=True)
    ap.add_argument("--rerun", metavar="REASON", help="re-run the evaluation after a documented correction")
    args = ap.parse_args()
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    meta = [f"Run: {stamp}; code: commit {git_state()}; python {sys.version.split()[0]}, pandas {pd.__version__}, "
            f"numpy {np.__version__}; bootstrap seed {SEED}."]

    if args.sample == "eval" and RESULT.exists() and not args.rerun:
        sys.exit(f"outputs/{RESULT.name} already exists. The evaluation is run once. If a correction is required, "
                 'run again with  --rerun "reason"  and record it in CHANGELOG.md.')

    # 1. Self-check uses data filtered to the development period (full CSVs are read first).
    dev = analyse("dev")
    bad = selfcheck(dev)
    if bad:
        sys.exit("SELF-CHECK FAILED (development numbers differ from outputs/dev_example.md):\n  " + "\n  ".join(bad)
                 + "\nEvaluation-period observations were not used in the self-check.")
    print("SELF-CHECK PASSED: development numbers match outputs/dev_example.md "
          f"(k_bar {dev['k_bar']:.3f}, net Sharpe {dev['sr']['net_M']:.2f} vs {dev['sr']['net_B']:.2f}, "
          f"t(alpha) {dev['test1']['t_alpha']:.2f}).\n")
    if args.sample == "dev":
        write(dev, "selfcheck_dev", OUT / "selfcheck_dev.md",
              meta + ["Development sample only. These numbers check the code; they are not evaluation evidence."])
        return

    # 2. the evaluation run
    res = analyse("eval")
    assert res["first"] == str(EVAL_START) and res["last"] == str(EVAL_END) and res["months"] == T_EVAL, \
        f"evaluation sample is {res['first']}..{res['last']} ({res['months']} months), expected {T_EVAL}"
    assert res["test1"]["L"] == L_EVAL, f"HAC lag is {res['test1']['L']}, the design review states {L_EVAL}"
    assert abs(res["k_bar"] - dev["k_bar"]) < 1e-12, "k_bar must be the development value"
    report_path = RESULT
    if args.rerun:
        runs_dir = OUT / "runs"
        runs_dir.mkdir(parents=True, exist_ok=True)
        run_dir = Path(tempfile.mkdtemp(prefix="evaluation-", dir=runs_dir))
        report_path = run_dir / RESULT.name
        meta.append(f"RE-RUN. Reason: {args.rerun}. Original evaluation artifacts remain in outputs/.")
    write(res, "eval", report_path, meta)


if __name__ == "__main__":
    main()
