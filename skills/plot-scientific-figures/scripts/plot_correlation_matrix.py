#!/usr/bin/env python3
"""Plot rounded-porcelain-tile diverging correlation matrices with uniform bold values."""

from __future__ import annotations

import argparse
import copy
import csv
import json
import math
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

os.environ.setdefault(
    "MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "codex-matplotlib-cache")
)

try:
    import matplotlib as mpl

    mpl.use("Agg")

    import matplotlib.colors as mcolors
    import matplotlib.patches as mpatches
    import matplotlib.pyplot as plt
    import numpy as np
except ModuleNotFoundError as exc:
    missing = exc.name or "required plotting package"
    raise SystemExit(
        f"Missing Python dependency: {missing}. Run this script with a Python "
        "environment that includes matplotlib and numpy."
    ) from exc


DEFAULT_CONFIG: dict[str, Any] = {
    "data": {
        "input": None,
        "source": None,
        "row_column": None,
        "col_column": None,
        "value_column": None,
    },
    "figure": {
        "figsize": [6.6, 5.4],
        "dpi": 300,
        "spine_width": 2.5,
        "transparent": True,
        "tight_layout": True,
    },
    "font": {
        "family": "sans-serif",
        "sans_serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "size": 11.5,
        "title_size": 13,
        "tick_size": 10.5,
        "cbar_label_size": 11,
        "cbar_tick_size": 10,
    },
    "colors": {
        "axis": "#1E272B",
        "label": "#182024",
    },
    "colormap": {
        "neg_extreme": "#004E51",
        "neg_mid": "#02797C",
        "neg_light": "#7FB1B1",
        "neutral": "#F7F9F9",
        "pos_light": "#CC95A1",
        "pos_mid": "#AC2B5B",
        "pos_extreme": "#971B49",
        "glaze_strength": 0.54,
        "vmin": -1.0,
        "vmax": 1.0,
    },
    "cells": {
        "tile_size": 0.82,
        "rounding_size": 0.12,
        "pad": 0.02,
        "edge_color": "#1E272B",
        "edge_width": 1.60,
        "show_values": True,
        "value_format": "{:.2f}",
        "fontsize": 10.0,
        "text_color": "#161E22",
        "fontweight": "bold",
    },
    "axis": {
        "x_tick_rotation": 26,
        "outer_margin": 0.56,
        "colorbar": True,
        "cbar_fraction": 0.045,
        "cbar_pad": 0.04,
        "cbar_outline_width": 1.8,
    },
    "text": {
        "title": "Cross-Module Residual Drift Correlation",
        "cbar_label": "Pearson Correlation (r)",
        "xlabel": None,
        "ylabel": None,
    },
    "output": {
        "filename": "correlation_matrix.png",
        "bundle_dir": None,
        "pdf": False,
        "pad_inches": 0.05,
    },
}

INTEGER_FIELDS = {"figure.dpi"}
POSITIVE_FIELDS = {
    "figure.spine_width",
    "font.size",
    "font.title_size",
    "font.tick_size",
    "font.cbar_label_size",
    "font.cbar_tick_size",
    "cells.tile_size",
    "cells.fontsize",
    "axis.outer_margin",
    "axis.cbar_fraction",
}
NONNEGATIVE_FIELDS = {
    "cells.rounding_size",
    "cells.pad",
    "cells.edge_width",
    "axis.cbar_pad",
    "axis.cbar_outline_width",
    "output.pad_inches",
}
ENUM_FIELDS = {"cells.fontweight": ("bold", "semibold", "normal")}


def glaze_on_white(hex_color: str, strength: float) -> tuple[float, float, float]:
    s = max(0.0, min(1.0, strength))
    r, g, b = mcolors.to_rgb(hex_color)
    return (
        r * s + (1.0 - s),
        g * s + (1.0 - s),
        b * s + (1.0 - s),
    )


def deep_merge(base: dict[str, Any], override: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in override.items():
        path = f"{prefix}.{key}" if prefix else str(key)
        if key not in base:
            raise ValueError(f"Unknown config field: {path}")
        if isinstance(base[key], dict):
            if not isinstance(value, dict):
                raise ValueError(f"{path}: expected an object/mapping.")
            result[key] = deep_merge(base[key], value, path)
        else:
            result[key] = value
    return result


def validate_config(config: dict[str, Any]) -> None:
    def fail(path: str, message: str) -> None:
        raise ValueError(f"{path}: {message}")

    def number(path: str, value: Any) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            fail(path, "expected a finite number.")

    def pair(path: str, value: Any, positive: bool = False) -> None:
        if not isinstance(value, list) or len(value) != 2:
            fail(path, "expected a two-number list.")
        for item in value:
            number(path, item)
            if positive and item <= 0:
                fail(path, "dimensions must be positive.")

    COLOR_PATHS = {
        "colors.axis",
        "colors.label",
        "colormap.neg_extreme",
        "colormap.neg_mid",
        "colormap.neg_light",
        "colormap.neutral",
        "colormap.pos_light",
        "colormap.pos_mid",
        "colormap.pos_extreme",
        "cells.edge_color",
        "cells.text_color",
    }

    def visit(values: dict[str, Any], defaults: dict[str, Any], prefix: str = "") -> None:
        for key, default in defaults.items():
            path = f"{prefix}.{key}" if prefix else key
            value = values[key]
            if isinstance(default, dict):
                visit(value, default, path)
            elif path in COLOR_PATHS:
                if not mcolors.is_color_like(value):
                    fail(path, "expected a Matplotlib color.")
            elif isinstance(default, bool):
                if not isinstance(value, bool):
                    fail(path, "expected a boolean.")
            elif isinstance(default, (int, float)):
                number(path, value)
                if path in INTEGER_FIELDS and (type(value) is not int or value < 1):
                    fail(path, "expected a positive integer.")
                if path == "colormap.glaze_strength" and not 0.05 <= value <= 1.0:
                    fail(path, "must lie between 0.05 and 1.0.")
                if path in POSITIVE_FIELDS and value <= 0:
                    fail(path, "must be positive.")
                if path in NONNEGATIVE_FIELDS and value < 0:
                    fail(path, "must be nonnegative.")
            elif isinstance(default, list):
                if key.endswith("figsize"):
                    pair(path, value, positive=True)
                elif not isinstance(value, list) or not value or not all(
                    isinstance(v, str) and v.strip() for v in value
                ):
                    fail(path, "expected a nonempty list of strings.")
            elif default is None:
                if value is None:
                    continue
                if not isinstance(value, str):
                    fail(path, "expected a string or null.")
                if (path.startswith("data.") or path.startswith("output.")) and not value.strip():
                    fail(path, "expected a nonempty string or null.")
            elif not isinstance(value, str):
                if value is None and path.startswith("text."):
                    continue
                fail(path, "expected a string.")

    visit(config, DEFAULT_CONFIG)
    for path, choices in ENUM_FIELDS.items():
        section, key = path.split(".")
        if config[section][key] not in choices:
            fail(path, f"expected one of {choices!r}.")
    if config["colormap"]["vmin"] >= config["colormap"]["vmax"]:
        fail("colormap.vmin", "vmin must be strictly less than vmax.")
    if config["cells"]["tile_size"] > 1.0:
        fail("cells.tile_size", "must not exceed 1.0.")
    try:
        config["cells"]["value_format"].format(0.42)
    except (ValueError, KeyError, IndexError) as exc:
        raise ValueError("cells.value_format: invalid numeric format.") from exc


def load_config(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    with path.open("r", encoding="utf-8") as handle:
        if path.suffix.lower() in {".yml", ".yaml"}:
            try:
                import yaml
            except ModuleNotFoundError as exc:
                raise SystemExit("YAML config requires PyYAML. Use JSON or install pyyaml.") from exc
            result = yaml.safe_load(handle) or {}
        else:
            result = json.load(handle)
    if not isinstance(result, dict):
        raise ValueError("Config must contain a mapping/object.")
    return result


def resolve_output(args: argparse.Namespace, config: dict[str, Any], default_name: str) -> Path:
    output = args.output or Path(config["output"]["filename"] or default_name)
    if output.suffix == "":
        output = output.with_suffix(".png")
    if output.suffix.lower() != ".png":
        raise ValueError("output.filename: use a PNG filename (or stem); add --pdf for a PDF export.")
    if args.bundle_dir is not None:
        bundle = args.bundle_dir
    elif args.output is None and config["output"]["bundle_dir"] is not None:
        bundle = Path(config["output"]["bundle_dir"])
        if args.config and not bundle.is_absolute():
            bundle = args.config.parent / bundle
    else:
        if args.output is None and args.config and not output.is_absolute():
            output = args.config.parent / output
        bundle = output.parent
        if bundle.name in {"png", "pdf"}:
            bundle = bundle.parent
    return bundle / "png" / output.with_suffix(".png").name


def to_float(value: Any) -> float:
    if value is None or isinstance(value, bool):
        return math.nan
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return math.nan
    try:
        return float(text)
    except ValueError:
        return math.nan


def load_matrix(path: Path, config: dict[str, Any]) -> tuple[str, list[str], list[str], np.ndarray]:
    data_cfg = config["data"]
    suffix = path.suffix.lower()

    if data_cfg["row_column"] and data_cfg["col_column"] and data_cfg["value_column"]:
        delimiter = "\t" if suffix == ".tsv" else ","
        if suffix == ".json":
            records = json.loads(path.read_text(encoding="utf-8"))
        else:
            with path.open("r", encoding="utf-8-sig", newline="") as handle:
                records = list(csv.DictReader(handle, delimiter=delimiter))
        if not records:
            raise ValueError(f"No records found in {path}")
        r_col, c_col, v_col = data_cfg["row_column"], data_cfg["col_column"], data_cfg["value_column"]
        row_labels = list(dict.fromkeys(str(r.get(r_col, "")).strip() for r in records))
        col_labels = list(dict.fromkeys(str(r.get(c_col, "")).strip() for r in records))
        mat = np.full((len(row_labels), len(col_labels)), np.nan)
        r_idx = {k: i for i, k in enumerate(row_labels)}
        c_idx = {k: j for j, k in enumerate(col_labels)}
        for num, r in enumerate(records, 2):
            rv = str(r.get(r_col, "")).strip()
            cv = str(r.get(c_col, "")).strip()
            vv = to_float(r.get(v_col))
            if not rv or not cv or not math.isfinite(vv):
                raise ValueError(f"Row {num}: invalid matrix cell.")
            i, j = r_idx[rv], c_idx[cv]
            if math.isfinite(mat[i, j]):
                raise ValueError(f"Row {num}: duplicate cell ({rv!r}, {cv!r}).")
            mat[i, j] = vv
        if np.isnan(mat).any():
            raise ValueError("Tidy matrix input is missing row/column combinations.")
        return r_col, row_labels, col_labels, mat

    if suffix == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict) and {"row_labels", "col_labels", "matrix"} <= set(payload.keys()):
            row_labels = [str(x) for x in payload["row_labels"]]
            col_labels = [str(x) for x in payload["col_labels"]]
            mat = np.asarray(payload["matrix"], dtype=float)
            if not np.all(np.isfinite(mat)):
                raise ValueError("Matrix contains non-finite values.")
            return "json_matrix", row_labels, col_labels, mat
        raise ValueError("JSON matrix must specify row_labels, col_labels, and matrix (or tidy columns).")

    delimiter = "\t" if suffix == ".tsv" else ","
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter=delimiter)
        rows = [r for r in reader if any(cell.strip() for cell in r)]
    if len(rows) < 2 or len(rows[0]) < 2:
        raise ValueError(f"Expected a 2D matrix table with header in {path}.")
    first_header = rows[0][0].strip()
    col_labels = [c.strip() for c in rows[0][1:]]
    if any(not c for c in col_labels) or len(set(col_labels)) != len(col_labels):
        raise ValueError("Matrix column headers must be nonempty and unique.")
    row_labels: list[str] = []
    values: list[list[float]] = []
    for num, r in enumerate(rows[1:], 2):
        if len(r) != len(col_labels) + 1:
            raise ValueError(f"Row {num}: column count mismatch in matrix table.")
        r_label = r[0].strip()
        if not r_label or r_label in row_labels:
            raise ValueError(f"Row {num}: missing or duplicate row label {r_label!r}.")
        row_labels.append(r_label)
        parsed_row = []
        for cell in r[1:]:
            val = to_float(cell)
            if not math.isfinite(val):
                raise ValueError(f"Row {num}: invalid numeric matrix entry {cell!r}.")
            parsed_row.append(val)
        values.append(parsed_row)
    mat = np.asarray(values, dtype=float)
    return first_header, row_labels, col_labels, mat


def render_correlation_matrix(
    row_labels: list[str],
    col_labels: list[str],
    mat: np.ndarray,
    config: dict[str, Any],
) -> plt.Figure:
    fig_cfg = config["figure"]
    font_cfg = config["font"]
    colors_cfg = config["colors"]
    cm_cfg = config["colormap"]
    cells_cfg = config["cells"]
    axis_cfg = config["axis"]
    transparent = bool(fig_cfg["transparent"])
    face = "none" if transparent else "white"

    mpl.rcParams.update(
        {
            "font.family": font_cfg["family"],
            "font.sans-serif": font_cfg["sans_serif"],
            "font.size": font_cfg["size"],
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "figure.figsize": tuple(fig_cfg["figsize"]),
            "figure.facecolor": face,
            "axes.facecolor": face,
            "savefig.dpi": fig_cfg["dpi"],
            "savefig.bbox": "tight",
            "savefig.pad_inches": config["output"]["pad_inches"],
            "axes.linewidth": fig_cfg["spine_width"],
            "axes.edgecolor": colors_cfg["axis"],
            "axes.labelcolor": colors_cfg["label"],
            "axes.titlecolor": colors_cfg["label"],
            "axes.titlesize": font_cfg["title_size"],
            "xtick.color": colors_cfg["axis"],
            "ytick.color": colors_cfg["axis"],
        }
    )

    g = float(cm_cfg["glaze_strength"])
    stops = [
        glaze_on_white(cm_cfg["neg_extreme"], g + 0.04),
        glaze_on_white(cm_cfg["neg_mid"], g - 0.02),
        glaze_on_white(cm_cfg["neg_light"], g - 0.06),
        mcolors.to_rgb(cm_cfg["neutral"]),
        glaze_on_white(cm_cfg["pos_light"], g - 0.06),
        glaze_on_white(cm_cfg["pos_mid"], g - 0.02),
        glaze_on_white(cm_cfg["pos_extreme"], g + 0.04),
    ]
    cmap = mcolors.LinearSegmentedColormap.from_list("luojia_cityu_glaze", stops, N=256)
    norm = mcolors.Normalize(vmin=cm_cfg["vmin"], vmax=cm_cfg["vmax"])

    n_rows, n_cols = mat.shape
    ts = float(cells_cfg["tile_size"])
    half = ts / 2.0
    boxstyle = f"round,pad={cells_cfg['pad']},rounding_size={cells_cfg['rounding_size']}"
    margin = float(axis_cfg["outer_margin"])

    fig, ax = plt.subplots()
    ax.set_xlim(-margin, n_cols - 1 + margin)
    ax.set_ylim(n_rows - 1 + margin, -margin)
    ax.set_aspect("equal")
    ax.grid(False)

    for i in range(n_rows):
        for j in range(n_cols):
            val = float(mat[i, j])
            tile = mpatches.FancyBboxPatch(
                (j - half, i - half),
                ts,
                ts,
                boxstyle=boxstyle,
                facecolor=cmap(norm(val)),
                edgecolor=cells_cfg["edge_color"],
                linewidth=cells_cfg["edge_width"],
            )
            ax.add_patch(tile)
            if cells_cfg["show_values"]:
                ax.text(
                    j,
                    i,
                    cells_cfg["value_format"].format(val),
                    ha="center",
                    va="center",
                    fontsize=cells_cfg["fontsize"],
                    color=cells_cfg["text_color"],
                    weight=cells_cfg["fontweight"],
                )

    ax.set_xticks(np.arange(n_cols))
    ax.set_yticks(np.arange(n_rows))
    rot = axis_cfg["x_tick_rotation"]
    ax.set_xticklabels(
        col_labels,
        rotation=rot,
        ha="right" if rot else "center",
        fontsize=font_cfg["tick_size"],
    )
    ax.set_yticklabels(row_labels, fontsize=font_cfg["tick_size"])
    ax.tick_params(
        direction="in",
        length=3.8,
        width=1.1,
        colors=colors_cfg["axis"],
        top=True,
        right=True,
    )

    if axis_cfg["colorbar"]:
        sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
        cbar = fig.colorbar(
            sm,
            ax=ax,
            fraction=axis_cfg["cbar_fraction"],
            pad=axis_cfg["cbar_pad"],
        )
        cbar.outline.set_linewidth(axis_cfg["cbar_outline_width"])
        cbar.outline.set_edgecolor(colors_cfg["axis"])
        cbar.ax.tick_params(
            labelsize=font_cfg["cbar_tick_size"],
            color=colors_cfg["axis"],
            width=1.0,
            direction="in",
        )
        if config["text"]["cbar_label"]:
            cbar.set_label(
                config["text"]["cbar_label"],
                fontsize=font_cfg["cbar_label_size"],
                color=colors_cfg["label"],
            )

    if config["text"]["title"]:
        ax.set_title(config["text"]["title"], pad=10)
    if config["text"]["xlabel"]:
        ax.set_xlabel(config["text"]["xlabel"])
    if config["text"]["ylabel"]:
        ax.set_ylabel(config["text"]["ylabel"])

    if fig_cfg["tight_layout"]:
        fig.tight_layout()
    return fig


def save_figure(fig: plt.Figure, output: Path, pdf: bool, config: dict[str, Any]) -> list[Path]:
    output.parent.mkdir(parents=True, exist_ok=True)
    transparent = bool(config["figure"]["transparent"])
    fig.savefig(output, transparent=transparent)
    saved = [output]
    if pdf:
        pdf_path = output.parent.parent / "pdf" / output.with_suffix(".pdf").name
        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(pdf_path, transparent=transparent)
        saved.append(pdf_path)
    return saved


def write_bundle(
    output: Path,
    config: dict[str, Any],
    rows: list[dict[str, Any]],
    fields: list[str],
    config_source: Path | None = None,
) -> list[Path]:
    stem = output.parent.parent / output.stem
    data_path = stem.with_name(f"{stem.name}_data.csv")
    config_path = stem.with_name(f"{stem.name}_config.json")
    if config_source is not None and config_path.resolve() == config_source.resolve():
        config_path = stem.with_name(f"{stem.name}_render_config.json")
    script_path = stem.with_name(f"{stem.name}_plot.py")
    if Path(config["data"]["input"] or "").resolve() != data_path.resolve():
        with data_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    config["data"]["input"] = data_path.name
    config["output"].update(filename=output.name, bundle_dir=".")
    with config_path.open("w", encoding="utf-8") as handle:
        json.dump(config, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    if Path(__file__).resolve() != script_path.resolve():
        shutil.copyfile(__file__, script_path)
    return [data_path, config_path, script_path]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Plot rounded-porcelain-tile diverging correlation matrices."
    )
    parser.add_argument("input", type=Path, nargs="?", help="Square matrix CSV/TSV/JSON or tidy table.")
    parser.add_argument("--config", type=Path, default=None, help="Optional JSON/YAML config.")
    parser.add_argument("--row-column", default=None, help="Row label column for tidy input.")
    parser.add_argument("--col-column", default=None, help="Column label column for tidy input.")
    parser.add_argument("--value-column", default=None, help="Numeric value column for tidy input.")
    parser.add_argument("--vmin", type=float, default=None)
    parser.add_argument("--vmax", type=float, default=None)
    parser.add_argument("--title", default=None)
    parser.add_argument("--cbar-label", default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument(
        "--bundle-dir",
        type=Path,
        default=None,
        help="Bundle root for data/config/code and png/, pdf/ images.",
    )
    parser.add_argument("--pdf", action="store_true", default=None, help="Also save a companion PDF.")
    parser.add_argument("--no-values", action="store_true", help="Hide numeric cell annotations.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = deep_merge(DEFAULT_CONFIG, load_config(args.config))
    validate_config(config)

    data = config["data"]
    for key in ("row_column", "col_column", "value_column"):
        if getattr(args, key) is not None:
            data[key] = getattr(args, key)
    if args.vmin is not None:
        config["colormap"]["vmin"] = args.vmin
    if args.vmax is not None:
        config["colormap"]["vmax"] = args.vmax
    if args.title is not None:
        config["text"]["title"] = args.title
    if args.cbar_label is not None:
        config["text"]["cbar_label"] = args.cbar_label
    if args.no_values:
        config["cells"]["show_values"] = False

    validate_config(config)

    input_path = args.input or (Path(data["input"]) if data["input"] else None)
    if input_path is None:
        raise ValueError("Provide an input file or set data.input in config.")
    if args.input is None and args.config and not input_path.is_absolute():
        input_path = args.config.parent / input_path

    output = resolve_output(args, config, "correlation_matrix.png")
    pdf = config["output"]["pdf"] if args.pdf is None else args.pdf
    config["output"]["pdf"] = pdf
    if data["source"] is None:
        data["source"] = str(input_path.resolve())

    first_header, row_labels, col_labels, mat = load_matrix(input_path, config)
    bundle_data_path = output.parent.parent / f"{output.stem}_data.csv"
    if input_path.resolve() == bundle_data_path.resolve() and first_header != "row_label":
        raise ValueError("Input conflicts with the chart-ready data path; choose a different --output name.")

    fig = render_correlation_matrix(row_labels, col_labels, mat, config)
    saved = save_figure(fig, output, pdf, config)
    plt.close(fig)

    fields = ["row_label", *col_labels]
    rows = []
    for i, r_label in enumerate(row_labels):
        row_dict: dict[str, Any] = {"row_label": r_label}
        for j, c_label in enumerate(col_labels):
            row_dict[c_label] = repr(float(mat[i, j]))
        rows.append(row_dict)

    data["input"] = str(input_path.resolve())
    data.update(row_column=None, col_column=None, value_column=None)
    saved.extend(write_bundle(output, config, rows, fields, args.config))
    for path in saved:
        print(f"[SUCCESS] {path}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        raise SystemExit(f"[FAIL] {exc}") from exc
