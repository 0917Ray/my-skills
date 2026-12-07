---
name: plot-scientific-figures
description: Create polished, reproducible Matplotlib scientific figures for multi-method compute scaling curves with symmetric uncertainty bands, rounded-porcelain-tile diverging correlation matrices, and non-piercing accuracy-latency Pareto frontier bubble scatter charts. Use when the agent needs to plot scaling laws, ablation/confidence-band curves, layer/module correlation heatmaps, or efficiency-vs-accuracy trade-off frontiers from CSV, TSV, JSON, or JSONL data.
---

# Plot Scientific Figures

## Overview

Use this skill to produce publication-ready advanced scientific figures in the unified **Luojia Indigo-Green (`#004E51`) × CityU Burgundy (`#971B49`)** house style, with portable replot bundles (`<stem>_data.csv`, `<stem>_config.json`, `<stem>_plot.py`, `png/<stem>.png`, and transparent vector `pdf/<stem>.pdf`).

Three specialized, config-validated scripts cover the three canonical figure archetypes:

1. **Compute Scaling Curves & Symmetric Uncertainty Bands** (`scripts/plot_scaling_curves.py`)
2. **Rounded-Porcelain-Tile Diverging Correlation Matrix** (`scripts/plot_correlation_matrix.py`)
3. **Accuracy-Latency Pareto Frontier Bubble Scatter** (`scripts/plot_pareto_frontier.py`)

## Workflow

1. Inspect the user's input columns or matrix shape before selecting a script.
2. Read `references/config-interface.md` before writing or modifying custom plotting configs or extending any script.
3. Choose the matching bundled script:
   - `scripts/plot_scaling_curves.py` for multi-method compute/token/parameter scaling curves with `±1 SD` (or SE/CI) shaded bands on log2, log10, or linear x-axes.
   - `scripts/plot_correlation_matrix.py` for square or rectangular correlation/similarity matrices rendered as full $N \times N$ rounded porcelain tiles with bold dark borders and uniform bold cell numbers.
   - `scripts/plot_pareto_frontier.py` for latency/FLOPs/memory vs. accuracy/score scatter comparisons with bubble sizing and a connected Pareto frontier.
4. Export full-precision chart-ready data to `<stem>_data.csv` alongside `<stem>_config.json` and `<stem>_plot.py` at the bundle root, with raster previews in `png/` and transparent Type-42 vector figures in `pdf/`. All three bundled scripts create this portable bundle automatically.
5. Visually inspect the rendered PNG/PDF to verify zero label overlaps, non-piercing markers/lines, and clear uncertainty descriptions.

## Script Usage

```bash
# 1. Multi-method compute scaling curves with symmetric ±1 SD bands
python scripts/plot_scaling_curves.py scaling.csv --x-column tokens_b --xscale log2 --output scaling_curves.png --pdf

# 2. Full N×N rounded-porcelain-tile diverging correlation matrix
python scripts/plot_correlation_matrix.py correlation.csv --vmin -1.0 --vmax 1.0 --output correlation_matrix.png --pdf

# 3. Accuracy-latency Pareto frontier bubble scatter
python scripts/plot_pareto_frontier.py pareto.csv --label-column model --family-column family --x-column latency_ms --y-column score --size-column bubble_area --frontier-family Ours --output pareto_frontier.png --pdf
```

Use `--bundle-dir runs/<execution>/plots` to choose the bundle root and `--output <figure>.png` for its basename. Run with a Python/Conda environment containing `matplotlib` and `numpy` (`PyYAML` optional for `.yaml` configs). Redraw from any working directory without the original source file via:

```bash
python <bundle>/<stem>_plot.py --config <bundle>/<stem>_config.json
```

## Visual & Aesthetic Standards

Unless the user explicitly requests another style, preserve these calibrated defaults:

- **Closed `2.5 pt` Mineral-Ink Frame (`#283236` / `#1E272B`)**: All four spines visible, inward major (`4.2 pt`) and minor (`2.2 pt`) ticks on all four sides, dashed major grid (`#DCE3E5`, `0.75 pt`, alpha `0.80`), and transparent outer canvas (`transparent: true`, Type 42 PDF fonts).
- **Scaling Curves (`plot_scaling_curves.py`)**:
  - Pair deep primary strokes with equal-lightness (`L = 0.73`) mist uncertainty bands at `band_alpha = 0.19`:
    1. `Ours`: `#971B49` line + `#CC95A1` band
    2. `Strong Baseline`: `#004E51` line + `#7FB1B1` band
    3. `3rd Series`: `#4C79A2` line + `#8BAAC7` band
    4. `4th Series (Ablation)`: `#BE8747` line + `#DEC09B` band
    5. `5th Series`: `#80587E` line + `#BEA3BD` band
  - Uniform soft-core non-piercing circle markers (`marker: "o"`, `marker_size: 5.8`, `marker_face_alpha: 0.32` blended on white via `marker_knockout: true`, `marker_edge_width: 1.65`) so curve strokes never bisect marker interiors ("线条不穿心").
- **Correlation Matrix (`plot_correlation_matrix.py`)**:
  - Full $N \times N$ rounded porcelain tiles (`FancyBboxPatch`, `tile_size: 0.82`, `rounding_size: 0.12`, `pad: 0.02`) with bold `1.60 pt` `#1E272B` tile borders.
  - White-glazed (`glaze_strength: 0.54`) diverging colormap from `#004E51 -> #02797C -> #7FB1B1 -> #F7F9F9 -> #CC95A1 -> #AC2B5B -> #971B49` so dark text stays uniformly legible across `[-1, 1]`.
  - **Uniform bold numbers** (`fontweight: "bold"`, `#161E22`, `10.0 pt`) across every tile—never mix thin and bold weights inside the matrix.
- **Pareto Frontier (`plot_pareto_frontier.py`)**:
  - Soft white-knockout bubble fills (`face_alpha: 0.52`, `knockout_white: true`) with crisp `1.55 pt` `#283236` borders.
  - Draw the `#971B49` frontier polyline (`linewidth: 2.1`, `alpha: 0.78`) beneath the opaque-core frontier bubbles (`zorder: 3` line vs. `zorder: 4` markers) so **the red frontier line never pierces through bubble centers** ("线条不穿心、网格不透灰").
  - Distinct family markers (`Ours`: `o` `#971B49`, `Strong Baseline`: `s` `#004E51`, `Standard Alignment`: `D` `#4C79A2`, `Base SFT`: `^` `#7FB1B1`) and bold `#971B49` annotations on frontier models.
