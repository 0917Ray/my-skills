# Bar-chart configuration and reproducible data

## Config format and validation

Prefer YAML for new project configs; the bundled reader accepts YAML/YML with PyYAML and JSON without it. Both formats use the same keys and validation. The bundled effective snapshot remains `<stem>_config.json` for backward compatibility and dependency-light redraw; existing JSON configs remain valid. Custom code should preserve an established consumer format rather than requiring a format migration.

Precedence is defaults < config < explicitly supplied CLI flags; omitted flags preserve config values. Unknown fields (including nested typos), malformed sections, invalid types, nonfinite numbers, out-of-range alpha/size/width settings, invalid modes, and conflicting axis limits fail before data loading/rendering, with the field path in the error. Booleans are not numbers, and strings such as `"false"` are not booleans. All supported fields are declared in `DEFAULT_CONFIG`; do not add undocumented keys expecting them to be ignored.

## Bundle layout and path rules

`--bundle-dir plots --output comparison.png --pdf` creates:

```text
plots/
├── comparison_data.csv
├── comparison_config.json
├── comparison_plot.py
├── png/comparison.png
└── pdf/comparison.pdf
```

Create only image-format folders actually exported.

- CLI positional input, `--output`, and `--bundle-dir` are relative to the shell directory. Config-specified `data.input`, `output.filename`, and `output.bundle_dir` are relative to the config directory. `data.source` is provenance only and is not read for redraw.
- An explicit `--bundle-dir` chooses the destination and `--output` supplies the basename. Without it, explicit `--output` chooses its own parent directory, overriding a saved `output.bundle_dir`. Otherwise use config `output.bundle_dir`, falling back to the parent of config `output.filename`. A trailing `png/` or `pdf/` in an inferred output parent denotes the format folder and is removed when choosing the bundle root.
- `--output` / `output.filename` accepts a PNG filename or extensionless stem; use `--pdf` / `output.pdf: true` for the matching PDF. Existing flat JSON configs still load, but new exports use the classified layout.
- If the normal snapshot path equals the supplied config path, preserve that input file and write the effective settings to `<stem>_render_config.json`. Temporary CLI overrides therefore do not rewrite the input config.
- Saved snapshots use `output.bundle_dir: "."`, the image basename, and a relative chart-data path. Run `python <bundle>/comparison_plot.py --config <bundle>/comparison_config.json` from any working directory, or move the entire bundle first. Data/config/code stay outside the image-format folders.
- Restyling reads saved chart-ready values, preserves their bytes, and does not require the source log, dataset, model, or analysis pipeline. Keep the complete bundle together.

When writing custom analysis or plotting code, keep expensive computations outside the plot script. Export the exact chart-ready numeric values and uncertainties (not rounded display labels) in a standalone CSV before plotting. The plot script should read only that CSV and a persisted YAML/JSON config; it must run without importing the analysis program or depending on an absolute source path. Preserve the original source location and the units/meaning of error bars in the config or accompanying research record.

## Supported bundled config

```json
{
  "data": {
    "input": "comparison_data.csv",
    "source": "/path/to/original/results.csv",
    "mode": "grouped",
    "group_column": "group",
    "series_column": "series",
    "value_column": "value",
    "error_column": "error",
    "highlight_label": null
  },
  "figure": {
    "figsize": [6.8, 4.6],
    "grouped_figsize": [8.0, 4.7],
    "dpi": 150,
    "transparent_background": true,
    "tight_layout": true
  },
  "bars": {
    "bar_width": 0.54,
    "group_width": 0.78,
    "group_bar_scale": 0.80,
    "face_alpha": 0.52,
    "knockout_white": true,
    "edge_alpha": 0.98,
    "edge_width": 1.95,
    "grouped_edge_width": 1.70,
    "edge_color": "#182024",
    "color_mode": "highlight",
    "highlight_color": "#971B49",
    "palette": ["#7FB1B1", "#4C79A2", "#CC95A1", "#004E51", "#971B49", "#BE8747", "#80587E", "#02797C"]
  },
  "errorbar": {"enabled": true, "color": "#141A1D", "alpha": 0.92, "linewidth": 1.15, "capsize": 3.0, "capthick": 1.15},
  "grid": {"major_alpha": 0.85, "minor_alpha": 0.0, "major_width": 0.75, "minor_width": 0.45, "linestyle": "--"},
  "value_labels": {"enabled": true, "format": "{:.1f}", "fontsize": 9.8},
  "best_star": {
    "enabled": true,
    "label": "Best result",
    "inner_ratio": 0.50,
    "size": 9.0,
    "grouped_size": 8.5,
    "face_alpha": 0.96,
    "edge_color": "#0C1012",
    "edge_alpha": 1.0,
    "edge_width": 1.15,
    "offset_points": 7.8,
    "pad_pixels": 16,
    "higher_is_better": true,
    "face_color": null
  },
  "axis": {"zero_baseline": true, "target_y_ticks": 6, "x_tick_rotation": 0},
  "spines": {"top": true, "right": true, "linewidth": 2.5},
  "legend": {"enabled": true, "loc": "upper left", "grouped_loc": "upper center", "grouped_bbox_to_anchor": [0.5, 1.14]},
  "text": {"title": null, "xlabel": null, "ylabel": null},
  "output": {"filename": "comparison.png", "bundle_dir": ".", "pdf": true, "dpi": 300, "transparent": true}
}
```

For a single chart use `data.label_column` rather than `group_column` and `series_column`. Single-series charts strictly enforce the two-color focal highlight scheme (`colors.bar_gray_face` `#9BBEC0` for baselines + `bars.highlight_color` `#971B49` for the focal bar); `bars.color_mode` only accepts `"highlight"` (any multi-color `"palette"` mode for single bars is rejected), and `bars.palette` applies exclusively to `grouped` mode. When `data.highlight_label` is `null`, single mode automatically highlights `Ours` (case-insensitive) if present, falling back to the optimal bar (`max` when `best_star.higher_is_better: true`, `min` when `false`); an explicit `highlight_label` that does not match any category fails with a `ValueError`. Setting `bars.knockout_white: true` blends `face_alpha` (`0.52`) over white into an opaque fill (`#CBDDDE` and `#C988A0`) so background gridlines do not show through bars. Setting `best_star.higher_is_better: false` places the crown star above the minimum bar (e.g., perplexity or latency). Explicitly label whether error values represent standard deviation, standard error, or a confidence interval; the script does not calculate them.

Duplicate categories or group/series pairs, nonfinite values, missing combinations, and invalid error magnitudes fail instead of being silently aggregated or replaced. Compute any aggregation upstream, then save its resulting plotted values.
