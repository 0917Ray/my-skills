---
name: plot-bar-charts
description: Create polished, configurable Matplotlib bar charts and plotting-code templates for scientific comparisons. Use when the agent needs to write or run code for single bar charts, highlighted-method bar charts, grouped bar charts, bar charts with error bars, optimal five-pointed star markers, value labels, gridline-knockout soft-glaze fills, or configurable bar-plot templates from CSV, TSV, JSON, or inline tabular data.
---

# Plot Bar Charts

## Overview

Use this skill to turn tabular comparison data into clean, publication-ready bar charts in the **Luojia Indigo-Green (`#004E51`) × CityU Burgundy (`#971B49`)** house style and to guide agents writing reusable bar-plot code. Prefer the bundled script for standard single or grouped bar charts, then patch or extend it only when the user's data format or layout requires custom handling.

## Workflow

1. Inspect the user's table columns, category labels, series labels, values, and error columns before plotting.
2. When writing or modifying plotting code, expose a config interface for the actual style controls. Read `references/config-interface.md` for the bundled interface and the reproducible-data contract.
3. Use `scripts/plot_bar_charts.py` when the data is CSV, TSV, JSON, or a simple rectangular table.
4. Choose the chart mode (strictly follow these two rules — never introduce any other bar-chart palette):
   - `single` for one value per category: **always** uses the locked two-color focal highlight scheme — soft celadon-gray `#9BBEC0` (`#CBDDDE` after `0.52` white-knockout glaze) for baselines and CityU Burgundy `#971B49` (`#C988A0` after `0.52` white-knockout glaze) for the focal bar, with `1.95 pt` `#182024` borders. When `--highlight-label` is omitted, it automatically highlights `Ours` (case-insensitive) if present, otherwise the optimal bar. Never apply a multi-color categorical palette across bars in a single-series bar chart.
   - `grouped` for multiple series per category: uses the ordered 5-color contrast sequence (`#7FB1B1 -> #4C79A2 -> #CC95A1 -> #004E51 -> #971B49`) with the same `0.52` white-knockout glaze and `1.70 pt` `#182024` borders.
5. If analysis code computes plotted values, save a separate full-precision chart-ready CSV (including error magnitudes) before plotting. Keep the source reference and error-bar meaning; never embed those numbers only in plotting calls. Deliver a standalone plot script and editable YAML/JSON config with the data at the bundle root; put PNG in `png/` and transparent vector PDF in `pdf/` for publication use. Changing the config must redraw from saved data without rerunning the analysis. The bundled script generates these companion files automatically.
6. Reject ambiguous duplicate categories, incomplete grouped combinations, and invalid values rather than silently aggregating. Visually verify labels, error bars, optimal crown stars (`★`), and legend placement.

## Script Usage

Run from the skill directory or pass an absolute path to the script:

```bash
python scripts/plot_bar_charts.py single.csv --mode single --label-column method --value-column accuracy --error-column std --highlight-label Ours --output single_bar.png --pdf
python scripts/plot_bar_charts.py grouped.csv --mode grouped --group-column dataset --series-column method --value-column score --error-column std --output grouped_bar.png --pdf
python scripts/plot_bar_charts.py grouped.json --mode grouped --group-column dataset --series-column method --value-column score --no-best-star --output comparison.png
```

Use `--bundle-dir runs/<execution>/plots` to choose the bundle root and `--output <figure>.png` for its basename. Without `--bundle-dir`, the parent of `--output` is the bundle root; a trailing `png/` or `pdf/` parent is treated as the format folder. PNGs go in `png/`, optional PDFs in `pdf/`, and data/config/code remain at the root. Saved bundle paths are config-relative so the entire bundle can be moved and redrawn.

Use the project's named Conda environment with `matplotlib` and `numpy`; YAML input additionally needs `PyYAML`. Do not install project dependencies into `base` or system Python.

## Input Conventions

For `single` mode, provide one row per bar:

```csv
method,accuracy,std
Vanilla SFT,74.6,0.75
GRPO,82.4,0.49
Ours,86.3,0.42
```

For `grouped` mode, provide one row per group/series pair:

```csv
dataset,method,score,std
MMLU-Pro,Base SFT,63.8,0.7
MMLU-Pro,DPO,66.9,0.6
MMLU-Pro,SimPO,69.2,0.6
MMLU-Pro,GRPO,71.5,0.5
MMLU-Pro,Ours,75.4,0.4
```

## Plotting Standards

Use the bundled visual style unless the user requests a different house style:

- **Pareto-Matched Soft Glaze + Gridline Knockout (`face_alpha: 0.52`, `knockout_white: true`)**:
  - Blend `52%` bar color with `48%` pure white into an opaque fill so background dashed gridlines never bleed through bar interiors (eliminating muddy/grayish tinting), while keeping the outer figure canvas 100% transparent in exported PDFs (`transparent: true`).
- **Locked Single-Bar Two-Color Highlight & 5-Series Grouped Palette (No Other Bar Palettes Allowed)**:
  - `single` mode (`bars.color_mode` is locked to `"highlight"`): **exclusively** colors non-focal baseline bars in `#9BBEC0` (`bar_gray_face`, rendered as `#CBDDDE` with `0.52` white-knockout glaze) and the focal bar in **CityU Burgundy `#971B49`** (rendered as `#C988A0` with `0.52` white-knockout glaze). If `--highlight-label` is omitted, `Ours` (case-insensitive) is highlighted automatically when present; otherwise the optimal bar (`max`, or `min` when `best_star.higher_is_better: false`) is highlighted. Never assign rainbow or multi-series categorical colors to individual bars in a single-series bar chart—even when writing custom Matplotlib code.
  - `grouped` mode (`bars.palette`, used only in `grouped` mode): `["#7FB1B1", "#4C79A2", "#CC95A1", "#004E51", "#971B49"]` (Celadon Mist -> Harbour Slate -> Rosewater Mist -> Luojia Deep Green -> CityU Deep Burgundy), with `group_bar_scale: 0.80` leaving crisp white air gaps between adjacent bars.
- **Bold Dark Mineral-Ink Borders (`#182024`) & `2.5 pt` Frame**:
  - Bar outlines default to `edge_color: "#182024"`, `edge_alpha: 0.98`, with `edge_width: 1.95 pt` (`single`) and `grouped_edge_width: 1.70 pt` (`grouped`), paired with a closed `2.5 pt` 4-side `#222B2F` axes frame and inward ticks.
- **Five-Pointed Crown Star (`best_star`) & `"Best result"` Legend**:
  - Enabled by default (`--no-best-star` or `best_star.enabled: false` disables it). Marks the best bar (or best bar per benchmark group) with a compact straight-edged miter five-pointed star (`inner_ratio: 0.50`, `size: 9.0 pt` single / `grouped_size: 8.5 pt`, `#0C1012` `1.15 pt` black border, deep `#971B49` or `#004E51` fill matching the winning bar family) and appends a `"Best result"` legend entry (automatically rendering a split half-`#004E51` / half-`#971B49` dual-color star when both green and burgundy methods win across groups).
- **Clean Grid & Automatic Headroom**:
  - Major dashed y-grid only (`minor_alpha: 0.0`) so multi-benchmark charts stay airy and uncluttered; `reserve_space_for_labels` automatically expands `ylim` so value labels and crown stars never clip against the top `2.5 pt` spine.

## Config Interface

Any custom plotting code produced under this skill must accept an external config and a data-file path; prefer YAML for new project configs and preserve established JSON interfaces, with paths relative to the config for portable replotting. Keep the chart-ready data separate from code, and keep user-visible style choices in config.

Read `references/config-interface.md` before writing or substantially modifying plotting code. Implement only relevant controls, and ensure documented controls actually work; do not imply that the bundled script supports an option it does not implement.
