#!/usr/bin/env python3
"""Plot accuracy-latency Pareto frontier bubble scatter charts with non-piercing markers."""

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
    import matplotlib.pyplot as plt
    import matplotlib.ticker as mticker
    import numpy as np
except ModuleNotFoundError as exc:
    missing = exc.name or "required plotting package"
    raise SystemExit(
        f"Missing Python dependency: {missing}. Run this script with a Python "
        "environment that includes matplotlib and numpy."
    ) from exc


FAMILY_PRESETS: list[dict[str, Any]] = [
    {"face": "#971B49", "edge": "#283236", "line": "#971B49", "marker": "o", "frontier": True},
    {"face": "#004E51", "edge": "#283236", "line": "#004E51", "marker": "s", "frontier": False},
    {"face": "#4C79A2", "edge": "#283236", "line": "#4C79A2", "marker": "D", "frontier": False},
    {"face": "#7FB1B1", "edge": "#283236", "line": "#7FB1B1", "marker": "^", "frontier": False},
    {"face": "#BE8747", "edge": "#283236", "line": "#BE8747", "marker": "P", "frontier": False},
    {"face": "#80587E", "edge": "#283236", "line": "#80587E", "marker": "v", "frontier": False},
]


DEFAULT_CONFIG: dict[str, Any] = {
    "data": {
        "input": None,
        "source": None,
        "label_column": "model",
        "family_column": "family",
        "x_column": "latency_ms",
        "y_column": "score",
        "size_column": "bubble_area",
        "frontier_family": "Ours",
    },
    "figure": {
        "figsize": [7.0, 4.6],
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
        "frontier_label": "#971B49",
        "other_label": "#354549",
    },
    "families": {},
    "scatter": {
        "face_alpha": 0.52,
        "knockout_white": True,
        "edge_alpha": 0.95,
        "edge_width": 1.55,
        "area_scale": 0.52,
        "default_area": 200.0,
        "frontier_line_alpha": 0.78,
        "frontier_linewidth": 2.1,
    },
    "annotations": {
        "enabled": True,
        "fontsize": 9.0,
        "default_frontier_offset": [-4.0, 0.55],
        "default_other_offset": [0.85, -0.75],
        "offsets": {
            "Ours-Small": [0.85, -0.55],
            "Ours-Base": [-4.6, 0.55],
            "Ours-Large": [0.85, 0.35],
        },
    },
    "axis": {
        "target_x_ticks": 7,
        "target_y_ticks": 6,
        "minor_subdivisions": 2,
        "x_margin_low": 0.13,
        "x_margin_high": 0.16,
        "y_margin_low": 0.14,
        "y_margin_high": 0.18,
        "xlim": None,
        "ylim": None,
        "grid_major_alpha": 0.80,
        "grid_minor_alpha": 0.34,
        "grid_major_width": 0.75,
        "grid_minor_width": 0.50,
        "grid_linestyle": "--",
    },
    "legend": {
        "enabled": True,
        "loc": "lower right",
        "frameon": False,
        "markerscale": 0.72,
        "labelspacing": 0.45,
        "ncol": None,
    },
    "text": {
        "title": "Accuracy-Latency Pareto Frontier",
        "xlabel": "Decoding Latency (ms / token, lower is better)",
        "ylabel": "Average Benchmark Score (%)",
    },
    "output": {
        "filename": "pareto_frontier.png",
        "bundle_dir": None,
        "pdf": False,
        "pad_inches": 0.04,
    },
}

INTEGER_FIELDS = {
    "figure.dpi",
    "axis.target_x_ticks",
    "axis.target_y_ticks",
    "axis.minor_subdivisions",
}
POSITIVE_FIELDS = {
    "figure.spine_width",
    "font.size",
    "font.title_size",
    "font.label_size",
    "font.tick_size",
    "font.legend_size",
    "scatter.area_scale",
    "scatter.default_area",
    "annotations.fontsize",
    "legend.markerscale",
}
NONNEGATIVE_FIELDS = {
    "scatter.edge_width",
    "scatter.frontier_linewidth",
    "axis.x_margin_low",
    "axis.x_margin_high",
    "axis.y_margin_low",
    "axis.y_margin_high",
    "axis.grid_major_width",
    "axis.grid_minor_width",
    "legend.labelspacing",
    "output.pad_inches",
}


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


def deep_merge(base: dict[str, Any], override: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in override.items():
        path = f"{prefix}.{key}" if prefix else str(key)
        if path in {"families", "annotations.offsets"}:
            if not isinstance(value, dict):
                raise ValueError(f"{path}: expected an object/mapping.")
            result[key] = copy.deepcopy(value)
            continue
        if key not in base:
            raise ValueError(f"Unknown config field: {path}")
        if isinstance(base[key], dict):
            if not isinstance(value, dict):
                raise ValueError(f"{path}: expected an object/mapping.")
            result[key] = deep_merge(base[key], value, path)
        else:
            result[key] = value
    return result


def validate_families(families: Any) -> None:
    if not isinstance(families, dict):
        raise ValueError("families: expected an object/mapping.")
    allowed = {"face", "edge", "line", "marker", "frontier"}
    for name, spec in families.items():
        prefix = f"families.{name}"
        if not isinstance(spec, dict):
            raise ValueError(f"{prefix}: expected an object/mapping.")
        unknown = set(spec.keys()) - allowed
        if unknown:
            raise ValueError(f"Unknown config field: {prefix}.{sorted(unknown)[0]}")
        for ckey in ("face", "edge", "line"):
            if ckey in spec and spec[ckey] is not None and not mcolors.is_color_like(spec[ckey]):
                raise ValueError(f"{prefix}.{ckey}: expected a Matplotlib color.")
        if "marker" in spec:
            try:
                mpl.markers.MarkerStyle(spec["marker"])
            except (ValueError, TypeError) as exc:
                raise ValueError(f"{prefix}.marker: invalid marker.") from exc
        if "frontier" in spec and not isinstance(spec["frontier"], bool):
            raise ValueError(f"{prefix}.frontier: expected a boolean.")


def validate_offsets(offsets: Any) -> None:
    if not isinstance(offsets, dict):
        raise ValueError("annotations.offsets: expected an object/mapping.")
    for label, pair in offsets.items():
        if (
            not isinstance(pair, list)
            or len(pair) != 2
            or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in pair)
        ):
            raise ValueError(f"annotations.offsets.{label}: expected a two-number list.")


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
            if path == "families":
                validate_families(value)
                continue
            if path == "annotations.offsets":
                validate_offsets(value)
                continue
            if isinstance(default, dict):
                visit(value, default, path)
            elif path in {"axis.xlim", "axis.ylim"}:
                if value is not None:
                    pair(path, value)
                    if value[0] >= value[1]:
                        fail(path, "limits must be strictly increasing.")
            elif path in {"annotations.default_frontier_offset", "annotations.default_other_offset"}:
                pair(path, value)
            elif path == "legend.ncol":
                if value is not None and (type(value) is not int or value < 1):
                    fail(path, "expected a positive integer or null.")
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
            elif default is None or path in {"data.size_column", "data.frontier_family"}:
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
    if config["legend"]["loc"] not in mpl.legend.Legend.codes:
        fail("legend.loc", "unknown legend location.")
    for req in ("label_column", "family_column", "x_column", "y_column"):
        if not config["data"][req] or not config["data"][req].strip():
            fail(f"data.{req}", "expected a nonempty column name.")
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


def parse_points(
    fields: list[str],
    records: list[dict[str, Any]],
    config: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    data_cfg = config["data"]
    l_col = data_cfg["label_column"]
    f_col = data_cfg["family_column"]
    x_col = data_cfg["x_column"]
    y_col = data_cfg["y_column"]
    s_col = data_cfg["size_column"]
    for req in (l_col, f_col, x_col, y_col):
        if req not in fields:
            raise ValueError(f"Missing required column {req!r} in {fields!r}.")

    points: list[dict[str, Any]] = []
    seen_labels: set[str] = set()
    for num, row in enumerate(records, 2):
        label = str(row.get(l_col, "")).strip()
        fam = str(row.get(f_col, "")).strip()
        xv = to_float(row.get(x_col))
        yv = to_float(row.get(y_col))
        if not label or not fam or not math.isfinite(xv) or not math.isfinite(yv):
            raise ValueError(f"Row {num}: invalid label, family, {x_col}, or {y_col}.")
        if label in seen_labels:
            raise ValueError(f"Row {num}: duplicate point label {label!r}.")
        seen_labels.add(label)
        if s_col and s_col in fields and str(row.get(s_col, "")).strip() != "":
            area = to_float(row.get(s_col))
            if not math.isfinite(area) or area <= 0:
                raise ValueError(f"Row {num}: invalid positive {s_col}.")
        else:
            area = float(config["scatter"]["default_area"])
        points.append({"label": label, "family": fam, "x": xv, "y": yv, "area": area})

    families_order = list(dict.fromkeys(p["family"] for p in points))
    configured = copy.deepcopy(config["families"])
    resolved_families: dict[str, dict[str, Any]] = {}
    if configured:
        # Preserve configured family order first, then append any extra data families
        ordered_names = [k for k in configured.keys() if k in families_order] + [
            f for f in families_order if f not in configured
        ]
    else:
        # Put frontier_family first if present
        ff = data_cfg["frontier_family"]
        ordered_names = ([ff] if ff in families_order else []) + [
            f for f in families_order if f != ff
        ]

    for idx, fam_name in enumerate(ordered_names):
        preset = copy.deepcopy(FAMILY_PRESETS[idx % len(FAMILY_PRESETS)])
        if not configured and data_cfg["frontier_family"] is not None:
            preset["frontier"] = fam_name == data_cfg["frontier_family"]
        user_spec = configured.get(fam_name, {})
        preset.update(user_spec)
        preset.setdefault("line", preset["face"])
        resolved_families[fam_name] = preset

    return points, resolved_families


def render_pareto_frontier(
    points: list[dict[str, Any]],
    families: dict[str, dict[str, Any]],
    config: dict[str, Any],
) -> plt.Figure:
    fig_cfg = config["figure"]
    font_cfg = config["font"]
    colors_cfg = config["colors"]
    sc_cfg = config["scatter"]
    ann_cfg = config["annotations"]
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
    all_x = np.array([p["x"] for p in points], dtype=float)
    all_y = np.array([p["y"] for p in points], dtype=float)
    x_span = max(float(np.ptp(all_x)), 1.0)
    y_span = max(float(np.ptp(all_y)), 1.0)

    for fam_name, fam_style in families.items():
        subset = [p for p in points if p["family"] == fam_name]
        if not subset:
            continue
        xs = [p["x"] for p in subset]
        ys = [p["y"] for p in subset]
        areas = [p["area"] * sc_cfg["area_scale"] for p in subset]
        is_frontier = bool(fam_style.get("frontier", False))

        if is_frontier and len(subset) >= 2:
            paired = sorted(zip(xs, ys))
            ax.plot(
                [pt[0] for pt in paired],
                [pt[1] for pt in paired],
                color=rgba(fam_style.get("line", fam_style["face"]), sc_cfg["frontier_line_alpha"]),
                linewidth=sc_cfg["frontier_linewidth"],
                linestyle="-",
                zorder=3,
            )

        fill_rgba = (
            tint_on_white(fam_style["face"], sc_cfg["face_alpha"])
            if sc_cfg["knockout_white"]
            else rgba(fam_style["face"], sc_cfg["face_alpha"])
        )
        ax.scatter(
            xs,
            ys,
            s=areas,
            marker=fam_style["marker"],
            facecolor=fill_rgba,
            edgecolor=rgba(fam_style["edge"], sc_cfg["edge_alpha"]),
            linewidths=sc_cfg["edge_width"],
            label=fam_name,
            zorder=4 if is_frontier else 3.4,
        )

        if ann_cfg["enabled"]:
            for p in subset:
                if p["label"] in ann_cfg["offsets"]:
                    dx, dy = ann_cfg["offsets"][p["label"]]
                elif is_frontier:
                    dx, dy = (
                        ann_cfg["default_frontier_offset"][0] * (x_span / 35.0),
                        ann_cfg["default_frontier_offset"][1] * (y_span / 14.0),
                    )
                else:
                    dx, dy = (
                        ann_cfg["default_other_offset"][0] * (x_span / 35.0),
                        ann_cfg["default_other_offset"][1] * (y_span / 14.0),
                    )
                ax.annotate(
                    p["label"],
                    xy=(p["x"], p["y"]),
                    xytext=(p["x"] + dx, p["y"] + dy),
                    fontsize=ann_cfg["fontsize"],
                    color=colors_cfg["frontier_label"] if is_frontier else colors_cfg["other_label"],
                    weight="bold" if is_frontier else "normal",
                    zorder=5,
                )

    if axis_cfg["xlim"] is not None:
        ax.set_xlim(axis_cfg["xlim"])
    else:
        ax.set_xlim(
            float(all_x.min()) - axis_cfg["x_margin_low"] * x_span,
            float(all_x.max()) + axis_cfg["x_margin_high"] * x_span,
        )
    if axis_cfg["ylim"] is not None:
        ax.set_ylim(axis_cfg["ylim"])
    else:
        ax.set_ylim(
            float(all_y.min()) - axis_cfg["y_margin_low"] * y_span,
            float(all_y.max()) + axis_cfg["y_margin_high"] * y_span,
        )

    ax.xaxis.set_major_locator(mticker.MaxNLocator(nbins=axis_cfg["target_x_ticks"]))
    ax.yaxis.set_major_locator(mticker.MaxNLocator(nbins=axis_cfg["target_y_ticks"]))
    ax.xaxis.set_minor_locator(mticker.AutoMinorLocator(axis_cfg["minor_subdivisions"]))
    ax.yaxis.set_minor_locator(mticker.AutoMinorLocator(axis_cfg["minor_subdivisions"]))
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

    if config["text"]["title"]:
        ax.set_title(config["text"]["title"])
    if config["text"]["xlabel"]:
        ax.set_xlabel(config["text"]["xlabel"])
    if config["text"]["ylabel"]:
        ax.set_ylabel(config["text"]["ylabel"])

    if config["legend"]["enabled"]:
        leg_cfg = config["legend"]
        legend_kwargs: dict[str, Any] = {
            "loc": leg_cfg["loc"],
            "markerscale": leg_cfg["markerscale"],
            "labelspacing": leg_cfg["labelspacing"],
        }
        if leg_cfg["ncol"] is not None:
            legend_kwargs["ncol"] = leg_cfg["ncol"]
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
        description="Plot accuracy-latency Pareto frontier bubble scatter charts."
    )
    parser.add_argument("input", type=Path, nargs="?", help="CSV, TSV, JSON, or JSONL table.")
    parser.add_argument("--config", type=Path, default=None, help="Optional JSON/YAML config.")
    parser.add_argument("--label-column", default=None)
    parser.add_argument("--family-column", default=None)
    parser.add_argument("--x-column", default=None)
    parser.add_argument("--y-column", default=None)
    parser.add_argument("--size-column", default=None)
    parser.add_argument("--frontier-family", default=None)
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
    parser.add_argument("--no-annotations", action="store_true")
    parser.add_argument("--no-legend", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = deep_merge(DEFAULT_CONFIG, load_config(args.config))
    validate_config(config)

    data = config["data"]
    for key in ("label_column", "family_column", "x_column", "y_column", "size_column", "frontier_family"):
        if getattr(args, key) is not None:
            data[key] = getattr(args, key)
    if args.title is not None:
        config["text"]["title"] = args.title
    if args.xlabel is not None:
        config["text"]["xlabel"] = args.xlabel
    if args.ylabel is not None:
        config["text"]["ylabel"] = args.ylabel
    if args.no_annotations:
        config["annotations"]["enabled"] = False
    if args.no_legend:
        config["legend"]["enabled"] = False

    validate_config(config)

    input_path = args.input or (Path(data["input"]) if data["input"] else None)
    if input_path is None:
        raise ValueError("Provide an input file or set data.input in config.")
    if args.input is None and args.config and not input_path.is_absolute():
        input_path = args.config.parent / input_path

    output = resolve_output(args, config, "pareto_frontier.png")
    pdf = config["output"]["pdf"] if args.pdf is None else args.pdf
    config["output"]["pdf"] = pdf
    if data["source"] is None:
        data["source"] = str(input_path.resolve())

    fields, records = load_records(input_path)
    if not records:
        raise ValueError(f"No records found in {input_path}")

    bundle_data_path = output.parent.parent / f"{output.stem}_data.csv"
    if input_path.resolve() == bundle_data_path.resolve() and (
        data["label_column"],
        data["family_column"],
        data["x_column"],
        data["y_column"],
    ) != ("point_label", "family", "x", "y"):
        raise ValueError("Input conflicts with the chart-ready data path; choose a different --output name.")

    points, resolved_families = parse_points(fields, records, config)
    fig = render_pareto_frontier(points, resolved_families, config)
    saved = save_figure(fig, output, pdf, config)
    plt.close(fig)

    canonical_fields = ["point_label", "family", "x", "y", "bubble_area"]
    canonical_rows = [
        {
            "point_label": p["label"],
            "family": p["family"],
            "x": repr(float(p["x"])),
            "y": repr(float(p["y"])),
            "bubble_area": repr(float(p["area"])),
        }
        for p in points
    ]

    data["input"] = str(input_path.resolve())
    data.update(
        label_column="point_label",
        family_column="family",
        x_column="x",
        y_column="y",
        size_column="bubble_area",
    )
    config["families"] = resolved_families
    saved.extend(write_bundle(output, config, canonical_rows, canonical_fields, args.config))
    for path in saved:
        print(f"[SUCCESS] {path}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        raise SystemExit(f"[FAIL] {exc}") from exc
