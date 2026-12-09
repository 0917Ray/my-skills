#!/usr/bin/env python3
"""Plot configurable scientific single and grouped bar charts."""

from __future__ import annotations

import argparse
import copy
import csv
from dataclasses import dataclass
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
    from matplotlib.legend_handler import HandlerBase
    import matplotlib.patches as mpatches
    import matplotlib.pyplot as plt
    import matplotlib.ticker as mticker
    from matplotlib.transforms import offset_copy
    import numpy as np
except ModuleNotFoundError as exc:
    missing = exc.name or "required plotting package"
    raise SystemExit(
        f"Missing Python dependency: {missing}. Run this script with a Python "
        "environment that includes matplotlib and numpy."
    ) from exc


def COLORS() -> dict[str, str]:
    return {
        # Luojia Indigo-Green x CityU Burgundy 5-color contrast sequence + accents
        "celadon": "#7FB1B1",
        "blue": "#4C79A2",
        "rose": "#CC95A1",
        "green": "#004E51",
        "red": "#971B49",
        "orange": "#BE8747",
        "purple": "#80587E",
        "teal_mid": "#02797C",
    }


DEFAULT_CONFIG: dict[str, Any] = {
    "data": {
        "input": None,
        "source": None,
        "mode": None,
        "label_column": None,
        "group_column": None,
        "series_column": None,
        "value_column": None,
        "error_column": None,
        "highlight_label": None,
    },
    "figure": {
        "figsize": [6.8, 4.6],
        "grouped_figsize": [8.0, 4.7],
        "dpi": 150,
        "transparent_background": True,
        "tight_layout": True,
    },
    "font": {
        "family": "sans-serif",
        "sans_serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "size": 12,
        "title_size": 13,
        "label_size": 12,
        "tick_size": 11,
        "legend_size": 10.5,
    },
    "colors": {
        **COLORS(),
        "dark": "#182024",
        "axis": "#222B2F",
        "grid": "#E2E7E9",
        "bar_gray_face": "#9BBEC0",
        "bar_gray_edge": "#182024",
    },
    "bars": {
        "bar_width": 0.54,
        "group_width": 0.78,
        "group_bar_scale": 0.80,
        "face_alpha": 0.52,
        "knockout_white": True,
        "edge_alpha": 0.98,
        "edge_width": 1.95,
        "grouped_edge_width": 1.70,
        "edge_color": "#182024",
        "color_mode": "highlight",
        "highlight_color": "#971B49",
        "palette": list(COLORS().values()),
    },
    "errorbar": {
        "enabled": True,
        "color": "#141A1D",
        "alpha": 0.92,
        "linewidth": 1.15,
        "capsize": 3.0,
        "capthick": 1.15,
    },
    "axis": {
        "target_y_ticks": 6,
        "y_minor_subdivisions": 2,
        "top_margin": 0.24,
        "label_top_margin": 0.28,
        "lower_margin": 0.04,
        "zero_baseline": True,
        "x_tick_rotation": 0,
        "y_tick_format": None,
    },
    "grid": {
        "major_alpha": 0.85,
        "minor_alpha": 0.0,
        "major_width": 0.75,
        "minor_width": 0.45,
        "linestyle": "--",
    },
    "spines": {
        "top": True,
        "right": True,
        "linewidth": 2.5,
    },
    "value_labels": {
        "enabled": True,
        "format": "{:.1f}",
        "offset_fraction": 0.035,
        "fontsize": 9.8,
        "reserve_space": True,
        "pad_pixels": 8,
        "max_iter": 4,
    },
    "best_star": {
        "enabled": True,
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
        "higher_is_better": True,
        "face_color": None,
    },
    "legend": {
        "enabled": True,
        "loc": "upper left",
        "grouped_loc": "upper center",
        "grouped_bbox_to_anchor": [0.5, 1.14],
        "frameon": False,
        "ncol": None,
        "columnspacing": 1.0,
    },
    "text": {
        "title": None,
        "xlabel": None,
        "ylabel": None,
    },
    "output": {
        "filename": None,
        "bundle_dir": None,
        "pdf": False,
        "dpi": 300,
        "bbox_inches": "tight",
        "pad_inches": 0.04,
        "transparent": True,
    },
}


INTEGER_FIELDS = {"figure.dpi", "output.dpi", "axis.target_y_ticks", "axis.y_minor_subdivisions", "value_labels.max_iter"}
POSITIVE_FIELDS = {"bars.bar_width", "bars.group_width", "bars.group_bar_scale", "spines.linewidth", "font.size", "font.title_size", "font.label_size", "font.tick_size", "font.legend_size", "value_labels.fontsize", "best_star.size", "best_star.grouped_size", "best_star.inner_ratio"}
NONNEGATIVE_FIELDS = {"bars.edge_width", "bars.grouped_edge_width", "errorbar.linewidth", "errorbar.capsize", "errorbar.capthick", "axis.top_margin", "axis.label_top_margin", "axis.lower_margin", "grid.major_width", "grid.minor_width", "value_labels.offset_fraction", "value_labels.pad_pixels", "best_star.edge_width", "best_star.offset_points", "best_star.pad_pixels", "legend.columnspacing", "output.pad_inches"}
ENUM_FIELDS = {"data.mode": (None, "single", "grouped"), "bars.color_mode": ("highlight",)}


def validate_specific_config(config: dict[str, Any]) -> None:
    for key in ("bar_width", "group_width", "group_bar_scale"):
        if config["bars"][key] > 1:
            raise ValueError(f"bars.{key}: must not exceed 1.")
    if not 0 < config["best_star"]["inner_ratio"] < 1:
        raise ValueError("best_star.inner_ratio: must lie strictly between 0 and 1.")
    try:
        config["value_labels"]["format"].format(1.234)
    except (ValueError, KeyError, IndexError) as exc:
        raise ValueError("value_labels.format: invalid numeric format.") from exc
    if config["axis"]["y_tick_format"] is not None:
        try:
            config["axis"]["y_tick_format"].format(x=1.234, pos=0)
        except (ValueError, KeyError, IndexError) as exc:
            raise ValueError("axis.y_tick_format: invalid tick format.") from exc
    try:
        mpl.rcParams.validate["grid.linestyle"](config["grid"]["linestyle"])
    except ValueError as exc:
        raise ValueError("grid.linestyle: invalid line style.") from exc


def deep_merge(base: dict[str, Any], override: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    """Merge a partial config, rejecting typos and malformed sections."""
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
    """Validate the effective config before reading data or rendering."""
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
            if isinstance(default, dict):
                visit(value, default, path)
            elif path in {"axis.xlim", "axis.ylim"}:
                if value is not None:
                    pair(path, value)
                    if value[0] >= value[1]:
                        fail(path, "limits must be strictly increasing.")
            elif path == "axis.x_integer":
                if value is not None and not isinstance(value, bool):
                    fail(path, "expected true, false, or null.")
            elif path == "legend.ncol":
                if value is not None and (type(value) is not int or value < 1):
                    fail(path, "expected a positive integer or null.")
            elif path == "output.bbox_inches":
                if value not in (None, "tight"):
                    fail(path, "expected 'tight' or null.")
            elif path == "best_star.label":
                if value is not None and not isinstance(value, str):
                    fail(path, "expected a string or null.")
            elif path in {"bars.edge_color", "best_star.face_color"}:
                if value is not None and not mcolors.is_color_like(value):
                    fail(path, "expected a Matplotlib color or null.")
            elif path == "best_star.edge_color" or path.startswith("colors.") or key in {"color", "highlight_color"}:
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
                elif key == "grouped_bbox_to_anchor":
                    pair(path, value)
                elif key == "palette":
                    if not isinstance(value, list) or not value or not all(mcolors.is_color_like(c) for c in value):
                        fail(path, "expected a nonempty list of Matplotlib colors.")
                elif not isinstance(value, list) or not value or not all(isinstance(v, str) and v.strip() for v in value):
                    fail(path, "expected a nonempty list of strings.")
            elif default is None or path.startswith("plot.titles."):
                if value is None:
                    continue
                if not isinstance(value, str):
                    fail(path, "expected a string or null.")
                if (path.startswith("data.") or path.startswith("output.")) and not value.strip():
                    fail(path, "expected a nonempty string or null.")
            elif not isinstance(value, str):
                fail(path, "expected a string.")

    visit(config, DEFAULT_CONFIG)
    for path, choices in ENUM_FIELDS.items():
        section, key = path.split(".")
        if config[section][key] not in choices:
            fail(path, f"expected one of {choices!r}.")
    for key in ("loc", "grouped_loc"):
        if key in config["legend"] and config["legend"][key] not in mpl.legend.Legend.codes:
            fail(f"legend.{key}", "unknown legend location.")
    validate_specific_config(config)


def resolve_output(args: argparse.Namespace, config: dict[str, Any], default_name: str) -> Path:
    """Return the PNG path; companion files live at the bundle root."""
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


def load_config(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    with path.open("r", encoding="utf-8") as handle:
        if path.suffix.lower() in {".yaml", ".yml"}:
            try:
                import yaml
            except ModuleNotFoundError as exc:
                raise SystemExit("YAML config requires PyYAML. Use JSON or install pyyaml.") from exc
            data = yaml.safe_load(handle)
            if data is None:
                data = {}
        else:
            data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("Config file must contain an object/dictionary.")
    return data


def rgba(color: str, alpha: float) -> tuple[float, float, float, float]:
    return mcolors.to_rgba(color, alpha)


def bar_fill_rgba(color: str, alpha: float, knockout_white: bool) -> tuple[float, float, float, float]:
    if not knockout_white:
        return rgba(color, alpha)
    r, g, b = mcolors.to_rgb(color)
    return (
        r * alpha + (1.0 - alpha),
        g * alpha + (1.0 - alpha),
        b * alpha + (1.0 - alpha),
        1.0,
    )


def to_float(value: Any) -> float:
    if value is None or isinstance(value, bool):
        return math.nan
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", "null"}:
        return math.nan
    try:
        return float(text)
    except ValueError:
        return math.nan


def load_records(path: Path) -> list[dict[str, Any]]:
    suffix = path.suffix.lower()
    if suffix in {".csv", ".tsv"}:
        delimiter = "\t" if suffix == ".tsv" else ","
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            return [dict(row) for row in csv.DictReader(handle, delimiter=delimiter)]
    if suffix == ".json":
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, list):
            return [row for row in data if isinstance(row, dict)]
        if isinstance(data, dict):
            for key in ("data", "records", "rows"):
                if isinstance(data.get(key), list):
                    return [row for row in data[key] if isinstance(row, dict)]
    raise ValueError(f"Unsupported input format: {path}")


def set_style(config: dict[str, Any], figure_size: list[float]) -> None:
    font = config["font"]
    c = config["colors"]
    output = config["output"]
    figure = config["figure"]
    spines = config["spines"]

    mpl.rcParams.update(
        {
            "font.family": font["family"],
            "font.sans-serif": font["sans_serif"],
            "font.size": font["size"],
            "mathtext.fontset": "stixsans",
            "axes.unicode_minus": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "figure.figsize": tuple(figure_size),
            "figure.dpi": figure["dpi"],
            "figure.facecolor": "none" if output["transparent"] else "white",
            "axes.facecolor": "none" if output["transparent"] else "white",
            "savefig.facecolor": "none" if output["transparent"] else "white",
            "savefig.edgecolor": "none" if output["transparent"] else "white",
            "savefig.transparent": output["transparent"],
            "savefig.dpi": output["dpi"],
            "savefig.bbox": output["bbox_inches"],
            "savefig.pad_inches": output["pad_inches"],
            "axes.linewidth": spines["linewidth"],
            "axes.edgecolor": c["axis"],
            "axes.labelcolor": c["dark"],
            "axes.titlecolor": c["dark"],
            "axes.labelsize": font["label_size"],
            "axes.titlesize": font["title_size"],
            "axes.titleweight": "regular",
            "axes.axisbelow": True,
            "axes.spines.top": spines["top"],
            "axes.spines.right": spines["right"],
            "axes.spines.bottom": True,
            "axes.spines.left": True,
            "xtick.labelsize": font["tick_size"],
            "ytick.labelsize": font["tick_size"],
            "xtick.color": c["axis"],
            "ytick.color": c["axis"],
            "xtick.direction": "in",
            "ytick.direction": "in",
            "xtick.top": False,
            "ytick.right": True,
            "xtick.major.size": 0,
            "ytick.major.size": 4.2,
            "ytick.major.width": 1.1,
            "ytick.minor.size": 2.2,
            "ytick.minor.width": 0.8,
            "legend.fontsize": font["legend_size"],
            "legend.frameon": config["legend"]["frameon"],
            "legend.handlelength": 1.4,
            "legend.handletextpad": 0.5,
            "legend.labelspacing": 0.35,
        }
    )


def apply_axis_style(
    ax: plt.Axes,
    y_values: np.ndarray,
    y_errors: np.ndarray | None,
    config: dict[str, Any],
    value_labels: bool = False,
) -> float:
    c = config["colors"]
    axis = config["axis"]
    grid = config["grid"]

    y_values = np.asarray(y_values, dtype=float)
    if y_errors is None:
        y_errors = np.zeros_like(y_values, dtype=float)
    else:
        y_errors = np.asarray(y_errors, dtype=float)

    y_low = float(np.nanmin(y_values - y_errors))
    y_high = float(np.nanmax(y_values + y_errors))
    data_span = y_high - y_low
    if data_span == 0:
        data_span = max(abs(y_high), 1.0)

    lower = (
        0
        if axis["zero_baseline"] and y_low >= 0
        else y_low - axis["lower_margin"] * data_span
    )
    top_margin = axis["label_top_margin"] if value_labels else axis["top_margin"]
    upper = y_high + top_margin * data_span
    ax.set_ylim(lower, upper)

    ax.yaxis.set_major_locator(
        mticker.MaxNLocator(
            nbins=axis["target_y_ticks"],
            steps=[1, 2, 2.5, 5, 10],
            min_n_ticks=4,
        )
    )
    ax.yaxis.set_minor_locator(mticker.AutoMinorLocator(axis["y_minor_subdivisions"]))
    if axis["y_tick_format"]:
        ax.yaxis.set_major_formatter(mticker.StrMethodFormatter(axis["y_tick_format"]))

    ax.grid(
        True,
        which="major",
        axis="y",
        color=c["grid"],
        linestyle=grid["linestyle"],
        linewidth=grid["major_width"],
        alpha=grid["major_alpha"],
    )
    ax.grid(
        True,
        which="minor",
        axis="y",
        color=c["grid"],
        linestyle=grid["linestyle"],
        linewidth=grid["minor_width"],
        alpha=grid["minor_alpha"],
    )
    ax.grid(False, axis="x")
    return data_span


def add_value_labels(
    ax: plt.Axes,
    bars: Any,
    values: np.ndarray,
    errors: np.ndarray | None,
    data_span: float,
    config: dict[str, Any],
) -> list[Any]:
    labels_cfg = config["value_labels"]
    c = config["colors"]
    if errors is None:
        errors = np.zeros_like(values, dtype=float)
    offset = labels_cfg["offset_fraction"] * data_span
    texts = []
    for bar, value, err in zip(bars, values, errors):
        text = ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + err + offset,
            labels_cfg["format"].format(value),
            ha="center",
            va="bottom",
            fontsize=labels_cfg["fontsize"],
            color=c["dark"],
            clip_on=False,
        )
        texts.append(text)
    return texts


def star_vertices(cx: float = 0.0, cy: float = 0.0, outer_r: float = 1.0, inner_r: float = 0.50) -> list[tuple[float, float]]:
    angles = [math.pi / 2 + k * math.pi / 5 for k in range(10)]
    radii = [outer_r if k % 2 == 0 else outer_r * inner_r for k in range(10)]
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for r, a in zip(radii, angles)]


def five_pointed_star_path(inner_r: float = 0.50) -> mpl.path.Path:
    verts = star_vertices(0.0, 0.0, 1.0, inner_r)
    verts.append(verts[0])
    codes = [mpl.path.Path.MOVETO] + [mpl.path.Path.LINETO] * 9 + [mpl.path.Path.CLOSEPOLY]
    return mpl.path.Path(verts, codes)


@dataclass
class StarLegendProxy:
    colors: list[str]
    inner_r: float
    face_alpha: float
    edge_color: str
    edge_alpha: float
    edge_width: float


class StarLegendHandler(HandlerBase):
    def create_artists(
        self, legend: Any, orig_handle: StarLegendProxy,
        xdescent: float, ydescent: float, width: float, height: float,
        fontsize: float, trans: Any,
    ) -> list[Any]:
        cx = xdescent + width * 0.5
        cy = ydescent + height * 0.48
        r_out = fontsize * 0.42
        v = star_vertices(cx, cy, r_out, orig_handle.inner_r)
        artists: list[Any] = []
        unique_colors = orig_handle.colors
        stroke_w = min(orig_handle.edge_width, 1.05)
        if len(unique_colors) >= 2:
            # Left half (v0..v5) and right half (v5..v9, v0) split cleanly on vertical axis
            left_poly = mpatches.Polygon(
                v[0:6], closed=True,
                facecolor=rgba(unique_colors[0], orig_handle.face_alpha),
                edgecolor="none", transform=trans,
            )
            right_poly = mpatches.Polygon(
                v[5:10] + [v[0]], closed=True,
                facecolor=rgba(unique_colors[1], orig_handle.face_alpha),
                edgecolor="none", transform=trans,
            )
            border_poly = mpatches.Polygon(
                v, closed=True, facecolor="none",
                edgecolor=rgba(orig_handle.edge_color, orig_handle.edge_alpha),
                linewidth=stroke_w,
                joinstyle="miter", transform=trans,
            )
            artists.extend([left_poly, right_poly, border_poly])
        else:
            c0 = unique_colors[0] if unique_colors else "#971B49"
            poly = mpatches.Polygon(
                v, closed=True,
                facecolor=rgba(c0, orig_handle.face_alpha),
                edgecolor=rgba(orig_handle.edge_color, orig_handle.edge_alpha),
                linewidth=stroke_w,
                joinstyle="miter", transform=trans,
            )
            artists.append(poly)
        return artists


def deep_star_fill_color(bar_color: str, override: str | None = None) -> str:
    if override is not None:
        return override
    r, g, b = mcolors.to_rgb(bar_color)
    if r > g + 0.08:
        return "#971B49"
    if g >= r and g >= b - 0.08:
        return "#004E51"
    return bar_color


def add_best_star_marker(
    ax: plt.Axes,
    x_pos: float,
    anchor_y: float,
    bar_color: str,
    config: dict[str, Any],
    above_label: bool = False,
    grouped: bool = False,
) -> tuple[str, float]:
    star_cfg = config["best_star"]
    fig = ax.figure
    extra_pts = config["value_labels"]["fontsize"] + 1.0 if above_label else 0.0
    total_offset_pts = star_cfg["offset_points"] + extra_pts
    trans = offset_copy(ax.transData, fig=fig, x=0.0, y=total_offset_pts, units="points")
    fill_color = deep_star_fill_color(bar_color, star_cfg["face_color"])
    star_size = star_cfg["grouped_size"] if grouped else star_cfg["size"]
    artist = ax.scatter(
        [x_pos],
        [anchor_y],
        s=star_size ** 2,
        marker=five_pointed_star_path(star_cfg["inner_ratio"]),
        facecolors=[rgba(fill_color, star_cfg["face_alpha"])],
        edgecolors=[rgba(star_cfg["edge_color"], star_cfg["edge_alpha"])],
        linewidths=star_cfg["edge_width"],
        transform=trans,
        clip_on=False,
        zorder=6,
    )
    artist.set_joinstyle("miter")
    return fill_color, total_offset_pts


def reserve_space_for_labels(
    ax: plt.Axes,
    texts: list[Any],
    config: dict[str, Any],
    stars: list[tuple[float, float, float]] | None = None,
) -> None:
    labels_cfg = config["value_labels"]
    star_cfg = config["best_star"]
    has_texts = bool(texts and labels_cfg["reserve_space"])
    has_stars = bool(stars and star_cfg["enabled"])
    if not has_texts and not has_stars:
        return
    fig = ax.figure
    for _ in range(max(labels_cfg["max_iter"], 5)):
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        axes_top = ax.bbox.y1
        overflow = 0.0
        if has_texts:
            text_top = max(text.get_window_extent(renderer).y1 for text in texts if text.get_visible())
            overflow = max(overflow, text_top + labels_cfg["pad_pixels"] - axes_top)
        if has_stars and stars is not None:
            pts_to_px = fig.dpi / 72.0
            star_radius_px = (star_cfg["size"] * 0.55 + star_cfg["edge_width"]) * pts_to_px
            for x_pos, anchor_y, offset_pts in stars:
                _, base_py = ax.transData.transform((x_pos, anchor_y))
                star_top_px = base_py + offset_pts * pts_to_px + star_radius_px
                overflow = max(overflow, star_top_px + star_cfg["pad_pixels"] - axes_top)
        if overflow <= 0:
            break
        y0, y1 = ax.get_ylim()
        pixel_to_data = (y1 - y0) / ax.bbox.height
        ax.set_ylim(y0, y1 + overflow * pixel_to_data * 1.25)


def error_kw(config: dict[str, Any]) -> dict[str, Any]:
    err = config["errorbar"]
    return {
        "ecolor": rgba(err["color"], err["alpha"]),
        "elinewidth": err["linewidth"],
        "capsize": err["capsize"],
        "capthick": err["capthick"],
    }


def apply_text(ax: plt.Axes, config: dict[str, Any]) -> None:
    text = config["text"]
    if text.get("title"):
        ax.set_title(text["title"])
    if text.get("xlabel"):
        ax.set_xlabel(text["xlabel"])
    if text.get("ylabel"):
        ax.set_ylabel(text["ylabel"])


def resolve_single_highlight_index(
    labels: list[str],
    values: np.ndarray,
    highlight_label: str | None,
    higher_is_better: bool,
) -> int:
    if highlight_label is not None and highlight_label.strip():
        target = highlight_label.strip()
        if target in labels:
            return labels.index(target)
        raise ValueError(
            f"highlight_label {highlight_label!r} not found in categories: {labels}."
        )
    if "Ours" in labels:
        return labels.index("Ours")
    for idx, label in enumerate(labels):
        if label.strip().lower() == "ours":
            return idx
    ours_candidates = [
        idx
        for idx, label in enumerate(labels)
        if label.strip().lower().startswith(("ours ", "ours(", "ours-", "ours_"))
    ]
    if ours_candidates:
        sub_vals = values[ours_candidates]
        best_local = int(np.argmax(sub_vals) if higher_is_better else np.argmin(sub_vals))
        return ours_candidates[best_local]
    return int(np.argmax(values) if higher_is_better else np.argmin(values))


def plot_single_bar(
    labels: list[str],
    values: np.ndarray,
    errors: np.ndarray | None,
    config: dict[str, Any],
    highlight_label: str | None = None,
) -> plt.Figure:
    set_style(config, config["figure"]["figsize"])
    fig, ax = plt.subplots()
    c = config["colors"]
    bars_cfg = config["bars"]
    x = np.arange(len(labels))

    face_colors = [c["bar_gray_face"]] * len(labels)
    edge_colors = [c["bar_gray_edge"]] * len(labels)
    if len(labels) > 0:
        highlight_index = resolve_single_highlight_index(
            labels, values, highlight_label, config["best_star"]["higher_is_better"]
        )
        face_colors[highlight_index] = bars_cfg["highlight_color"]
        edge_colors[highlight_index] = bars_cfg["highlight_color"]
    if bars_cfg["edge_color"] is not None:
        edge_colors = [bars_cfg["edge_color"]] * len(labels)

    yerr = errors if config["errorbar"]["enabled"] else None
    bars = ax.bar(
        x,
        values,
        yerr=yerr,
        width=bars_cfg["bar_width"],
        color=[bar_fill_rgba(color, bars_cfg["face_alpha"], bars_cfg["knockout_white"]) for color in face_colors],
        edgecolor=[rgba(color, bars_cfg["edge_alpha"]) for color in edge_colors],
        linewidth=bars_cfg["edge_width"],
        error_kw=error_kw(config),
        zorder=3,
    )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=config["axis"]["x_tick_rotation"])
    data_span = apply_axis_style(
        ax, values, errors, config, value_labels=config["value_labels"]["enabled"]
    )
    texts = []
    if config["value_labels"]["enabled"]:
        texts = add_value_labels(ax, bars, values, errors, data_span, config)
    stars_meta: list[tuple[float, float, float]] = []
    star_colors_used: list[str] = []
    if config["best_star"]["enabled"] and len(values) > 0:
        best_idx = int(np.argmax(values) if config["best_star"]["higher_is_better"] else np.argmin(values))
        err_val = float(errors[best_idx]) if (errors is not None and config["errorbar"]["enabled"]) else 0.0
        label_offset = config["value_labels"]["offset_fraction"] * data_span if config["value_labels"]["enabled"] else 0.0
        anchor_y = float(values[best_idx]) + err_val + label_offset
        bar_center_x = float(bars[best_idx].get_x() + bars[best_idx].get_width() / 2)
        used_fill, total_pts = add_best_star_marker(
            ax,
            bar_center_x,
            anchor_y,
            face_colors[best_idx],
            config,
            above_label=config["value_labels"]["enabled"],
        )
        star_colors_used.append(used_fill)
        stars_meta.append((bar_center_x, anchor_y, total_pts))
    star_cfg = config["best_star"]
    if star_cfg["enabled"] and star_cfg["label"]:
        proxy = StarLegendProxy(
            colors=list(dict.fromkeys(star_colors_used)),
            inner_r=star_cfg["inner_ratio"],
            face_alpha=star_cfg["face_alpha"],
            edge_color=star_cfg["edge_color"],
            edge_alpha=star_cfg["edge_alpha"],
            edge_width=star_cfg["edge_width"],
        )
        ax.legend(
            [proxy],
            [star_cfg["label"]],
            loc=config["legend"]["loc"],
            frameon=config["legend"]["frameon"],
            handler_map={StarLegendProxy: StarLegendHandler()},
            handlelength=1.6,
        )
    apply_text(ax, config)
    if config["figure"]["tight_layout"]:
        fig.tight_layout()
    reserve_space_for_labels(ax, texts, config, stars=stars_meta)
    return fig


def plot_grouped_bar(
    group_labels: list[str],
    series_names: list[str],
    values: np.ndarray,
    errors: np.ndarray | None,
    config: dict[str, Any],
) -> plt.Figure:
    set_style(config, config["figure"]["grouped_figsize"])
    fig, ax = plt.subplots()
    bars_cfg = config["bars"]
    legend_cfg = config["legend"]
    n_groups, n_series = values.shape
    x = np.arange(n_groups)
    bar_width = bars_cfg["group_width"] / n_series
    offsets = (np.arange(n_series) - (n_series - 1) / 2) * bar_width
    palette = bars_cfg["palette"]

    for j, name in enumerate(series_names):
        yerr = None
        if errors is not None and config["errorbar"]["enabled"]:
            yerr = errors[:, j]
        color = palette[j % len(palette)]
        edge_color = bars_cfg["edge_color"] if bars_cfg["edge_color"] is not None else color
        ax.bar(
            x + offsets[j],
            values[:, j],
            yerr=yerr,
            width=bar_width * bars_cfg["group_bar_scale"],
            label=name,
            color=bar_fill_rgba(color, bars_cfg["face_alpha"], bars_cfg["knockout_white"]),
            edgecolor=rgba(edge_color, bars_cfg["edge_alpha"]),
            linewidth=bars_cfg["grouped_edge_width"],
            error_kw=error_kw(config),
            zorder=3,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(group_labels, rotation=config["axis"]["x_tick_rotation"])
    apply_axis_style(ax, values, errors, config, value_labels=False)
    stars_meta: list[tuple[float, float, float]] = []
    star_colors_used: list[str] = []
    if config["best_star"]["enabled"] and n_groups > 0 and n_series > 0:
        for g in range(n_groups):
            best_j = int(
                np.argmax(values[g, :])
                if config["best_star"]["higher_is_better"]
                else np.argmin(values[g, :])
            )
            err_val = float(errors[g, best_j]) if (errors is not None and config["errorbar"]["enabled"]) else 0.0
            anchor_y = float(values[g, best_j]) + err_val
            x_pos = float(x[g] + offsets[best_j])
            win_color = palette[best_j % len(palette)]
            used_fill, total_pts = add_best_star_marker(
                ax, x_pos, anchor_y, win_color, config, above_label=False, grouped=True
            )
            if used_fill not in star_colors_used:
                star_colors_used.append(used_fill)
            stars_meta.append((x_pos, anchor_y, total_pts))
    apply_text(ax, config)
    if legend_cfg["enabled"]:
        handles, labels_list = ax.get_legend_handles_labels()
        star_cfg = config["best_star"]
        handler_map: dict[Any, Any] = {}
        if star_cfg["enabled"] and star_cfg["label"]:
            # Order green left, burgundy right when both appear
            ordered = sorted(star_colors_used, key=lambda c_hex: 0 if c_hex == "#004E51" else 1)
            proxy = StarLegendProxy(
                colors=ordered,
                inner_r=star_cfg["inner_ratio"],
                face_alpha=star_cfg["face_alpha"],
                edge_color=star_cfg["edge_color"],
                edge_alpha=star_cfg["edge_alpha"],
                edge_width=star_cfg["edge_width"],
            )
            handles.append(proxy)
            labels_list.append(star_cfg["label"])
            handler_map[StarLegendProxy] = StarLegendHandler()
        ncol = legend_cfg["ncol"] or min(len(handles), 6)
        ax.legend(
            handles,
            labels_list,
            loc=legend_cfg["grouped_loc"],
            bbox_to_anchor=tuple(legend_cfg["grouped_bbox_to_anchor"]),
            ncol=ncol,
            columnspacing=legend_cfg["columnspacing"],
            handler_map=handler_map,
        )
    if config["figure"]["tight_layout"]:
        fig.tight_layout()
    reserve_space_for_labels(ax, [], config, stars=stars_meta)
    return fig


def save_figure(fig: plt.Figure, output: Path, pdf: bool, config: dict[str, Any]) -> list[Path]:
    if output.suffix == "":
        output = output.with_suffix(".png")
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, transparent=config["output"]["transparent"])
    saved = [output]
    if pdf:
        pdf_path = output.parent.parent / "pdf" / output.with_suffix(".pdf").name
        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(pdf_path, transparent=config["output"]["transparent"])
        saved.append(pdf_path)
    return saved


def parse_single(records: list[dict[str, Any]], label_col: str, value_col: str, error_col: str | None):
    labels = []
    values = []
    errors = [] if error_col else None
    for number, row in enumerate(records, 2):
        label = str(row.get(label_col, "")).strip()
        value = to_float(row.get(value_col))
        if not label or not math.isfinite(value):
            raise ValueError(f"Row {number}: missing label or invalid {value_col}.")
        if label in labels:
            raise ValueError(f"Row {number}: duplicate category {label!r}.")
        labels.append(label)
        values.append(value)
        if error_col and errors is not None:
            error = to_float(row.get(error_col))
            if not math.isfinite(error) or error < 0:
                raise ValueError(f"Row {number}: invalid nonnegative {error_col}.")
            errors.append(error)
    return labels, np.asarray(values, dtype=float), None if errors is None else np.asarray(errors)


def parse_grouped(
    records: list[dict[str, Any]],
    group_col: str,
    series_col: str,
    value_col: str,
    error_col: str | None,
):
    groups = list(dict.fromkeys(str(row.get(group_col, "")).strip() for row in records))
    series = list(dict.fromkeys(str(row.get(series_col, "")).strip() for row in records))
    values = np.full((len(groups), len(series)), np.nan)
    errors = np.full((len(groups), len(series)), np.nan) if error_col else None
    group_index = {name: i for i, name in enumerate(groups)}
    series_index = {name: i for i, name in enumerate(series)}
    for number, row in enumerate(records, 2):
        group = str(row.get(group_col, "")).strip()
        name = str(row.get(series_col, "")).strip()
        value = to_float(row.get(value_col))
        if not group or not name or not math.isfinite(value):
            raise ValueError(f"Row {number}: missing group/series or invalid {value_col}.")
        i = group_index[group]
        j = series_index[name]
        if math.isfinite(values[i, j]):
            raise ValueError(f"Row {number}: duplicate group/series pair ({group!r}, {name!r}).")
        values[i, j] = value
        if error_col and errors is not None:
            error = to_float(row.get(error_col))
            if not math.isfinite(error) or error < 0:
                raise ValueError(f"Row {number}: invalid nonnegative {error_col}.")
            errors[i, j] = error
    missing = np.argwhere(np.isnan(values))
    if len(missing):
        examples = ", ".join(f"({groups[i]!r}, {series[j]!r})" for i, j in missing[:5])
        raise ValueError(f"Missing group/series combinations: {examples}.")
    return groups, series, values, errors


def write_bundle(
    output: Path, config: dict[str, Any], rows: list[dict[str, Any]], fields: list[str],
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
    parser = argparse.ArgumentParser(description="Plot scientific single or grouped bar charts.")
    parser.add_argument("input", type=Path, nargs="?", help="CSV, TSV, or JSON table.")
    parser.add_argument("--mode", choices=["single", "grouped"], default=None)
    parser.add_argument("--config", type=Path, default=None, help="Optional JSON/YAML config.")
    parser.add_argument("--label-column", default=None, help="Category label column for single mode.")
    parser.add_argument("--group-column", default=None, help="Group/category column for grouped mode.")
    parser.add_argument("--series-column", default=None, help="Series column for grouped mode.")
    parser.add_argument("--value-column", default=None, help="Metric value column.")
    parser.add_argument("--error-column", default=None, help="Optional symmetric error column.")
    parser.add_argument(
        "--highlight-label",
        default=None,
        help="Single-mode label to highlight in #971B49 (defaults to 'Ours' if present, else the optimal bar).",
    )
    parser.add_argument("--title", default=None)
    parser.add_argument("--xlabel", default=None)
    parser.add_argument("--ylabel", default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--bundle-dir", type=Path, help="Bundle root for data/config/code and png/, pdf/ images; --output supplies the basename.")
    parser.add_argument("--pdf", action="store_true", default=None, help="Also save a companion PDF.")
    parser.add_argument("--no-value-labels", action="store_true")
    parser.add_argument("--no-best-star", action="store_true")
    parser.add_argument("--no-legend", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = deep_merge(DEFAULT_CONFIG, load_config(args.config))
    validate_config(config)
    data = config["data"]
    for key in ("mode", "label_column", "group_column", "series_column", "value_column", "error_column", "highlight_label"):
        if getattr(args, key) is not None:
            data[key] = getattr(args, key)
    if not data["mode"] or not data["value_column"]:
        raise ValueError("Specify --mode and --value-column (or set data.mode and data.value_column in config).")
    input_path = args.input or (Path(data["input"]) if data["input"] else None)
    if input_path is None:
        raise ValueError("Provide an input file or set data.input in config.")
    if args.input is None and args.config and not input_path.is_absolute():
        input_path = args.config.parent / input_path
    output = resolve_output(args, config, "bar_chart.png")
    pdf = config["output"]["pdf"] if args.pdf is None else args.pdf
    config["output"]["pdf"] = pdf
    if data["source"] is None:
        data["source"] = str(input_path.resolve())
    if args.title:
        config["text"]["title"] = args.title
    if args.xlabel:
        config["text"]["xlabel"] = args.xlabel
    if args.ylabel:
        config["text"]["ylabel"] = args.ylabel
    if args.no_value_labels:
        config["value_labels"]["enabled"] = False
    if args.no_best_star:
        config["best_star"]["enabled"] = False
    if args.no_legend:
        config["legend"]["enabled"] = False

    validate_config(config)
    records = load_records(input_path)
    if not records:
        raise ValueError(f"No records found in {input_path}")

    if data["mode"] == "single":
        if not data["label_column"]:
            raise ValueError("--label-column is required for single mode.")
        if input_path.resolve() == (output.parent.parent / f"{output.stem}_data.csv").resolve() and (
            data["label_column"], data["value_column"], data["error_column"]
        ) not in {("category", "value", None), ("category", "value", "error")}:
            raise ValueError("Input conflicts with the chart-ready data path; choose a different --output name.")
        labels, values, errors = parse_single(
            records, data["label_column"], data["value_column"], data["error_column"]
        )
        fig = plot_single_bar(labels, values, errors, config, data["highlight_label"])
        rows = [
            {"category": label, "value": repr(float(value)), "error": "" if errors is None else repr(float(errors[i]))}
            for i, (label, value) in enumerate(zip(labels, values))
        ]
        fields = ["category", "value", "error"]
        data.update(label_column="category", value_column="value", error_column="error" if errors is not None else None)
    else:
        if data["mode"] != "grouped":
            raise ValueError(f"Unsupported mode: {data['mode']}")
        if not data["group_column"] or not data["series_column"]:
            raise ValueError("--group-column and --series-column are required for grouped mode.")
        if input_path.resolve() == (output.parent.parent / f"{output.stem}_data.csv").resolve() and (
            data["group_column"], data["series_column"], data["value_column"], data["error_column"]
        ) not in {("group", "series", "value", None), ("group", "series", "value", "error")}:
            raise ValueError("Input conflicts with the chart-ready data path; choose a different --output name.")
        groups, series, values, errors = parse_grouped(
            records,
            data["group_column"], data["series_column"], data["value_column"], data["error_column"],
        )
        fig = plot_grouped_bar(groups, series, values, errors, config)
        rows = [
            {"group": group, "series": name, "value": repr(float(values[i, j])), "error": "" if errors is None else repr(float(errors[i, j]))}
            for i, group in enumerate(groups) for j, name in enumerate(series)
        ]
        fields = ["group", "series", "value", "error"]
        data.update(group_column="group", series_column="series", value_column="value", error_column="error" if errors is not None else None)

    saved = save_figure(fig, output, pdf, config)
    plt.close(fig)
    data["input"] = str(input_path.resolve())
    saved.extend(write_bundle(output, config, rows, fields, args.config))
    for path in saved:
        print(f"[SUCCESS] {path}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        raise SystemExit(f"[FAIL] {exc}") from exc
