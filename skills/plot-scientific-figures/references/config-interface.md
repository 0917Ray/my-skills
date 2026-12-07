# Scientific-figure configuration and reproducible bundle contract

## Shared bundle layout and validation rules

All three scripts in `skills/plot-scientific-figures/scripts/` enforce the same portable bundle contract and strict pre-load config validation:

```text
plots/
├── <stem>_data.csv
├── <stem>_config.json
├── <stem>_plot.py
├── png/<stem>.png
└── pdf/<stem>.pdf
```

- Precedence: `DEFAULT_CONFIG` < `--config` (YAML or JSON) < explicit CLI flags.
- Unknown config fields (including nested typos), invalid types (booleans passed for numbers, string `"false"` for booleans), nonfinite values, out-of-range alphas/sizes, or inverted limits fail **before** loading data, reporting the exact dotted field path.
- Redrawing via `python <bundle>/<stem>_plot.py --config <bundle>/<stem>_config.json` reads `<stem>_data.csv` relative to the config, preserves `<stem>_data.csv` byte-for-byte without touching its `mtime`, and requires no original source file.
- Passing CLI overrides alongside `--config <bundle>/<stem>_config.json` preserves `<stem>_config.json` unchanged and writes effective settings to `<stem>_render_config.json`.
- Raw input files named `<stem>_data.csv` in the bundle root with non-canonical column names are rejected before overwriting.

---

## 1. `plot_scaling_curves.py` configuration

Supports **wide tables** (`x_column` + `<prefix>_mean` / `<prefix>_std` columns, or explicit `series` entries) and **tidy tables** (`x_column`, `series_column`, `mean_column`, optional `std_column`). Saved bundles normalize to wide `x,<slug>_mean,<slug>_std`.

```yaml
data:
  input: scaling_curves_data.csv
  x_column: tokens_b
  uncertainty: "1 standard deviation across 5 random seeds"
figure:
  figsize: [7.2, 4.6]
  dpi: 300
  spine_width: 2.5
  transparent: true
series:
  - name: "Ours (Luojia-CityU)"
    mean_col: ours_mean
    std_col: ours_std
    color: "#971B49"
    band_color: "#CC95A1"
    marker: "o"
    zorder: 5
  - name: "GRPO Baseline"
    mean_col: grpo_mean
    std_col: grpo_std
    color: "#004E51"
    band_color: "#7FB1B1"
    marker: "o"
    zorder: 4
style:
  linewidth: 2.1
  line_alpha: 0.80
  band_alpha: 0.19
  marker: "o"
  marker_size: 5.8
  marker_face_alpha: 0.32
  marker_knockout: true
  marker_edge_alpha: 0.96
  marker_edge_width: 1.65
axis:
  xscale: "log2"          # "log2" | "log10" | "linear"
  xticks_at_data: true
text:
  title: "Compute Scaling & Uncertainty Bands (Mean ± 1 SD)"
  xlabel: "Training Tokens (Billions)"
  ylabel: "Composite Pass@1 (%)"
output:
  filename: "scaling_curves.png"
  pdf: true
```

---

## 2. `plot_correlation_matrix.py` configuration

Supports **2D matrix CSV/TSV** (first column = row labels, remaining headers = column labels), **JSON `{row_labels, col_labels, matrix}`**, or **tidy tables** (`row_column`, `col_column`, `value_column`). Saved bundles normalize to a 2D CSV with first header `row_label`.

```yaml
data:
  input: layer_correlation_data.csv
figure:
  figsize: [6.6, 5.4]
  dpi: 300
  spine_width: 2.5
  transparent: true
colormap:
  neg_extreme: "#004E51"
  neg_mid: "#02797C"
  neg_light: "#7FB1B1"
  neutral: "#F7F9F9"
  pos_light: "#CC95A1"
  pos_mid: "#AC2B5B"
  pos_extreme: "#971B49"
  glaze_strength: 0.54
  vmin: -1.0
  vmax: 1.0
cells:
  tile_size: 0.82
  rounding_size: 0.12
  pad: 0.02
  edge_color: "#1E272B"
  edge_width: 1.60
  show_values: true
  value_format: "{:.2f}"
  fontsize: 10.0
  text_color: "#161E22"
  fontweight: "bold"
axis:
  x_tick_rotation: 26
  colorbar: true
text:
  title: "Cross-Module Residual Drift Correlation"
  cbar_label: "Pearson Correlation (r)"
output:
  filename: "correlation_matrix.png"
  pdf: true
```

---

## 3. `plot_pareto_frontier.py` configuration

Accepts CSV/TSV/JSON/JSONL with `label_column`, `family_column`, `x_column`, `y_column`, and optional `size_column`. Saved bundles normalize to `point_label,family,x,y,bubble_area`.

```yaml
data:
  input: pareto_front_data.csv
  label_column: model
  family_column: family
  x_column: latency_ms
  y_column: score
  size_column: bubble_area
  frontier_family: Ours
figure:
  figsize: [7.0, 4.6]
  dpi: 300
  spine_width: 2.5
  transparent: true
families:
  Ours:
    face: "#971B49"
    edge: "#283236"
    line: "#971B49"
    marker: "o"
    frontier: true
  Strong Baseline:
    face: "#004E51"
    edge: "#283236"
    marker: "s"
    frontier: false
scatter:
  face_alpha: 0.52
  knockout_white: true
  edge_alpha: 0.95
  edge_width: 1.55
  area_scale: 0.52
  frontier_line_alpha: 0.78
  frontier_linewidth: 2.1
annotations:
  enabled: true
  fontsize: 9.0
  offsets:
    Ours-Small: [0.85, -0.55]
    Ours-Base: [-4.6, 0.55]
    Ours-Large: [0.85, 0.35]
text:
  title: "Accuracy-Latency Pareto Frontier"
  xlabel: "Decoding Latency (ms / token, lower is better)"
  ylabel: "Average Benchmark Score (%)"
output:
  filename: "pareto_frontier.png"
  pdf: true
```
