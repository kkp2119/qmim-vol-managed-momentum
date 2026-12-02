"""Focused checks on synthetic data; these do not run the official evaluation."""
import importlib.util
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("evaluation", ROOT / "05_evaluate.py")
evaluation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluation)
dev = evaluation.dv


class StrategyTests(unittest.TestCase):
    def setUp(self):
        dates = pd.bdate_range("1999-01-01", "2000-04-28")
        values = 0.01 * np.sin(np.arange(len(dates)) / 4.0)
        self.daily = pd.Series(values, index=dates)
        self.months = pd.period_range("1999-01", "2000-04", freq="M")
        self.monthly = pd.Series(np.linspace(-0.04, 0.08, len(self.months)), index=self.months)

    def test_volatility_uses_last_126_observations_through_previous_month(self):
        march = pd.Period("2000-03", "M")
        expected = self.daily.loc[:"2000-02-29"].iloc[-126:].std() * np.sqrt(252)
        self.assertAlmostEqual(evaluation.trailing_vol(self.daily, 126)[march], expected)
        self.assertAlmostEqual(dev.trailing_vol(self.daily)[march], expected)
        changed = self.daily.copy()
        changed.loc["2000-03-01":] = 10.0
        self.assertAlmostEqual(evaluation.trailing_vol(changed, 126)[march], expected)
        self.assertAlmostEqual(dev.trailing_vol(changed)[march], expected)

    def test_rule_scales_returns_and_applies_exposure_cap(self):
        dates = pd.period_range("2000-01", periods=2, freq="M")
        result = dev.run_rule(pd.Series([0.02, -0.03], index=dates),
                              pd.Series([0.01, 0.12], index=dates), 0.06, 2.0)
        np.testing.assert_allclose(result.k, [2.0, 0.5])
        np.testing.assert_allclose(result.gross, [0.04, -0.015])

    def test_baseline_calibration_uses_only_development_months(self):
        df, k_bar = evaluation.build(self.monthly, self.daily, 126)
        development = df.loc[:evaluation.DEV_END]
        self.assertAlmostEqual(k_bar, development.gross.std() / development.r.std())
        modified = self.monthly.copy()
        modified.loc["2000-01":] = 100.0
        _, modified_k_bar = evaluation.build(modified, self.daily, 126)
        self.assertAlmostEqual(k_bar, modified_k_bar)
        sample = evaluation.frame(df, k_bar, "eval")
        np.testing.assert_allclose(sample.base, sample.r * k_bar)

    def test_both_strategies_pay_initial_cost_and_later_scaling_cost(self):
        periods = pd.period_range("2000-01", periods=2, freq="M")
        source = pd.DataFrame({"r": [0.02, -0.01], "k": [0.5, 0.7]}, index=periods)
        source["gross"] = source.r * source.k
        k_bar = 0.6
        sample = evaluation.frame(source, k_bar, "eval")
        c, u, fin = evaluation.C0 / 10000, evaluation.U0 / 10000, evaluation.FIN / 12
        expected_managed = [0.5 * 0.02 - 2 * c * 0.5 - u * 0.5 - fin * 0.5,
                            0.7 * -0.01 - 2 * c * 0.2 - u * 0.7 - fin * 0.7]
        expected_baseline = [0.6 * 0.02 - 2 * c * 0.6 - u * 0.6 - fin * 0.6,
                             0.6 * -0.01 - u * 0.6 - fin * 0.6]
        np.testing.assert_allclose(sample.net_M, expected_managed)
        np.testing.assert_allclose(sample.net_B, expected_baseline)

    def test_drawdown_includes_starting_wealth(self):
        self.assertAlmostEqual(dev.stats(pd.Series([-0.10, 0.0]))["max drawdown %"], 10.0)
        self.assertAlmostEqual(dev.stats(pd.Series([0.10, -0.20]))["max drawdown %"], 20.0)

    def test_rerun_writer_keeps_existing_artifacts_and_uses_run_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            outputs = root / "outputs"
            outputs.mkdir()
            names = ["evaluation_results.md", "eval_results_table.csv", "eval_monthly_series.csv",
                     "eval_headline.json", "eval_cumulative.png", "eval_exposure.png", "eval_drawdown.png"]
            for name in names:
                (outputs / name).write_text("original " + name)
            run = outputs / "runs" / "evaluation-test"
            idx = pd.period_range("2000-01", periods=1, freq="M")
            series = pd.DataFrame({"r": [0.1], "sig": [0.1], "k": [0.6], "gross": [0.06],
                                   "net_M": [0.05], "k_bar": [0.6], "base": [0.06], "net_B": [0.05]}, index=idx)
            result = {"table": [{"strategy": "example", "Sharpe": 0.5}], "_series": series}

            def fake_figures(res, prefix, output_dir):
                files = [prefix + "_cumulative.png", prefix + "_exposure.png", prefix + "_drawdown.png"]
                for name in files:
                    (output_dir / name).write_text("new figure")
                return files

            with patch.object(evaluation, "HERE", root), patch.object(evaluation, "figures", fake_figures), \
                 patch.object(evaluation, "report", return_value="Synthetic report"):
                evaluation.write(result, "eval", run / "evaluation_results.md", ["synthetic"])
            for name in names:
                self.assertEqual((outputs / name).read_text(), "original " + name)
                self.assertTrue((run / name).is_file(), name)
            self.assertIn("outputs/runs/evaluation-test/eval_monthly_series.csv",
                          (run / "evaluation_results.md").read_text())

    def test_main_sends_each_rerun_to_a_new_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            outputs = Path(temp) / "outputs"
            outputs.mkdir()
            original = outputs / "evaluation_results.md"
            original.write_text("original")
            dev_result = {"k_bar": 0.6, "sr": {"net_M": 0.2, "net_B": 0.1}, "test1": {"t_alpha": 1.0}}
            eval_result = {"first": "2000-01", "last": "2026-08", "months": 320, "k_bar": 0.6,
                           "test1": {"L": 5}}
            paths = []
            with patch.object(evaluation, "OUT", outputs), patch.object(evaluation, "RESULT", original), \
                 patch.object(evaluation, "git_state", return_value="synthetic"), \
                 patch.object(evaluation, "analyse", side_effect=lambda sample: dev_result if sample == "dev" else eval_result), \
                 patch.object(evaluation, "selfcheck", return_value=[]), \
                 patch.object(evaluation, "write", side_effect=lambda res, prefix, path, meta: paths.append(path)), \
                 patch("sys.argv", ["05_evaluate.py", "--sample", "eval", "--rerun", "synthetic test"]), \
                 contextlib.redirect_stdout(io.StringIO()):
                evaluation.main()
                evaluation.main()
            self.assertNotEqual(paths[0].parent, paths[1].parent)
            self.assertTrue(all(path.parent.parent == outputs / "runs" for path in paths))
            self.assertEqual(original.read_text(), "original")


if __name__ == "__main__":
    unittest.main()
