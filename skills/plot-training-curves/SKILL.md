---
name: plot-training-curves
description: Create polished, configurable Matplotlib line plots and plotting-code templates for LLM and machine-learning training logs. Use when the agent needs to write or run code for training loss, validation/eval loss, learning-rate schedules, train-vs-validation loss comparisons, or separate loss/LR figures from CSV, JSONL, JSON, Hugging Face trainer_state.json, W&B exports, or similar experiment logs.
---

# Plot Training Curves

## Overview

Use this skill to turn experiment logs into clean, publication-ready training curves in the **Luojia Indigo-Green (`#004E51`) × CityU Burgundy (`#971B49`)** house style and to guide agents writing reusable plotting code. Prefer the bundled script for repeatability, then patch or extend it only when the user's log format requires custom handling.

## Workflow

1. Inspect the user's log file headers or JSON keys before plotting.
2. When writing or modifying plotting code, read `references/config-interface.md` for the supported controls and reproducible-data contract.
3. Use `scripts/plot_training_curves.py` when the data is CSV, TSV, JSONL, JSON, or Hugging Face `trainer_state.json`.
4. Choose the smallest chart mode that answers the request:
   - `all-separate` for the standard four independent figures: `(a) Training Loss`, `(b) Validation Loss`, `(c) Training vs. Validation Loss`, and `(d) Learning Rate Schedule`.
   - `training-loss` for `(a)` training loss only.
   - `validation-loss` for `(b)` validation/eval loss only.
   - `train-vs-val` for `(c)` comparing training and validation loss.
   - `lr-schedule` for `(d)` learning-rate schedule only.
   - `loss-and-lr-panels` only when the user explicitly asks for a combined panel figure.
5. When analysis code computes the plotted values, persist unsmoothed, full-precision chart-ready values to a separate CSV before drawing; keep sparse evaluation points sparse and retain the original log reference. Deliver the standalone script, editable YAML/JSON config, and CSV at the bundle root, PNG in `png/`, and transparent vector PDF in `pdf/` for publication use. Changing smoothing or style must redraw from the CSV without restarting training or rerunning analysis. The bundled script generates these companion files automatically from an existing log.
6. Treat missing keys, JSON null, and empty metric cells as absent observations; reject malformed/nonfinite measurements. Require strictly increasing x within each metric: reject duplicate or decreasing steps rather than sorting or merging restarted runs. Never silently substitute a record index for missing steps or infer absent metrics. Visually verify the rendered chart and distinguish a smoothed trend from measured values.

## Script Usage

Run from the skill directory or pass an absolute path to the script:

```bash
python scripts/plot_training_curves.py trainer_state.json --mode all-separate --smooth 25 --output training_curves.png --pdf
python scripts/plot_training_curves.py trainer_state.json --mode train-vs-val --smooth 25 --output loss_curve.png --pdf
python scripts/plot_training_curves.py metrics.csv --mode lr-schedule --output lr_schedule.png --pdf
```

Use `--spine-width 2.5` to set the frame thickness explicitly; the default is `2.5 pt`.

In `all-separate` mode, `--output training_curves.png` is treated as a prefix and creates:

- `png/training_curves_a_train_loss.png` (and `pdf/training_curves_a_train_loss.pdf` with `--pdf`)
- `png/training_curves_b_val_loss.png` (and `pdf/training_curves_b_val_loss.pdf`)
- `png/training_curves_c_train_vs_val_loss.png` (and `pdf/training_curves_c_train_vs_val_loss.pdf`)
- `png/training_curves_d_lr_schedule.png` (and `pdf/training_curves_d_lr_schedule.pdf`)

Use `--bundle-dir runs/<execution>/plots` to choose the bundle root and `--output <figure>.png` for its basename. Without `--bundle-dir`, the parent of `--output` is the bundle root; a trailing `png/` or `pdf/` parent is treated as the format folder. PNGs go in `png/`, optional PDFs in `pdf/`, and data/config/code remain at the root. Saved bundle paths are config-relative so the entire bundle can be moved and redrawn.

Use the project's named Conda environment with `matplotlib` and `numpy`; YAML input additionally needs `PyYAML`. Do not install project dependencies into `base` or system Python.

To redraw, run `python <bundle>/training_curves_plot.py --config <bundle>/training_curves_config.json` from any working directory; edit `plot.smooth`, colors, or axes in the config. The original log is not needed.

The script auto-detects common columns and keys:

- x-axis: `step`, `global_step`, or `epoch`; an index requires explicit `--x index`.
- training loss: `loss`, `train_loss`, `training_loss`, `train/loss`.
- validation loss: `eval_loss`, `validation_loss`, `val_loss`, `eval/loss`.
- learning rate: `learning_rate`, `lr`, `train/learning_rate`.

Use `--x step` or `--x epoch` when the automatic x-axis choice is not what the user wants.

## Plotting Standards

Use the bundled visual style unless the user requests a different house style:

- **Semantic Luojia × CityU Palette**:
  - Training loss: **Luojia Deep Green `#004E51`** (`linewidth: 2.2`, `line_alpha: 0.95`), with raw unsmoothed observations traced faintly in **Celadon Mist `#7FB1B1`** (`alpha: 0.42`, `linewidth: 0.95`) when `smooth > 1`.
  - Validation/eval loss: **CityU Deep Burgundy `#971B49`** (`linewidth: 2.15`, `line_alpha: 0.95`).
  - Learning-rate schedule: **Harbour Slate Blue `#4C79A2`** at **`100%` full opacity (`line_alpha: 1.0`, `linewidth: 2.35`)** so warmup + cosine decay curves look crisp and never washed out.
- **Uniform Soft-Core Non-Piercing Small Circles (`marker: "o"`, `marker_knockout: true`)**:
  - All four subfigures (`(a)`–`(d)`) use small circular markers (`5.8–6.0 pt`) whose interiors blend `30%` series color over pure white (`marker_face_alpha: 0.30`, `marker_knockout: true` -> opaque `1.0`-alpha soft tint) framed by `1.65 pt` series-colored rings (`marker_edge_color`). This prevents curve strokes and gridlines from bisecting marker interiors ("线条不穿心"), matching `(b) Validation Loss` across all subfigures. Do not revert to square (`s`), triangle (`^`), or diamond (`D`) markers unless explicitly requested.
- **Staggered Non-Colliding Markers & Spine Clearance**:
  - In `(c) Training vs. Validation Loss`, training-curve circles automatically stagger away from validation step coordinates so green and burgundy circles never collide, and horizontal padding (`x_margin = 0.022`) keeps endpoint circles clear of the `2.5 pt` vertical spines.
- **Closed `2.5 pt` Mineral-Ink Frame (`#283236`)**:
  - All four spines visible, inward major/minor ticks on all four sides, subtle `#DCE3E5` dashed grid (`0.75 pt`), transparent outer background (`transparent: true`), 300 DPI PNG, and Type-42 TrueType vector PDF fonts.
- Avoid dual y-axes and combined panels by default. Prefer `all-separate` for full training summaries unless the user explicitly asks for a combined panel figure.

## Config Interface

Any custom plotting code produced under this skill must read an external config and chart-ready data file; prefer YAML for new project configs and preserve established JSON interfaces, with paths relative to the config, and keep user-visible plotting choices in config.

Read `references/config-interface.md` before writing or substantially modifying plotting code. Expose the controls relevant to the requested chart and avoid promising unsupported controls in the bundled script.

## Log Handling Notes

Hugging Face `trainer_state.json` usually stores useful entries under `log_history`; use the script directly on that file.

W&B CSV exports often use slash-separated names such as `train/loss` and `eval/loss`; the script normalizes common separators during key detection.

When automatic key detection fails, inspect the headers and use `--x` or `data.*_key` to name actual columns; choose `--x index` only if record index has the intended experimental meaning.
