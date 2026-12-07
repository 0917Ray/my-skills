#!/usr/bin/env python3
"""Regenerate all 10 README preview PNG/PDF figure pairs from deterministic illustrative data."""

from __future__ import annotations

import csv
import json
import math
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = Path(__file__).resolve().parent

COLOR_SYSTEM = EXAMPLES / "color_system"
TRAINING_CURVES = EXAMPLES / "training_curves"
BAR_CHARTS = EXAMPLES / "bar_charts"
SCIENTIFIC_FIGURES = EXAMPLES / "scientific_figures"

OKLCH_SCRIPT = ROOT / "skills/scientific-color-system/scripts/plot_oklch_palette.py"
TRAINING_SCRIPT = ROOT / "skills/plot-training-curves/scripts/plot_training_curves.py"
BAR_SCRIPT = ROOT / "skills/plot-bar-charts/scripts/plot_bar_charts.py"
SCALING_SCRIPT = ROOT / "skills/plot-scientific-figures/scripts/plot_scaling_curves.py"
CORRELATION_SCRIPT = ROOT / "skills/plot-scientific-figures/scripts/plot_correlation_matrix.py"
PARETO_SCRIPT = ROOT / "skills/plot-scientific-figures/scripts/plot_pareto_frontier.py"


def write_trainer_state(path: Path) -> None:
    """Write a deterministic 4000-step Hugging Face trainer_state.json."""
    rng = random.Random(20261207)
    total_steps = 4000
    warmup_steps = 320
    peak_lr = 2.0e-4
    min_lr = 2.0e-5

    log_history = []
    for step in range(20, total_steps + 1, 20):
        if step <= warmup_steps:
            lr = peak_lr * (step / warmup_steps)
        else:
            progress = (step - warmup_steps) / (total_steps - warmup_steps)
            lr = min_lr + 0.5 * (peak_lr - min_lr) * (1.0 + math.cos(math.pi * progress))

        t = step / total_steps
        base_train = 0.84 + 1.58 * math.exp(-4.6 * t) + 0.14 * math.exp(-18.0 * t)
        oscillation = 0.025 * math.sin(step / 95.0) + rng.gauss(
            0.0, 0.048 * (0.55 + 0.45 * (1.0 - t))
        )
        train_loss = round(max(0.72, base_train + oscillation), 6)
        log_history.append(
            {
                "step": step,
                "epoch": round(step / 1000.0, 4),
                "loss": train_loss,
                "learning_rate": float(f"{lr:.8e}"),
            }
        )

        if step == 100 or step % 250 == 0:
            base_val = 0.95 + 1.38 * math.exp(-4.1 * t) + 0.08 * math.exp(-14.0 * t)
            eval_loss = round(base_val + rng.gauss(0.0, 0.012), 6)
            log_history.append(
                {
                    "step": step,
                    "epoch": round(step / 1000.0, 4),
                    "eval_loss": eval_loss,
                }
            )

    payload = {
        "best_metric": 0.948,
        "global_step": total_steps,
        "max_steps": total_steps,
        "log_history": log_history,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_bar_tables(single_path: Path, grouped_path: Path) -> None:
    single_path.parent.mkdir(parents=True, exist_ok=True)
    with single_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["method", "accuracy", "std"])
        writer.writerows(
            [
                ("Vanilla SFT", "74.6", "0.75"),
                ("RFT", "77.2", "0.68"),
                ("SimPO", "79.5", "0.62"),
                ("DPO", "80.8", "0.55"),
                ("GRPO", "82.4", "0.49"),
                ("Ours", "86.3", "0.42"),
            ]
        )

    grouped_path.parent.mkdir(parents=True, exist_ok=True)
    with grouped_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["dataset", "method", "score", "std"])
        writer.writerows(
            [
                ("MMLU-Pro", "Base SFT", "63.8", "0.7"),
                ("MMLU-Pro", "DPO", "66.9", "0.6"),
                ("MMLU-Pro", "SimPO", "69.2", "0.6"),
                ("MMLU-Pro", "GRPO", "71.5", "0.5"),
                ("MMLU-Pro", "Ours", "75.4", "0.4"),
                ("GSM8K", "Base SFT", "75.2", "0.8"),
                ("GSM8K", "DPO", "78.6", "0.7"),
                ("GSM8K", "SimPO", "81.0", "0.6"),
                ("GSM8K", "GRPO", "84.1", "0.5"),
                ("GSM8K", "Ours", "88.2", "0.4"),
                ("MATH-500", "Base SFT", "51.8", "0.9"),
                ("MATH-500", "DPO", "55.4", "0.8"),
                ("MATH-500", "SimPO", "58.6", "0.7"),
                ("MATH-500", "GRPO", "62.3", "0.6"),
                ("MATH-500", "Ours", "67.4", "0.5"),
                ("HumanEval+", "Base SFT", "67.5", "0.8"),
                ("HumanEval+", "DPO", "71.2", "0.7"),
                ("HumanEval+", "SimPO", "74.6", "0.6"),
                ("HumanEval+", "GRPO", "81.4", "0.5"),
                ("HumanEval+", "Ours", "79.2", "0.5"),
            ]
        )


def write_scientific_tables(scaling_path: Path, corr_path: Path, pareto_path: Path) -> None:
    scaling_path.parent.mkdir(parents=True, exist_ok=True)
    tokens_b = [2, 4, 8, 12, 16, 24, 32, 48, 64]
    with scaling_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "tokens_b",
                "ours_mean",
                "ours_std",
                "grpo_mean",
                "grpo_std",
                "dpo_mean",
                "dpo_std",
                "ablation_mean",
                "ablation_std",
            ]
        )
        for tb in tokens_b:
            x = math.log2(tb)
            ours = 54.5 + 8.65 * (x - 1.0) - 0.52 * ((x - 1.0) ** 2)
            grpo = 52.0 + 7.80 * (x - 1.0) - 0.49 * ((x - 1.0) ** 2)
            dpo = 50.2 + 6.95 * (x - 1.0) - 0.45 * ((x - 1.0) ** 2)
            abl = 49.0 + 6.10 * (x - 1.0) - 0.42 * ((x - 1.0) ** 2)
            scale = 1.0 / math.sqrt(x)
            writer.writerow(
                [
                    tb,
                    f"{ours:.4f}",
                    f"{1.15 * scale:.4f}",
                    f"{grpo:.4f}",
                    f"{1.30 * scale:.4f}",
                    f"{dpo:.4f}",
                    f"{1.35 * scale:.4f}",
                    f"{abl:.4f}",
                    f"{1.45 * scale:.4f}",
                ]
            )

    labels = ["Embed", "Attn-Early", "MLP-Early", "Attn-Late", "MLP-Late", "Logit-Head"]
    matrix = [
        [1.00, 0.64, 0.38, -0.18, -0.42, -0.68],
        [0.64, 1.00, 0.72, 0.14, -0.29, -0.54],
        [0.38, 0.72, 1.00, 0.46, -0.08, -0.37],
        [-0.18, 0.14, 0.46, 1.00, 0.69, 0.41],
        [-0.42, -0.29, -0.08, 0.69, 1.00, 0.78],
        [-0.68, -0.54, -0.37, 0.41, 0.78, 1.00],
    ]
    with corr_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["module", *labels])
        for label, row in zip(labels, matrix):
            writer.writerow([label, *(f"{v:.2f}" for v in row)])

    with pareto_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["model", "family", "latency_ms", "score", "bubble_area"])
        writer.writerows(
            [
                ("Ours-Small", "Ours", "6.2", "78.4", "140"),
                ("Ours-Base", "Ours", "11.5", "84.2", "210"),
                ("Ours-Large", "Ours", "19.8", "87.6", "290"),
                ("GRPO-7B", "Strong Baseline", "13.8", "80.9", "195"),
                ("GRPO-14B", "Strong Baseline", "25.4", "84.5", "275"),
                ("DPO-7B", "Standard Alignment", "12.9", "77.8", "190"),
                ("DPO-14B", "Standard Alignment", "24.2", "81.6", "265"),
                ("SFT-7B", "Base SFT", "12.2", "73.5", "185"),
                ("SFT-14B", "Base SFT", "23.5", "77.4", "260"),
                ("SFT-32B", "Base SFT", "41.0", "81.2", "360"),
            ]
        )


def copy_bundle_images(bundle_root: Path, target_root: Path) -> None:
    for fmt in ("png", "pdf"):
        src_dir = bundle_root / fmt
        if not src_dir.exists():
            continue
        dst_dir = target_root / fmt
        dst_dir.mkdir(parents=True, exist_ok=True)
        for path in sorted(src_dir.glob(f"*.{fmt}")):
            shutil.copyfile(path, dst_dir / path.name)
            print(f"[EXAMPLE] {dst_dir / path.name}")


def main() -> None:
    for folder in (COLOR_SYSTEM, TRAINING_CURVES, BAR_CHARTS, SCIENTIFIC_FIGURES):
        folder.mkdir(parents=True, exist_ok=True)

    trainer_json = TRAINING_CURVES / "sample_llm_trainer_state.json"
    single_csv = BAR_CHARTS / "sample_bar_single.csv"
    grouped_csv = BAR_CHARTS / "sample_bar_grouped.csv"
    scaling_csv = SCIENTIFIC_FIGURES / "sample_scaling_curves.csv"
    corr_csv = SCIENTIFIC_FIGURES / "sample_correlation_matrix.csv"
    pareto_csv = SCIENTIFIC_FIGURES / "sample_pareto_frontier.csv"

    write_trainer_state(trainer_json)
    write_bar_tables(single_csv, grouped_csv)
    write_scientific_tables(scaling_csv, corr_csv, pareto_csv)

    with tempfile.TemporaryDirectory(prefix="my-skills-plot-examples-") as scratch:
        work = Path(scratch)

        # Configure explicit series labels for scaling curves & axis limits for Pareto frontier
        scaling_cfg = work / "scaling_cfg.json"
        scaling_cfg.write_text(
            json.dumps(
                {
                    "series": [
                        {
                            "name": "Ours (Luojia-CityU)",
                            "mean_col": "ours_mean",
                            "std_col": "ours_std",
                            "color": "#971B49",
                            "band_color": "#CC95A1",
                            "marker": "o",
                            "zorder": 5,
                        },
                        {
                            "name": "GRPO Baseline",
                            "mean_col": "grpo_mean",
                            "std_col": "grpo_std",
                            "color": "#004E51",
                            "band_color": "#7FB1B1",
                            "marker": "o",
                            "zorder": 4,
                        },
                        {
                            "name": "DPO Baseline",
                            "mean_col": "dpo_mean",
                            "std_col": "dpo_std",
                            "color": "#4C79A2",
                            "band_color": "#8BAAC7",
                            "marker": "o",
                            "zorder": 3,
                        },
                        {
                            "name": "w/o Gate (Ablation)",
                            "mean_col": "ablation_mean",
                            "std_col": "ablation_std",
                            "color": "#BE8747",
                            "band_color": "#DEC09B",
                            "marker": "o",
                            "zorder": 2,
                        },
                    ]
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        pareto_cfg = work / "pareto_cfg.json"
        pareto_cfg.write_text(
            json.dumps({"axis": {"xlim": [1.5, 46.5], "ylim": [71.5, 90.2]}}, indent=2),
            encoding="utf-8",
        )

        training_cfg = work / "training_cfg.json"
        training_cfg.write_text(
            json.dumps(
                {"axis": {"xlabel": "Training Step", "x_integer": True}, "legend": {"loc": "upper right"}},
                indent=2,
            ),
            encoding="utf-8",
        )

        jobs: list[tuple[Path, Path, list[str]]] = [
            (
                work / "b_oklch",
                COLOR_SYSTEM,
                [
                    sys.executable,
                    str(OKLCH_SCRIPT),
                    "--preset",
                    "luojia-cityu",
                    "--lang",
                    "zh",
                    "--bundle-dir",
                    str(work / "b_oklch"),
                    "--output",
                    "sample_oklch_palette_map.png",
                    "--pdf",
                ],
            ),
            (
                work / "b_training",
                TRAINING_CURVES,
                [
                    sys.executable,
                    str(TRAINING_SCRIPT),
                    str(trainer_json),
                    "--config",
                    str(training_cfg),
                    "--mode",
                    "all-separate",
                    "--smooth",
                    "25",
                    "--bundle-dir",
                    str(work / "b_training"),
                    "--output",
                    "sample_llm_training_curves.png",
                    "--pdf",
                ],
            ),
            (
                work / "b_single_bar",
                BAR_CHARTS,
                [
                    sys.executable,
                    str(BAR_SCRIPT),
                    str(single_csv),
                    "--mode",
                    "single",
                    "--label-column",
                    "method",
                    "--value-column",
                    "accuracy",
                    "--error-column",
                    "std",
                    "--highlight-label",
                    "Ours",
                    "--title",
                    "Reasoning Benchmark Comparison (Mean ± 1 SD)",
                    "--xlabel",
                    "Alignment Method",
                    "--ylabel",
                    "Accuracy (%)",
                    "--bundle-dir",
                    str(work / "b_single_bar"),
                    "--output",
                    "sample_bar_single.png",
                    "--pdf",
                ],
            ),
            (
                work / "b_grouped_bar",
                BAR_CHARTS,
                [
                    sys.executable,
                    str(BAR_SCRIPT),
                    str(grouped_csv),
                    "--mode",
                    "grouped",
                    "--group-column",
                    "dataset",
                    "--series-column",
                    "method",
                    "--value-column",
                    "score",
                    "--error-column",
                    "std",
                    "--xlabel",
                    "Evaluation Suite",
                    "--ylabel",
                    "Score (%)",
                    "--bundle-dir",
                    str(work / "b_grouped_bar"),
                    "--output",
                    "sample_bar_grouped.png",
                    "--pdf",
                ],
            ),
            (
                work / "b_scaling",
                SCIENTIFIC_FIGURES,
                [
                    sys.executable,
                    str(SCALING_SCRIPT),
                    str(scaling_csv),
                    "--config",
                    str(scaling_cfg),
                    "--x-column",
                    "tokens_b",
                    "--xscale",
                    "log2",
                    "--bundle-dir",
                    str(work / "b_scaling"),
                    "--output",
                    "sample_scaling_curves.png",
                    "--pdf",
                ],
            ),
            (
                work / "b_corr",
                SCIENTIFIC_FIGURES,
                [
                    sys.executable,
                    str(CORRELATION_SCRIPT),
                    str(corr_csv),
                    "--bundle-dir",
                    str(work / "b_corr"),
                    "--output",
                    "sample_correlation_matrix.png",
                    "--pdf",
                ],
            ),
            (
                work / "b_pareto",
                SCIENTIFIC_FIGURES,
                [
                    sys.executable,
                    str(PARETO_SCRIPT),
                    str(pareto_csv),
                    "--config",
                    str(pareto_cfg),
                    "--bundle-dir",
                    str(work / "b_pareto"),
                    "--output",
                    "sample_pareto_frontier.png",
                    "--pdf",
                ],
            ),
        ]

        for bundle_dir, target_dir, cmd in jobs:
            subprocess.run(cmd, check=True)
            copy_bundle_images(bundle_dir, target_dir)

        # Also copy the canonical OKLCH swatch CSV into color_system/ as sample input reference
        shutil.copyfile(
            work / "b_oklch" / "sample_oklch_palette_map_data.csv",
            COLOR_SYSTEM / "sample_oklch_swatches.csv",
        )


if __name__ == "__main__":
    main()
