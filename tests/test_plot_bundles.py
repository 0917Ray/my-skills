"""Behavioral checks for portable, data-preserving figure bundles across all plotting skills."""

import csv
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BAR = ROOT / "skills/plot-bar-charts/scripts/plot_bar_charts.py"
TRAINING = ROOT / "skills/plot-training-curves/scripts/plot_training_curves.py"
SCALING = ROOT / "skills/plot-scientific-figures/scripts/plot_scaling_curves.py"
CORRELATION = ROOT / "skills/plot-scientific-figures/scripts/plot_correlation_matrix.py"
PARETO = ROOT / "skills/plot-scientific-figures/scripts/plot_pareto_frontier.py"
OKLCH = ROOT / "skills/scientific-color-system/scripts/plot_oklch_palette.py"


class PlotBundleTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.directory = Path(self.scratch.name)

    def run_plot(self, script, *args, success=True, cwd=None):
        result = subprocess.run(
            [sys.executable, str(script), *(str(arg) for arg in args)],
            cwd=cwd or self.directory,
            text=True,
            capture_output=True,
        )
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return result

    def write_csv(self, name, fields, rows):
        path = self.directory / name
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(fields)
            writer.writerows(rows)
        return path

    def redraw_without_source(self, stem, change):
        data = self.directory / f"{stem}_data.csv"
        config_path = self.directory / f"{stem}_config.json"
        script = self.directory / f"{stem}_plot.py"
        self.assertTrue(data.exists() and config_path.exists() and script.exists())
        before = data.read_bytes()
        mtime = data.stat().st_mtime_ns
        image = self.directory / "png" / (
            f"{stem}.png"
            if (self.directory / "png" / f"{stem}.png").exists()
            else f"{stem}_a_train_loss.png"
        )
        image_before = image.read_bytes()
        config = json.loads(config_path.read_text(encoding="utf-8"))
        self.assertTrue(Path(config["data"]["source"]).is_absolute())
        change(config)
        config_path.write_text(json.dumps(config), encoding="utf-8")
        self.run_plot(script, "--config", config_path, cwd=ROOT)
        self.assertEqual(data.read_bytes(), before)
        self.assertEqual(data.stat().st_mtime_ns, mtime)
        self.assertNotEqual(image.read_bytes(), image_before)

    def test_single_bar_replots_without_analysis(self):
        source = self.write_csv(
            "source.csv",
            ["method", "score", "std"],
            [["Base", "0.7100000000001", 0.02], ["Ours", 0.83, 0.01]],
        )
        output = self.directory / "single.png"
        self.run_plot(
            BAR,
            source,
            "--mode",
            "single",
            "--label-column",
            "method",
            "--value-column",
            "score",
            "--error-column",
            "std",
            "--highlight-label",
            "Ours",
            "--output",
            output,
        )
        source.unlink()
        self.redraw_without_source("single", lambda config: config["bars"].update(bar_width=0.42))
        self.assertTrue((self.directory / "png" / output.name).exists())
        self.assertIn("0.7100000000001", (self.directory / "single_data.csv").read_text())

    def test_single_bar_strictly_enforces_two_color_highlight_rule(self):
        spec = importlib.util.spec_from_file_location("bar_under_test", BAR)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        try:
            spec.loader.exec_module(module)
            expected_base = module.bar_fill_rgba("#9BBEC0", 0.52, True)
            expected_hi = module.bar_fill_rgba("#971B49", 0.52, True)

            # 1) Auto-matches 'Ours' when highlight_label is omitted
            cfg = copy_cfg = json.loads(json.dumps(module.DEFAULT_CONFIG))
            fig = module.plot_single_bar(
                ["Vanilla SFT", "GRPO", "Ours"],
                module.np.array([74.6, 82.4, 86.3]),
                None,
                copy_cfg,
                highlight_label=None,
            )
            ax = fig.axes[0]
            module.np.testing.assert_allclose(ax.patches[0].get_facecolor(), expected_base)
            module.np.testing.assert_allclose(ax.patches[1].get_facecolor(), expected_base)
            module.np.testing.assert_allclose(ax.patches[2].get_facecolor(), expected_hi)
            module.plt.close(fig)

            # 2) Auto-highlights optimal (max) bar when neither highlight_label nor 'Ours' exists
            fig2 = module.plot_single_bar(
                ["ResNet-50", "ViT-B/16", "ConvNeXt-T"],
                module.np.array([76.1, 81.8, 79.4]),
                None,
                cfg,
                highlight_label=None,
            )
            ax2 = fig2.axes[0]
            module.np.testing.assert_allclose(ax2.patches[0].get_facecolor(), expected_base)
            module.np.testing.assert_allclose(ax2.patches[1].get_facecolor(), expected_hi)
            module.np.testing.assert_allclose(ax2.patches[2].get_facecolor(), expected_base)
            module.plt.close(fig2)

            # 3) Respects higher_is_better=False when auto-selecting optimal bar
            cfg_low = json.loads(json.dumps(module.DEFAULT_CONFIG))
            cfg_low["best_star"]["higher_is_better"] = False
            fig3 = module.plot_single_bar(
                ["FP16", "INT4", "INT8"],
                module.np.array([18.4, 7.9, 11.2]),
                None,
                cfg_low,
                highlight_label=None,
            )
            ax3 = fig3.axes[0]
            module.np.testing.assert_allclose(ax3.patches[0].get_facecolor(), expected_base)
            module.np.testing.assert_allclose(ax3.patches[1].get_facecolor(), expected_hi)
            module.np.testing.assert_allclose(ax3.patches[2].get_facecolor(), expected_base)
            module.plt.close(fig3)
        finally:
            sys.modules.pop(spec.name, None)

        # 4) Explicit nonexistent highlight_label fails instead of falling back to palette
        source = self.write_csv("s.csv", ["method", "score"], [["A", 1.0], ["B", 2.0]])
        res = self.run_plot(
            BAR,
            source,
            "--mode",
            "single",
            "--label-column",
            "method",
            "--value-column",
            "score",
            "--highlight-label",
            "MissingLabel",
            success=False,
        )
        self.assertIn("highlight_label", res.stderr)

    def test_grouped_bar_with_dual_winner_stars_replots(self):
        source = self.write_csv(
            "source.csv",
            ["dataset", "method", "score"],
            [
                ["A", "Base SFT", 0.50],
                ["A", "DPO", 0.56],
                ["A", "SimPO", 0.61],
                ["A", "GRPO", 0.68],
                ["A", "Ours", 0.74],
                ["B", "Base SFT", 0.52],
                ["B", "DPO", 0.58],
                ["B", "SimPO", 0.63],
                ["B", "GRPO", 0.77],
                ["B", "Ours", 0.75],
            ],
        )
        self.run_plot(
            BAR,
            source,
            "--mode",
            "grouped",
            "--group-column",
            "dataset",
            "--series-column",
            "method",
            "--value-column",
            "score",
            "--output",
            self.directory / "grouped.png",
        )
        source.unlink()
        self.redraw_without_source(
            "grouped", lambda config: config["figure"].update(grouped_figsize=[8.2, 5.0])
        )

    def test_training_multiple_and_single_replot(self):
        source = self.write_csv(
            "source.csv",
            ["step", "loss", "eval_loss", "learning_rate"],
            [
                [1, 1.9, "", 0.001],
                [2, 1.7, 1.8, 0.0008],
                [3, 1.5, "", 0.0005],
                [4, 1.3, 1.4, 0.0002],
            ],
        )
        self.run_plot(
            TRAINING, source, "--mode", "all-separate", "--output", self.directory / "curves.png"
        )
        source.unlink()
        self.redraw_without_source("curves", lambda config: config["plot"].update(smooth=3))
        self.assertTrue((self.directory / "png/curves_d_lr_schedule.png").exists())
        config_path = self.directory / "curves_config.json"
        config = json.loads(config_path.read_text())
        config["plot"]["mode"] = "validation-loss"
        config_path.write_text(json.dumps(config))
        self.run_plot(
            self.directory / "curves_plot.py",
            "--config",
            config_path,
            "--output",
            self.directory / "validation.png",
        )
        self.assertTrue((self.directory / "png/validation.png").exists())
        self.assertEqual(config["axis"]["xlabel"], "Step")

    def test_scaling_curves_replots_without_source(self):
        source = self.write_csv(
            "scaling_src.csv",
            ["tokens_b", "ours_mean", "ours_std", "grpo_mean", "grpo_std"],
            [
                [2, "54.50000000001", 1.15, 52.0, 1.30],
                [4, 62.63, 0.81, 59.31, 0.92],
                [8, 69.72, 0.66, 65.64, 0.75],
            ],
        )
        self.run_plot(SCALING, source, "--output", self.directory / "scaling.png", "--pdf")
        source.unlink()
        self.assertTrue((self.directory / "pdf/scaling.pdf").exists())
        self.assertIn("54.50000000001", (self.directory / "scaling_data.csv").read_text())
        self.redraw_without_source("scaling", lambda cfg: cfg["style"].update(linewidth=2.6))

    def test_correlation_matrix_replots_without_source(self):
        source = self.write_csv(
            "corr_src.csv",
            ["module", "Embed", "Attn", "MLP"],
            [
                ["Embed", 1.0, "0.64000000001", -0.22],
                ["Attn", "0.64000000001", 1.0, 0.51],
                ["MLP", -0.22, 0.51, 1.0],
            ],
        )
        self.run_plot(CORRELATION, source, "--output", self.directory / "corr.png", "--pdf")
        source.unlink()
        self.assertTrue((self.directory / "pdf/corr.pdf").exists())
        self.assertIn("0.64000000001", (self.directory / "corr_data.csv").read_text())
        self.redraw_without_source("corr", lambda cfg: cfg["cells"].update(tile_size=0.74))

    def test_pareto_frontier_replots_without_source(self):
        source = self.write_csv(
            "pareto_src.csv",
            ["model", "family", "latency_ms", "score", "bubble_area"],
            [
                ["Ours-S", "Ours", 6.2, "78.40000000001", 140],
                ["Ours-L", "Ours", 19.8, 87.6, 290],
                ["GRPO-7B", "Strong Baseline", 13.8, 80.9, 195],
            ],
        )
        self.run_plot(PARETO, source, "--output", self.directory / "pareto.png", "--pdf")
        source.unlink()
        self.assertTrue((self.directory / "pdf/pareto.pdf").exists())
        self.assertIn("78.40000000001", (self.directory / "pareto_data.csv").read_text())
        self.redraw_without_source("pareto", lambda cfg: cfg["scatter"].update(edge_width=2.1))

    def test_oklch_palette_preset_and_replot(self):
        self.run_plot(
            OKLCH,
            "--preset",
            "luojia-cityu",
            "--output",
            self.directory / "oklch.png",
            "--pdf",
        )
        self.assertTrue((self.directory / "png/oklch.png").exists())
        self.assertTrue((self.directory / "pdf/oklch.pdf").exists())
        self.redraw_without_source("oklch", lambda cfg: cfg["diagram"].update(lang="en"))

    def test_bar_rejects_duplicates_missing_pairs_and_invalid_errors(self):
        cases = [
            ([["A", "X", 1], ["A", "X", 2]], "duplicate"),
            ([["A", "X", 1], ["A", "Y", 2], ["B", "X", 3]], "Missing"),
        ]
        for rows, message in cases:
            with self.subTest(message=message):
                source = self.write_csv("bad.csv", ["group", "series", "value"], rows)
                result = self.run_plot(
                    BAR,
                    source,
                    "--mode",
                    "grouped",
                    "--group-column",
                    "group",
                    "--series-column",
                    "series",
                    "--value-column",
                    "value",
                    success=False,
                )
                self.assertIn(message, result.stderr)
        source = self.write_csv("bad_error.csv", ["label", "value", "error"], [["A", 2, -1]])
        result = self.run_plot(
            BAR,
            source,
            "--mode",
            "single",
            "--label-column",
            "label",
            "--value-column",
            "value",
            "--error-column",
            "error",
            success=False,
        )
        self.assertIn("invalid nonnegative", result.stderr)

    def test_training_rejects_missing_x_and_required_series(self):
        source = self.write_csv(
            "missing_x.csv", ["step", "loss", "eval_loss"], [[1, 1.1, ""], ["", 0.9, ""]]
        )
        result = self.run_plot(TRAINING, source, "--mode", "training-loss", success=False)
        self.assertIn("missing or invalid step", result.stderr)
        source = self.write_csv("no_val.csv", ["step", "loss", "learning_rate"], [[1, 1.1, 0.001]])
        result = self.run_plot(TRAINING, source, "--mode", "all-separate", success=False)
        self.assertIn("validation loss", result.stderr)

    def test_bundle_name_cannot_overwrite_raw_input(self):
        conflict_cases = [
            (
                BAR,
                "figure_data.csv",
                ["method", "score"],
                [["A", 0.5]],
                ["--mode", "single", "--label-column", "method", "--value-column", "score"],
                "figure.png",
            ),
            (
                TRAINING,
                "curve_data.csv",
                ["step", "loss"],
                [[1, 0.5]],
                ["--mode", "training-loss"],
                "curve.png",
            ),
            (
                SCALING,
                "scale_data.csv",
                ["tokens_b", "ours_mean"],
                [[2, 50.0], [4, 60.0]],
                [],
                "scale.png",
            ),
            (
                CORRELATION,
                "mat_data.csv",
                ["module", "A", "B"],
                [["A", 1.0, 0.2], ["B", 0.2, 1.0]],
                [],
                "mat.png",
            ),
            (
                PARETO,
                "front_data.csv",
                ["model", "family", "latency_ms", "score"],
                [["M1", "Ours", 5.0, 80.0]],
                [],
                "front.png",
            ),
            (
                OKLCH,
                "pal_data.csv",
                ["id", "group", "hex", "x", "l"],
                [["t1", "teal", "#004E51", 1.0, 0.39]],
                [],
                "pal.png",
            ),
        ]
        for script, csv_name, fields, rows, extra, out_name in conflict_cases:
            with self.subTest(script=script.name):
                source = self.write_csv(csv_name, fields, rows)
                original = source.read_bytes()
                result = self.run_plot(
                    script,
                    source,
                    *extra,
                    "--output",
                    self.directory / out_name,
                    success=False,
                )
                self.assertIn("conflicts", result.stderr)
                self.assertEqual(source.read_bytes(), original)

    def test_bundle_formats_and_relocation(self):
        relocation_cases = [
            (
                BAR,
                ["label", "score"],
                [["A", 0.5]],
                ["--mode", "single", "--label-column", "label", "--value-column", "score"],
            ),
            (TRAINING, ["step", "loss"], [[1, 1.5], [2, 0.5]], ["--mode", "training-loss"]),
            (SCALING, ["tokens_b", "ours_mean"], [[2, 55.0], [4, 65.0]], []),
            (CORRELATION, ["module", "A", "B"], [["A", 1.0, 0.3], ["B", 0.3, 1.0]], []),
            (
                PARETO,
                ["model", "family", "latency_ms", "score"],
                [["M1", "Ours", 6.0, 80.0], ["M2", "Base", 12.0, 75.0]],
                [],
            ),
        ]
        for script, fields, rows, options in relocation_cases:
            with self.subTest(script=script.name):
                source = self.write_csv("raw.csv", fields, rows)
                bundle = self.directory / script.stem
                self.run_plot(
                    script, source, *options, "--bundle-dir", bundle, "--output", "figure.png", "--pdf"
                )
                self.assertTrue((bundle / "png/figure.png").exists())
                self.assertTrue((bundle / "pdf/figure.pdf").exists())
                self.assertFalse((bundle / "png/figure_config.json").exists())
                source.unlink()
                moved = self.directory / (script.stem + "_moved")
                shutil.move(str(bundle), moved)
                data = moved / "figure_data.csv"
                original = (data.read_bytes(), data.stat().st_mtime_ns)
                config_path = moved / "figure_config.json"
                config = json.loads(config_path.read_text())
                config["figure"]["figsize"] = [5.5, 4.2]
                config_path.write_text(json.dumps(config))
                (moved / "png/figure.png").unlink()
                (moved / "pdf/figure.pdf").unlink()
                self.run_plot(moved / "figure_plot.py", "--config", config_path, cwd=ROOT)
                self.assertTrue((moved / "png/figure.png").exists())
                self.assertTrue((moved / "pdf/figure.pdf").exists())
                self.assertEqual((data.read_bytes(), data.stat().st_mtime_ns), original)
                self.assertFalse(bundle.exists())

    def test_legacy_output_path_and_cli_override(self):
        source = self.write_csv("source.csv", ["step", "loss"], [[1, 1], [2, 0.5]])
        bundle = self.directory / "plots"
        self.run_plot(
            TRAINING, source, "--mode", "training-loss", "--output", bundle / "png/curve.png", "--pdf"
        )
        self.assertTrue((bundle / "pdf/curve.pdf").exists())
        config = bundle / "curve_config.json"
        replacement = self.directory / "replacement/changed.png"
        self.run_plot(bundle / "curve_plot.py", "--config", config, "--output", replacement, cwd=ROOT)
        self.assertTrue((replacement.parent / "png/changed.png").exists())
        self.assertTrue((replacement.parent / "pdf/changed.pdf").exists())
        self.assertFalse((bundle / "png/changed.png").exists())

    def test_sparse_json_nulls_preserve_observations(self):
        source = self.directory / "trainer.json"
        source.write_text(
            json.dumps(
                {
                    "log_history": [
                        {"step": 1, "loss": 2.123456789012345, "eval_loss": None},
                        {"step": 1, "eval_loss": 2.4},
                        {"step": 2, "loss": 1.2, "eval_loss": "  "},
                        {"step": 3, "loss": 1.0, "eval_loss": 1.4},
                    ]
                }
            )
        )
        self.run_plot(TRAINING, source, "--mode", "train-vs-val", "--output", self.directory / "curve.png")
        with (self.directory / "curve_data.csv").open() as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([row["val_loss"] for row in rows], ["", "2.4", "", "1.4"])
        self.assertEqual(float(rows[0]["train_loss"]), 2.123456789012345)
        source.unlink()
        self.run_plot(self.directory / "curve_plot.py", "--config", self.directory / "curve_config.json")

    def test_training_rejects_restarted_and_duplicate_metric_steps(self):
        for steps in ([1, 2, 1, 2], [1, 1], [2, 1]):
            with self.subTest(steps=steps):
                source = self.write_csv(
                    "restarted.csv", ["step", "loss"], [[s, i + 0.5] for i, s in enumerate(steps)]
                )
                result = self.run_plot(TRAINING, source, "--mode", "training-loss", success=False)
                self.assertIn("strictly increasing", result.stderr)
                self.assertFalse((self.directory / "png").exists())

    def test_training_rejects_invalid_present_measurements(self):
        for value in ("NaN", "bad", True, float("inf")):
            with self.subTest(value=value):
                source = self.directory / "invalid.json"
                source.write_text(json.dumps([{"step": 1, "loss": value}]))
                result = self.run_plot(TRAINING, source, "--mode", "training-loss", success=False)
                self.assertIn("invalid loss", result.stderr)

    def test_smoothing_uses_exact_window_without_changing_raw_values(self):
        spec = importlib.util.spec_from_file_location("training_under_test", TRAINING)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        try:
            spec.loader.exec_module(module)
            raw = module.np.array([0.0, 1.0, 4.0, 9.0, 16.0, 25.0, 36.0])
            before = raw.copy()
            expected_windows = {
                1: [0, 1, 4, 9, 16, 25, 36],
                2: [0, 0.5, 2.5, 6.5, 12.5, 20.5, 30.5],
                3: [0.5, 5 / 3, 14 / 3, 29 / 3, 50 / 3, 77 / 3, 30.5],
                4: [0.5, 5 / 3, 3.5, 7.5, 13.5, 21.5, 77 / 3],
                5: [5 / 3, 3.5, 6, 11, 18, 21.5, 77 / 3],
                20: [3.5, 6, 55 / 6, 13, 91 / 6, 18, 21.5],
            }
            for window, expected in expected_windows.items():
                with self.subTest(window=window):
                    module.np.testing.assert_allclose(module.moving_average(raw, window), expected)
            module.np.testing.assert_array_equal(raw, before)
        finally:
            sys.modules.pop(spec.name, None)

    def test_config_validation_reports_field_before_loading_data(self):
        cases = [
            (BAR, {"bars": {"bar_wdith": 0.2}}, "bars.bar_wdith"),
            (BAR, {"bars": {"color_mode": "palette"}}, "bars.color_mode"),
            (BAR, {"bars": {"face_alpha": 2}}, "bars.face_alpha"),
            (BAR, {"bars": {"bar_width": 0}}, "bars.bar_width"),
            (BAR, {"best_star": {"inner_ratio": 1.2}}, "best_star.inner_ratio"),
            (BAR, {"legend": {"ncol": True}}, "legend.ncol"),
            (BAR, {"output": {"pdf": "false"}}, "output.pdf"),
            (TRAINING, {"plot": {"smoth": 4}}, "plot.smoth"),
            (TRAINING, {"plot": {"smooth": True}}, "plot.smooth"),
            (TRAINING, {"plot": {"mode": "typo"}}, "plot.mode"),
            (TRAINING, {"axis": {"xlim": [2, 1]}}, "axis.xlim"),
            (TRAINING, {"figure": {"figsize": [7, -1]}}, "figure.figsize"),
            (TRAINING, {"figure": {"dpi": float("nan")}}, "figure.dpi"),
            (TRAINING, {"series": {"train_loss": {"marker_size": -1}}}, "series.train_loss.marker_size"),
            (TRAINING, {"series": {"train_loss": {"marker_knockout": "yes"}}}, "series.train_loss.marker_knockout"),
            (TRAINING, {"legend": None}, "legend"),
            (SCALING, {"style": {"band_alpha": 1.5}}, "style.band_alpha"),
            (SCALING, {"axis": {"xscale": "log3"}}, "axis.xscale"),
            (CORRELATION, {"colormap": {"glaze_strength": 1.5}}, "colormap.glaze_strength"),
            (CORRELATION, {"cells": {"tile_size": 1.2}}, "cells.tile_size"),
            (PARETO, {"scatter": {"face_alpha": -0.2}}, "scatter.face_alpha"),
            (PARETO, {"families": {"Ours": {"unknown_key": 1}}}, "families.Ours.unknown_key"),
            (OKLCH, {"diagram": {"lang": "fr"}}, "diagram.lang"),
        ]
        for script, values, field in cases:
            with self.subTest(script=script.name, field=field):
                config = self.directory / "bad.json"
                config.write_text(json.dumps(values))
                result = self.run_plot(
                    script, self.directory / "nonexistent.csv", "--config", config, success=False
                )
                self.assertIn(field, result.stderr)
                self.assertNotIn("FileNotFoundError", result.stderr)
        self.assertFalse((self.directory / "png").exists())

    def test_cli_override_preserves_input_bundle_config(self):
        override_cases = [
            (
                BAR,
                ["label", "score"],
                [["A", 0.5]],
                ["--mode", "single", "--label-column", "label", "--value-column", "score"],
                "text",
                "title",
                "Updated",
                ["--title", "Updated"],
            ),
            (
                TRAINING,
                ["step", "loss"],
                [[1, 1.5], [2, 0.5]],
                ["--mode", "training-loss"],
                "plot",
                "smooth",
                2,
                ["--smooth", "2"],
            ),
            (
                SCALING,
                ["tokens_b", "ours_mean"],
                [[2, 55.0], [4, 65.0]],
                [],
                "text",
                "title",
                "New Scaling",
                ["--title", "New Scaling"],
            ),
            (
                CORRELATION,
                ["module", "A", "B"],
                [["A", 1.0, 0.3], ["B", 0.3, 1.0]],
                [],
                "text",
                "title",
                "New Matrix",
                ["--title", "New Matrix"],
            ),
            (
                PARETO,
                ["model", "family", "latency_ms", "score"],
                [["M1", "Ours", 6.0, 80.0]],
                [],
                "text",
                "title",
                "New Pareto",
                ["--title", "New Pareto"],
            ),
        ]
        for script, fields, rows, options, section, key, expected, change in override_cases:
            with self.subTest(script=script.name):
                source = self.write_csv("raw.csv", fields, rows)
                bundle = self.directory / script.stem
                self.run_plot(
                    script, source, *options, "--bundle-dir", bundle, "--output", "figure.png"
                )
                config_path = bundle / "figure_config.json"
                original = config_path.read_bytes()
                self.run_plot(bundle / "figure_plot.py", "--config", config_path, *change, cwd=ROOT)
                self.assertEqual(config_path.read_bytes(), original)
                effective = json.loads((bundle / "figure_render_config.json").read_text())
                self.assertEqual(effective[section][key], expected)

    def test_yaml_and_json_share_interface_and_path_rules(self):
        yaml_cases = [
            (
                BAR,
                "data:\n  input: source.csv\n  mode: single\n  label_column: method\n  value_column: score\n",
                ["method", "score"],
                [["A", 0.5]],
            ),
            (
                TRAINING,
                "data:\n  input: source.csv\nplot:\n  mode: training-loss\n  smooth: 2\n",
                ["step", "loss"],
                [[1, 2], [2, 1]],
            ),
            (
                SCALING,
                "data:\n  input: source.csv\n  x_column: tokens_b\n",
                ["tokens_b", "ours_mean"],
                [[2, 50.0], [4, 60.0]],
            ),
            (
                CORRELATION,
                "data:\n  input: source.csv\n",
                ["module", "A", "B"],
                [["A", 1.0, 0.4], ["B", 0.4, 1.0]],
            ),
            (
                PARETO,
                "data:\n  input: source.csv\n",
                ["model", "family", "latency_ms", "score"],
                [["M1", "Ours", 5.0, 82.0]],
            ),
        ]
        for script, body, fields, rows in yaml_cases:
            with self.subTest(script=script.name):
                folder = self.directory / script.stem
                folder.mkdir()
                source = folder / "source.csv"
                with source.open("w", newline="") as handle:
                    writer = csv.writer(handle)
                    writer.writerow(fields)
                    writer.writerows(rows)
                config = folder / "settings.yaml"
                config.write_text(
                    body + "output:\n  bundle_dir: figures\n  filename: curve.png\n  pdf: true\n"
                )
                original = config.read_bytes()
                self.run_plot(script, "--config", config, cwd=ROOT)
                bundle = folder / "figures"
                self.assertTrue((bundle / "png/curve.png").exists())
                self.assertTrue((bundle / "pdf/curve.pdf").exists())
                self.assertEqual(config.read_bytes(), original)
                source.unlink()
                self.run_plot(
                    bundle / "curve_plot.py", "--config", bundle / "curve_config.json", cwd=ROOT
                )


if __name__ == "__main__":
    unittest.main()
