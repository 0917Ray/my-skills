#!/usr/bin/env python3
"""Plot multi-method compute scaling curves with symmetric uncertainty bands."""

from __future__ import annotations

import argparse
import copy
import csv
import json
import math
import os
import re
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
    import matplotlib.pyplot as plt
    import matplotlib.ticker as mticker
    import numpy as np
except ModuleNotFoundError as exc:
    missing = exc.name or "required plotting package"
    raise SystemExit(
        f"Missing Python dependency: {missing}. Run this script with a Python "
        "environment that includes matplotlib and numpy."
    ) from exc


PALETTE_PAIRS: list[tuple[str, str]] = [
    ("#971B49", "#CC95A1"),  # CityU Primary Burgundy + Rosewater Mist
    ("#004E51", "#7FB1B1"),  # Luojia Primary Green + Celadon Mist
    ("#4C79A2", "#8BAAC7"),  # Harbour Slate Blue + Soft Slate Mist
    ("#BE8747", "#DEC09B"),  # Ginkgo Ochre + Warm Sand Mist
    ("#80587E", "#BEA3BD"),  # Bauhinia Plum + Soft Plum Mist
]


DEFAULT_CONFIG: dict[str, Any] = {
    "data": {
        "input": None,
        "source": None,
        "x_column": "tokens_b",
        "series_column": None,
        "mean_column": None,
        "std_column": None,
        "uncertainty": "1 standard deviation across random seeds",
    },
    "figure": {
        "figsize": [7.2, 4.6],
        "dpi": 300,
        "spine_width": 2.5,
        "transparent": True,
        "tight_layout": True,
    },
    "font": {
        "family": "sans-serif",
        "sans_serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "size": 12,
        "title_size": 13,
        "label_size": 12,
        "tick_size": 11,
        "legend_size": 10.2,
    },
    "colors": {
        "axis": "#283236",
        "grid": "#DCE3E5",
    },
    "series": [],
    "style": {
        "linewidth": 2.1,
        "line_alpha": 0.80,
        "band_alpha": 0.19,
        "marker": "o",
        "marker_size": 5.8,
        "marker_face_alpha": 0.32,
        "marker_knockout": True,
        "marker_edge_color": None,
        "marker_edge_alpha": 0.96,
        "marker_edge_width": 1.65,
    },
    "axis": {
        "xscale": "log2",
        "xticks_at_data": True,
        "target_y_ticks": 6,
        "y_minor_subdivisions": 2,
        "xlim": None,
        "ylim": None,
        "grid_major_alpha": 0.80,
        "grid_minor_alpha": 0.35,
        "grid_major_width": 0.75,
        "grid_minor_width": 0.50,
        "grid_linestyle": "--",
    },
    "legend": {
        "enabled": True,
        "loc": "lower right",
        "frameon": False,
        "ncol": None,
    },
    "text": {
        "title": "Compute Scaling & Uncertainty Bands (Mean ± 1 SD)",
        "xlabel": "Training Tokens (Billions)",
        "ylabel": "Composite Pass@1 (%)",
    },
    "output": {
        "filename": "scaling_curves.png",
        "bundle_dir": None,
        "pdf": False,
        "pad_inches": 0.04,
    },
}

INTEGER_FIELDS = {"figure.dpi", "axis.target_y_ticks", "axis.y_minor_subdivisions"}
POSITIVE_FIELDS = {
    "figure.spine_width",
    "font.size",
    "font.title_size",
    "font.label_size",
    "font.tick_size",
    "font.legend_size",
}
NONNEGATIVE_FIELDS = {
    "style.linewidth",
    "style.marker_size",
    "style.marker_edge_width",
    "axis.grid_major_width",
    "axis.grid_minor_width",
    "output.pad_inches",
}
ENUM_FIELDS = {"axis.xscale": ("log2", "log10", "linear")}


def rgba(hex_color: str, alpha: float) -> tuple[float, float, float, float]:
    return mcolors.to_rgba(hex_color, alpha)


def tint_on_white(hex_color: str, alpha: float) -> tuple[float, float, float, float]:
    r, g, b = mcolors.to_rgb(hex_color)
    return (
        r * alpha + (1.0 - alpha),
        g * alpha + (1.0 - alpha),
        b * alpha + (1.0 - alpha),
        1.0,
    )


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower()).strip("_")
    return cleaned or "series"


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


def validate_series_list(series_list: Any) -> None:
    if not isinstance(series_list, list):
        raise ValueError("series: expected a list of series definitions.")
    allowed = {"name", "mean_col", "std_col", "color", "band_color", "marker", "zorder"}
    for idx, item in enumerate(series_list):
        prefix = f"series[{idx}]"
        if not isinstance(item, dict):
            raise ValueError(f"{prefix}: expected an object/mapping.")
        unknown = set(item.keys()) - allowed
        if unknown:
            first = sorted(unknown)[0]
            raise ValueError(f"Unknown config field: {prefix}.{first}")
        for req in ("name", "mean_col"):
            if not isinstance(item.get(req), str) or not item[req].strip():
                raise ValueError(f"{prefix}.{req}: expected a nonempty string.")
        if item.get("std_col") is not None and (
            not isinstance(item["std_col"], str) or not item["std_col"].strip()
        ):
            raise ValueError(f"{prefix}.std_col: expected a nonempty string or null.")
        for ckey in ("color", "band_color"):
            if ckey in item and item[ckey] is not None and not mcolors.is_color_like(item[ckey]):
                raise ValueError(f"{prefix}.{ckey}: expected a Matplotlib color.")
        if "marker" in item and item["marker"] is not None:
            try:
                mpl.markers.MarkerStyle(item["marker"])
            except (ValueError, TypeError) as exc:
                raise ValueError(f"{prefix}.marker: invalid marker.") from exc
        if "zorder" in item and item["zorder"] is not None:
            if isinstance(item["zorder"], bool) or not isinstance(item["zorder"], (int, float)):
                raise ValueError(f"{prefix}.zorder: expected a finite number.")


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

    def visit(values: dict[str, Any], defaults: dict[str, Any], prefix: str = "") -> None:
        for key, default in defaults.items():
            path = f"{prefix}.{key}" if prefix else key
            value = values[key]
            if path == "series":
                validate_series_list(value)
                continue
            if isinstance(default, dict):
                visit(value, default, path)
            elif path in {"axis.xlim", "axis.ylim"}:
                if value is not None:
                    pair(path, value)
                    if value[0] >= value[1]:
                        fail(path, "limits must be strictly increasing.")
            elif path == "legend.ncol":
                if value is not None and (type(value) is not int or value < 1):
                    fail(path, "expected a positive integer or null.")
            elif path == "style.marker_edge_color":
                if value is not None and not mcolors.is_color_like(value):
                    fail(path, "expected a Matplotlib color or null.")
            elif path.startswith("colors."):
                if not mcolors.is_color_like(value):
                    fail(path, "expected a Matplotlib color.")
            elif isinstance(default, bool):
                if not isinstance(value, bool):
                    fail(path, "expected a boolean.")
            elif isinstance(default, (int, float)):
                number(path, value)
                if path in INTEGER_FIELDS and (type(value) is not int or value < 1):
                    fail(path, "expected a positive integer.")
                if key.endswith("alpha") and not 0 <= value <= 1:
                    fail(path, "alpha must lie between 0 and 1.")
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
    if config["legend"]["loc"] not in mpl.legend.Legend.codes:
        fail("legend.loc", "unknown legend location.")
    if not config["data"]["x_column"] or not config["data"]["x_column"].strip():
        fail("data.x_column", "expected a nonempty column name.")
    try:
        mpl.markers.MarkerStyle(config["style"]["marker"])
    except (ValueError, TypeError) as exc:
        raise ValueError("style.marker: invalid marker.") from exc
    try:
        mpl.rcParams.validate["grid.linestyle"](config["axis"]["grid_linestyle"])
    except ValueError as exc:
        raise ValueError("axis.grid_linestyle: invalid line style.") from exc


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


def load_records(path: Path) -> tuple[list[str], list[dict[str, Any]]]:
    suffix = path.suffix.lower()
    if suffix in {".json", ".jsonl"}:
        if suffix == ".jsonl":
            records = [
                json.loads(line)
                for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
        else:
            payload = json.loads(path.read_text(encoding="utf-8"))
            records = payload["data"] if isinstance(payload, dict) and "data" in payload else payload
        if not isinstance(records, list) or not records or not all(isinstance(r, dict) for r in records):
            raise ValueError(f"Expected a nonempty list of row objects in {path}.")
        fields = list(dict.fromkeys(k for row in records for k in row.keys()))
        return fields, records
    delimiter = "\t" if suffix == ".tsv" else ","
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        fields = list(reader.fieldnames or [])
        records = list(reader)
    return fields, records


def parse_scaling_data(
    fields: list[str],
    records: list[dict[str, Any]],
    config: dict[str, Any],
) -> tuple[np.ndarray, list[dict[str, Any]], list[np.ndarray], list[np.ndarray]]:
    data_cfg = config["data"]
    x_col = data_cfg["x_column"]
    if x_col not in fields:
        raise ValueError(f"Missing x_column {x_col!r} in input columns {fields!r}.")

    # Tidy / long format conversion if series_column & mean_column are specified
    if data_cfg["series_column"] and data_cfg["mean_column"]:
        s_col = data_cfg["series_column"]
        m_col = data_cfg["mean_column"]
        e_col = data_cfg["std_column"]
        series_names = list(dict.fromkeys(str(r.get(s_col, "")).strip() for r in records))
        if not series_names or any(not s for s in series_names):
            raise ValueError("Invalid or empty series name in series_column.")
        x_vals_order = list(dict.fromkeys(to_float(r.get(x_col)) for r in records))
        if any(not math.isfinite(v) for v in x_vals_order):
            raise ValueError(f"Invalid non-numeric {x_col} value.")
        x_arr = np.asarray(x_vals_order, dtype=float)
        if np.any(np.diff(x_arr) <= 0):
            raise ValueError(f"{x_col} must be strictly increasing.")
        x_index = {v: i for i, v in enumerate(x_vals_order)}
        s_index = {s: j for j, s in enumerate(series_names)}
        means_mat = np.full((len(x_vals_order), len(series_names)), np.nan)
        stds_mat = np.zeros((len(x_vals_order), len(series_names)), dtype=float)
        seen: set[tuple[int, int]] = set()
        for row_num, r in enumerate(records, 2):
            xv = to_float(r.get(x_col))
            sv = str(r.get(s_col, "")).strip()
            mv = to_float(r.get(m_col))
            if not math.isfinite(mv):
                raise ValueError(f"Row {row_num}: invalid {m_col}.")
            i, j = x_index[xv], s_index[sv]
            if (i, j) in seen:
                raise ValueError(f"Row {row_num}: duplicate ({x_col}, {s_col}) pair.")
            seen.add((i, j))
            means_mat[i, j] = mv
            if e_col:
                ev = to_float(r.get(e_col))
                if not math.isfinite(ev) or ev < 0:
                    raise ValueError(f"Row {row_num}: invalid nonnegative {e_col}.")
                stds_mat[i, j] = ev
        if np.isnan(means_mat).any():
            raise ValueError("Missing (x, series) combinations in tidy scaling data.")

        series_specs = []
        means_list = []
        stds_list = []
        n_total = len(series_names)
        for j, s_name in enumerate(series_names):
            line_c, band_c = PALETTE_PAIRS[j % len(PALETTE_PAIRS)]
            slug = slugify(s_name)
            series_specs.append(
                {
                    "name": s_name,
                    "mean_col": f"{slug}_mean",
                    "std_col": f"{slug}_std",
                    "color": line_c,
                    "band_color": band_c,
                    "marker": config["style"]["marker"],
                    "zorder": n_total + 1 - j,
                }
            )
            means_list.append(means_mat[:, j])
            stds_list.append(stds_mat[:, j])
        return x_arr, series_specs, means_list, stds_list

    # Wide format
    x_list: list[float] = []
    for row_num, row in enumerate(records, 2):
        xv = to_float(row.get(x_col))
        if not math.isfinite(xv):
            raise ValueError(f"Row {row_num}: missing or invalid {x_col}.")
        x_list.append(xv)
    x_arr = np.asarray(x_list, dtype=float)
    if len(x_arr) > 1 and np.any(np.diff(x_arr) <= 0):
        raise ValueError(f"{x_col} values must be strictly increasing.")
    if config["axis"]["xscale"] in {"log2", "log10"} and np.any(x_arr <= 0):
        raise ValueError(f"{x_col} values must be positive for logarithmic x-axis.")

    configured_series = copy.deepcopy(config["series"])
    if not configured_series:
        # Auto-discover <prefix>_mean (+ optional <prefix>_std) or numeric columns
        mean_cols = [c for c in fields if c != x_col and c.endswith("_mean")]
        if mean_cols:
            n_total = len(mean_cols)
            for idx, m_col in enumerate(mean_cols):
                prefix = m_col[: -len("_mean")]
                s_col = f"{prefix}_std" if f"{prefix}_std" in fields else None
                line_c, band_c = PALETTE_PAIRS[idx % len(PALETTE_PAIRS)]
                configured_series.append(
                    {
                        "name": prefix.replace("_", " ").title(),
                        "mean_col": m_col,
                        "std_col": s_col,
                        "color": line_c,
                        "band_color": band_c,
                        "marker": config["style"]["marker"],
                        "zorder": n_total + 1 - idx,
                    }
                )
        else:
            other_cols = [c for c in fields if c != x_col]
            if not other_cols:
                raise ValueError("No series columns found alongside x_column.")
            n_total = len(other_cols)
            for idx, m_col in enumerate(other_cols):
                line_c, band_c = PALETTE_PAIRS[idx % len(PALETTE_PAIRS)]
                configured_series.append(
                    {
                        "name": m_col,
                        "mean_col": m_col,
                        "std_col": None,
                        "color": line_c,
                        "band_color": band_c,
                        "marker": config["style"]["marker"],
                        "zorder": n_total + 1 - idx,
                    }
                )

    means_list = []
    stds_list = []
    n_total = len(configured_series)
    for idx, item in enumerate(configured_series):
        line_c, band_c = PALETTE_PAIRS[idx % len(PALETTE_PAIRS)]
        item.setdefault("color", line_c)
        item.setdefault("band_color", band_c)
        item.setdefault("marker", config["style"]["marker"])
        item.setdefault("zorder", n_total + 1 - idx)
        m_col = item["mean_col"]
        s_col = item.get("std_col")
        if m_col not in fields:
            raise ValueError(f"Series {item['name']!r}: missing column {m_col!r}.")
        if s_col and s_col not in fields:
            raise ValueError(f"Series {item['name']!r}: missing std column {s_col!r}.")
        m_vals = []
        s_vals = []
        for row_num, row in enumerate(records, 2):
            mv = to_float(row.get(m_col))
            if not math.isfinite(mv):
                raise ValueError(f"Row {row_num}: invalid {m_col}.")
            m_vals.append(mv)
            if s_col:
                sv = to_float(row.get(s_col))
                if not math.isfinite(sv) or sv < 0:
                    raise ValueError(f"Row {row_num}: invalid nonnegative {s_col}.")
                s_vals.append(sv)
            else:
                s_vals.append(0.0)
        means_list.append(np.asarray(m_vals, dtype=float))
        stds_list.append(np.asarray(s_vals, dtype=float))

    return x_arr, configured_series, means_list, stds_list


def render_scaling_curves(
    x: np.ndarray,
    series_specs: list[dict[str, Any]],
    means_list: list[np.ndarray],
    stds_list: list[np.ndarray],
    config: dict[str, Any],
) -> plt.Figure:
    fig_cfg = config["figure"]
    font_cfg = config["font"]
    colors_cfg = config["colors"]
    style = config["style"]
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
            "axes.labelcolor": colors_cfg["axis"],
            "axes.titlecolor": colors_cfg["axis"],
            "axes.labelsize": font_cfg["label_size"],
            "axes.titlesize": font_cfg["title_size"],
            "xtick.labelsize": font_cfg["tick_size"],
            "ytick.labelsize": font_cfg["tick_size"],
            "xtick.color": colors_cfg["axis"],
            "ytick.color": colors_cfg["axis"],
            "xtick.direction": "in",
            "ytick.direction": "in",
            "xtick.top": True,
            "ytick.right": True,
            "xtick.major.size": 4.2,
            "ytick.major.size": 4.2,
            "xtick.major.width": 1.1,
            "ytick.major.width": 1.1,
            "xtick.minor.size": 2.2,
            "ytick.minor.size": 2.2,
            "xtick.minor.width": 0.8,
            "ytick.minor.width": 0.8,
            "legend.fontsize": font_cfg["legend_size"],
            "legend.frameon": config["legend"]["frameon"],
        }
    )

    fig, ax = plt.subplots()
    for item, mean, std in zip(series_specs, means_list, stds_list):
        z = float(item.get("zorder", 3))
        if np.any(std > 0) and style["band_alpha"] > 0:
            ax.fill_between(
                x,
                mean - std,
                mean + std,
                color=rgba(item["band_color"], style["band_alpha"]),
                linewidth=0,
                zorder=z - 1,
            )
        edge_hex = style["marker_edge_color"] or item["color"]
        m_face = (
            tint_on_white(item["color"], style["marker_face_alpha"])
            if style["marker_knockout"]
            else rgba(item["color"], style["marker_face_alpha"])
        )
        ax.plot(
            x,
            mean,
            label=item["name"],
            color=rgba(item["color"], style["line_alpha"]),
            linewidth=style["linewidth"],
            marker=item.get("marker", style["marker"]),
            markersize=style["marker_size"],
            markerfacecolor=m_face,
            markeredgecolor=rgba(edge_hex, style["marker_edge_alpha"]),
            markeredgewidth=style["marker_edge_width"],
            zorder=z,
        )

    if axis_cfg["xscale"] == "log2":
        ax.set_xscale("log", base=2)
        ax.xaxis.set_major_formatter(mticker.ScalarFormatter())
    elif axis_cfg["xscale"] == "log10":
        ax.set_xscale("log", base=10)
        ax.xaxis.set_major_formatter(mticker.ScalarFormatter())

    if axis_cfg["xticks_at_data"]:
        ax.set_xticks(x)
        if np.all(np.isclose(x, np.round(x))):
            ax.set_xticklabels([str(int(round(v))) for v in x])

    ax.yaxis.set_major_locator(mticker.MaxNLocator(nbins=axis_cfg["target_y_ticks"]))
    ax.yaxis.set_minor_locator(mticker.AutoMinorLocator(axis_cfg["y_minor_subdivisions"]))
    ax.grid(
        True,
        which="major",
        axis="both",
        color=colors_cfg["grid"],
        linestyle=axis_cfg["grid_linestyle"],
        linewidth=axis_cfg["grid_major_width"],
        alpha=axis_cfg["grid_major_alpha"],
    )
    if axis_cfg["grid_minor_alpha"] > 0:
        ax.grid(
            True,
            which="minor",
            axis="y",
            color=colors_cfg["grid"],
            linestyle=axis_cfg["grid_linestyle"],
            linewidth=axis_cfg["grid_minor_width"],
            alpha=axis_cfg["grid_minor_alpha"],
        )

    if axis_cfg["xlim"] is not None:
        ax.set_xlim(axis_cfg["xlim"])
    if axis_cfg["ylim"] is not None:
        ax.set_ylim(axis_cfg["ylim"])

    if config["text"]["title"]:
        ax.set_title(config["text"]["title"])
    if config["text"]["xlabel"]:
        ax.set_xlabel(config["text"]["xlabel"])
    if config["text"]["ylabel"]:
        ax.set_ylabel(config["text"]["ylabel"])

    if config["legend"]["enabled"]:
        legend_kwargs: dict[str, Any] = {"loc": config["legend"]["loc"]}
        if config["legend"]["ncol"] is not None:
            legend_kwargs["ncol"] = config["legend"]["ncol"]
        ax.legend(**legend_kwargs)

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
        description="Plot multi-method compute scaling curves with symmetric uncertainty bands."
    )
    parser.add_argument("input", type=Path, nargs="?", help="CSV, TSV, JSON, or JSONL table.")
    parser.add_argument("--config", type=Path, default=None, help="Optional JSON/YAML config.")
    parser.add_argument("--x-column", default=None, help="Compute/token budget column.")
    parser.add_argument("--series-column", default=None, help="Optional series column for tidy tables.")
    parser.add_argument("--mean-column", default=None, help="Optional mean metric column for tidy tables.")
    parser.add_argument("--std-column", default=None, help="Optional std/error column for tidy tables.")
    parser.add_argument("--xscale", choices=["log2", "log10", "linear"], default=None)
    parser.add_argument("--title", default=None)
    parser.add_argument("--xlabel", default=None)
    parser.add_argument("--ylabel", default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument(
        "--bundle-dir",
        type=Path,
        default=None,
        help="Bundle root for data/config/code and png/, pdf/ images.",
    )
    parser.add_argument("--pdf", action="store_true", default=None, help="Also save a companion PDF.")
    parser.add_argument("--no-legend", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = deep_merge(DEFAULT_CONFIG, load_config(args.config))
    validate_config(config)

    data = config["data"]
    for key in ("x_column", "series_column", "mean_column", "std_column"):
        if getattr(args, key) is not None:
            data[key] = getattr(args, key)
    if args.xscale is not None:
        config["axis"]["xscale"] = args.xscale
    if args.title is not None:
        config["text"]["title"] = args.title
    if args.xlabel is not None:
        config["text"]["xlabel"] = args.xlabel
    if args.ylabel is not None:
        config["text"]["ylabel"] = args.ylabel
    if args.no_legend:
        config["legend"]["enabled"] = False

    validate_config(config)

    input_path = args.input or (Path(data["input"]) if data["input"] else None)
    if input_path is None:
        raise ValueError("Provide an input file or set data.input in config.")
    if args.input is None and args.config and not input_path.is_absolute():
        input_path = args.config.parent / input_path

    output = resolve_output(args, config, "scaling_curves.png")
    pdf = config["output"]["pdf"] if args.pdf is None else args.pdf
    config["output"]["pdf"] = pdf
    if data["source"] is None:
        data["source"] = str(input_path.resolve())

    fields, records = load_records(input_path)
    if not records:
        raise ValueError(f"No records found in {input_path}")

    bundle_data_path = output.parent.parent / f"{output.stem}_data.csv"
    if input_path.resolve() == bundle_data_path.resolve() and data["x_column"] != "x":
        raise ValueError("Input conflicts with the chart-ready data path; choose a different --output name.")

    x_arr, series_specs, means_list, stds_list = parse_scaling_data(fields, records, config)
    fig = render_scaling_curves(x_arr, series_specs, means_list, stds_list, config)

    # Normalize canonical bundle columns: x + <slug>_mean + <slug>_std
    canonical_fields = ["x"]
    canonical_series = []
    used_slugs: set[str] = set()
    for idx, spec in enumerate(series_specs):
        base_slug = slugify(spec["name"])
        slug = base_slug if base_slug not in used_slugs else f"{base_slug}_{idx + 1}"
        used_slugs.add(slug)
        m_col = spec["mean_col"] if data["x_column"] == "x" else f"{slug}_mean"
        s_col = (spec.get("std_col") or f"{slug}_std") if data["x_column"] == "x" else f"{slug}_std"
        canonical_fields.extend([m_col, s_col])
        updated = copy.deepcopy(spec)
        updated["mean_col"] = m_col
        updated["std_col"] = s_col
        canonical_series.append(updated)

    canonical_rows = []
    for i, xv in enumerate(x_arr):
        row_out: dict[str, Any] = {"x": repr(int(xv)) if float(xv).is_integer() else repr(float(xv))}
        for j, spec in enumerate(canonical_series):
            row_out[spec["mean_col"]] = repr(float(means_list[j][i]))
            row_out[spec["std_col"]] = repr(float(stds_list[j][i]))
        canonical_rows.append(row_out)

    saved = save_figure(fig, output, pdf, config)
    plt.close(fig)

    data["input"] = str(input_path.resolve())
    data.update(x_column="x", series_column=None, mean_column=None, std_column=None)
    config["series"] = canonical_series
    saved.extend(write_bundle(output, config, canonical_rows, canonical_fields, args.config))
    for path in saved:
        print(f"[SUCCESS] {path}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        raise SystemExit(f"[FAIL] {exc}") from exc
