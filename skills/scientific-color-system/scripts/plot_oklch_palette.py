#!/usr/bin/env python3
"""Plot the Luojia Indigo-Green x CityU Burgundy OKLCH lightness & multi-series role map."""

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
import warnings
from pathlib import Path
from typing import Any

os.environ.setdefault(
    "MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "codex-matplotlib-cache")
)

try:
    import matplotlib as mpl

    mpl.use("Agg")

    import matplotlib.colors as mcolors
    import matplotlib.font_manager as mfm
    from matplotlib.offsetbox import AnnotationBbox, HPacker, TextArea
    import matplotlib.patheffects as patheffects
    import matplotlib.pyplot as plt
except ModuleNotFoundError as exc:
    missing = exc.name or "required plotting package"
    raise SystemExit(
        f"Missing Python dependency: {missing}. Run this script with a Python "
        "environment that includes matplotlib."
    ) from exc


BUILTIN_SWATCHES: list[dict[str, Any]] = [
    {
        "swatch_id": "teal-300",
        "axis_group": "teal",
        "hex": "#7FB1B1",
        "x_pos": 1.00,
        "oklch_l": 0.73,
        "size_pt": 13.5,
        "label_zh": "#7FB1B1 浅青雾",
        "label_en": "#7FB1B1 Celadon Mist",
        "text_color": "#283236",
        "align": "left",
        "dx_pt": 12.0,
        "dy_pt": -12.5,
        "is_primary": False,
    },
    {
        "swatch_id": "teal-700",
        "axis_group": "teal",
        "hex": "#02797C",
        "x_pos": 1.00,
        "oklch_l": 0.52,
        "size_pt": 13.0,
        "label_zh": "#02797C 中靛绿",
        "label_en": "#02797C Mid Teal",
        "text_color": "#4E5E62",
        "align": "left",
        "dx_pt": 12.0,
        "dy_pt": 0.0,
        "is_primary": False,
    },
    {
        "swatch_id": "teal-900",
        "axis_group": "teal",
        "hex": "#004E51",
        "x_pos": 1.00,
        "oklch_l": 0.39,
        "size_pt": 15.5,
        "label_zh": "#004E51 主深绿",
        "label_en": "#004E51 Primary Green",
        "text_color": "#004E51",
        "align": "left",
        "dx_pt": 13.0,
        "dy_pt": 3.0,
        "is_primary": True,
    },
    {
        "swatch_id": "slate-600",
        "axis_group": "bridge",
        "hex": "#4C79A2",
        "x_pos": 2.02,
        "oklch_l": 0.56,
        "size_pt": 13.0,
        "label_zh": "#4C79A2 蓝灰",
        "label_en": "#4C79A2 Harbour Slate",
        "text_color": "#3C6488",
        "align": "center",
        "dx_pt": 0.0,
        "dy_pt": 15.0,
        "is_primary": False,
    },
    {
        "swatch_id": "ochre-500",
        "axis_group": "bridge",
        "hex": "#BE8747",
        "x_pos": 2.50,
        "oklch_l": 0.67,
        "size_pt": 13.0,
        "label_zh": "#BE8747 暖金",
        "label_en": "#BE8747 Ginkgo Ochre",
        "text_color": "#9A6A31",
        "align": "center",
        "dx_pt": 0.0,
        "dy_pt": -17.0,
        "is_primary": False,
    },
    {
        "swatch_id": "plum-600",
        "axis_group": "bridge",
        "hex": "#80587E",
        "x_pos": 2.92,
        "oklch_l": 0.52,
        "size_pt": 13.0,
        "label_zh": "#80587E 暗梅",
        "label_en": "#80587E Bauhinia Plum",
        "text_color": "#6E496C",
        "align": "center",
        "dx_pt": 0.0,
        "dy_pt": -17.5,
        "is_primary": False,
    },
    {
        "swatch_id": "burgundy-300",
        "axis_group": "burgundy",
        "hex": "#CC95A1",
        "x_pos": 4.18,
        "oklch_l": 0.73,
        "size_pt": 13.5,
        "label_zh": "#CC95A1 浅粉雾",
        "label_en": "#CC95A1 Rosewater Mist",
        "text_color": "#8D4B5B",
        "align": "right",
        "dx_pt": -12.0,
        "dy_pt": -12.5,
        "is_primary": False,
    },
    {
        "swatch_id": "burgundy-600",
        "axis_group": "burgundy",
        "hex": "#AC2B5B",
        "x_pos": 4.18,
        "oklch_l": 0.52,
        "size_pt": 13.0,
        "label_zh": "#AC2B5B 中紫红",
        "label_en": "#AC2B5B Mid Crimson",
        "text_color": "#526266",
        "align": "right",
        "dx_pt": -12.0,
        "dy_pt": 0.0,
        "is_primary": False,
    },
    {
        "swatch_id": "burgundy-800",
        "axis_group": "burgundy",
        "hex": "#971B49",
        "x_pos": 4.18,
        "oklch_l": 0.43,
        "size_pt": 15.5,
        "label_zh": "#971B49 主紫红",
        "label_en": "#971B49 Primary Burgundy",
        "text_color": "#971B49",
        "align": "right",
        "dx_pt": -13.0,
        "dy_pt": -1.5,
        "is_primary": True,
    },
]


DEFAULT_CONFIG: dict[str, Any] = {
    "data": {
        "input": None,
        "source": None,
        "preset": "luojia-cityu",
    },
    "figure": {
        "figsize": [7.8, 4.35],
        "dpi": 300,
        "spine_width": 2.5,
        "transparent": True,
        "tight_layout": True,
    },
    "font": {
        "family": "sans-serif",
        "sans_serif": [
            "Arial",
            "Helvetica",
            "DejaVu Sans",
            "Noto Sans CJK SC",
            "PingFang SC",
            "Microsoft YaHei",
            "Droid Sans Fallback",
        ],
        "size": 11.0,
        "title_size": 13.0,
        "label_size": 10.5,
    },
    "colors": {
        "axis": "#283236",
        "grid": "#CFD9DA",
        "baseline": "#8FA1A4",
        "muted_text": "#4E5E62",
        "teal_pillar": "#004E51",
        "burgundy_pillar": "#971B49",
        "mist_connector": "#7FB1B1",
    },
    "diagram": {
        "lang": "zh",
        "lightness_levels": [0.73, 0.60, 0.48, 0.38],
        "pillar_alpha": 0.38,
        "pillar_width": 2.2,
        "node_edge_width": 1.85,
        "primary_edge_width": 2.3,
        "connector_width": 1.55,
    },
    "text": {
        "title": None,
        "title_zh": "OKLCH 明度梯度与多序列角色映射图",
        "title_en": "OKLCH Lightness Gradient & Multi-Series Role Map",
        "mist_axis_zh": "等明度浅雾对称轴 (置信阴影带 / 深色模式高亮)",
        "mist_axis_en": "Equal-Lightness Mist Axis (L=0.73 · ±1 SD Bands & Dark-Mode Accents)",
        "left_axis_zh": "珞珈靛绿轴 (198°)",
        "left_axis_en": "Luojia Teal Axis (198°)",
        "mid_axis_zh": "多序列过渡区",
        "mid_axis_en": "Multi-Series Bridge Trio",
        "right_axis_zh": "城大紫红轴 (4°)",
        "right_axis_en": "CityU Burgundy Axis (4°)",
    },
    "output": {
        "filename": "oklch_palette_map.png",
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
    "font.label_size",
    "diagram.pillar_width",
    "diagram.node_edge_width",
    "diagram.primary_edge_width",
    "diagram.connector_width",
}
NONNEGATIVE_FIELDS = {"output.pad_inches"}
ENUM_FIELDS = {"diagram.lang": ("zh", "en"), "data.preset": (None, "luojia-cityu")}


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

    def visit(values: dict[str, Any], defaults: dict[str, Any], prefix: str = "") -> None:
        for key, default in defaults.items():
            path = f"{prefix}.{key}" if prefix else key
            value = values[key]
            if isinstance(default, dict):
                visit(value, default, path)
            elif path == "diagram.lightness_levels":
                if (
                    not isinstance(value, list)
                    or len(value) < 2
                    or any(
                        isinstance(v, bool)
                        or not isinstance(v, (int, float))
                        or not (0.0 < float(v) < 1.0)
                        for v in value
                    )
                ):
                    fail(path, "expected a list of at least two lightness numbers in (0, 1).")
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
            elif default is None or path == "data.preset":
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


def to_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"true", "1", "yes"}:
        return True
    if text in {"false", "0", "no", ""}:
        return False
    raise ValueError(f"Invalid boolean value {value!r}.")


CANONICAL_FIELDS = [
    "swatch_id",
    "axis_group",
    "hex",
    "x_pos",
    "oklch_l",
    "size_pt",
    "label_zh",
    "label_en",
    "text_color",
    "align",
    "dx_pt",
    "dy_pt",
    "is_primary",
]


def load_swatches(path: Path) -> tuple[list[str], list[dict[str, Any]]]:
    suffix = path.suffix.lower()
    if suffix == ".json":
        records = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(records, list) or not records:
            raise ValueError(f"Expected a nonempty list of swatch objects in {path}.")
        fields = list(dict.fromkeys(k for r in records for k in r.keys()))
    else:
        delimiter = "\t" if suffix == ".tsv" else ","
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle, delimiter=delimiter)
            fields = list(reader.fieldnames or [])
            records = list(reader)
    if not records:
        raise ValueError(f"No swatches found in {path}.")

    parsed: list[dict[str, Any]] = []
    for num, row in enumerate(records, 2):
        sid = str(row.get("swatch_id") or row.get("id") or f"swatch-{num - 1}").strip()
        grp = str(row.get("axis_group") or row.get("group") or "bridge").strip()
        hex_c = str(row.get("hex", "")).strip()
        xv = to_float(row.get("x_pos", row.get("x")))
        lv = to_float(row.get("oklch_l", row.get("l")))
        if not hex_c or not mcolors.is_color_like(hex_c) or not math.isfinite(xv) or not (0.0 < lv < 1.0):
            raise ValueError(f"Row {num}: invalid hex, x_pos, or oklch_l.")
        sz = to_float(row.get("size_pt", 13.0))
        if not math.isfinite(sz) or sz <= 0:
            raise ValueError(f"Row {num}: invalid positive size_pt.")
        label_zh = str(row.get("label_zh") or row.get("label") or hex_c).strip()
        label_en = str(row.get("label_en") or row.get("label") or hex_c).strip()
        text_color = str(row.get("text_color") or "#283236").strip()
        if not mcolors.is_color_like(text_color):
            raise ValueError(f"Row {num}: invalid text_color {text_color!r}.")
        align = str(row.get("align") or "left").strip()
        if align not in {"left", "center", "right"}:
            raise ValueError(f"Row {num}: align must be left, center, or right.")
        dx = to_float(row.get("dx_pt", 10.0))
        dy = to_float(row.get("dy_pt", 0.0))
        if not math.isfinite(dx) or not math.isfinite(dy):
            raise ValueError(f"Row {num}: invalid dx_pt or dy_pt.")
        prim = to_bool(row.get("is_primary", False))
        parsed.append(
            {
                "swatch_id": sid,
                "axis_group": grp,
                "hex": hex_c,
                "x_pos": xv,
                "oklch_l": lv,
                "size_pt": sz,
                "label_zh": label_zh,
                "label_en": label_en,
                "text_color": text_color,
                "align": align,
                "dx_pt": dx,
                "dy_pt": dy,
                "is_primary": prim,
            }
        )
    return fields, parsed


CJK_RUN_RE = re.compile(
    r"([\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]+|[^\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]+)"
)


def find_cjk_font_path() -> Path | None:
    """Locate an installed system CJK TrueType/OpenType font file if present."""
    candidate_paths = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    ]
    for raw_path in candidate_paths:
        p = Path(raw_path)
        if p.exists():
            return p
    return None


def draw_mixed_label(
    ax: plt.Axes,
    xy: tuple[float, float],
    text: str,
    *,
    latin_family: list[str],
    cjk_font_path: Path | None,
    fontsize: float,
    color: str,
    weight: str = "bold",
    ha: str = "center",
    va: str = "center",
    offset_pts: tuple[float, float] = (0.0, 0.0),
    xycoords: str = "data",
    zorder: float = 5,
) -> None:
    """Render mixed Latin + CJK text without missing glyphs across both PNG and Type-42 PDF."""
    runs = [seg for seg in CJK_RUN_RE.findall(text) if seg]
    has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in text)
    if not has_cjk or cjk_font_path is None:
        ax.annotate(
            text,
            xy=xy,
            xycoords=xycoords,
            xytext=offset_pts,
            textcoords="offset points",
            ha=ha,
            va=va,
            fontsize=fontsize,
            color=color,
            weight=weight,
            zorder=zorder,
        )
        return

    box_align_x = {"left": 0.0, "center": 0.5, "right": 1.0}[ha]
    box_align_y = {"bottom": 0.0, "center": 0.5, "top": 1.0}[va]
    areas: list[TextArea] = []
    for seg in runs:
        seg_is_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in seg)
        if seg_is_cjk:
            fp = mfm.FontProperties(fname=str(cjk_font_path), size=fontsize)
            props: dict[str, Any] = {"color": color, "fontproperties": fp}
            if weight in {"bold", "semibold"}:
                props["path_effects"] = [
                    patheffects.withStroke(linewidth=0.35, foreground=color)
                ]
            areas.append(TextArea(seg, textprops=props))
        else:
            fp = mfm.FontProperties(family=latin_family, size=fontsize, weight=weight)
            props = {"color": color, "fontproperties": fp}
            areas.append(TextArea(seg, textprops=props))

    packed = areas[0] if len(areas) == 1 else HPacker(children=areas, align="baseline", pad=0, sep=0)
    ab = AnnotationBbox(
        packed,
        xy,
        xybox=offset_pts,
        xycoords=xycoords,
        boxcoords="offset points",
        box_alignment=(box_align_x, box_align_y),
        frameon=False,
        pad=0.0,
        zorder=zorder,
    )
    ax.add_artist(ab)


def render_oklch_map(swatches: list[dict[str, Any]], config: dict[str, Any]) -> plt.Figure:
    fig_cfg = config["figure"]
    font_cfg = config["font"]
    colors_cfg = config["colors"]
    diag_cfg = config["diagram"]
    text_cfg = config["text"]
    lang = diag_cfg["lang"]
    transparent = bool(fig_cfg["transparent"])
    face = "none" if transparent else "white"
    installed_names = {f.name for f in mfm.fontManager.ttflist}
    latin_sans = [
        f
        for f in font_cfg["sans_serif"]
        if f in installed_names and f not in {"Droid Sans Fallback"}
    ] or ["DejaVu Sans"]
    cjk_path = find_cjk_font_path() if lang == "zh" else None

    mpl.rcParams.update(
        {
            "font.family": font_cfg["family"],
            "font.sans-serif": latin_sans,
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
            "axes.titlecolor": colors_cfg["axis"],
            "axes.titlesize": font_cfg["title_size"],
        }
    )

    fig, ax = plt.subplots()
    levels = sorted([float(v) for v in diag_cfg["lightness_levels"]], reverse=True)
    l_top = max(levels[0], max(s["oklch_l"] for s in swatches))
    l_bot = min(levels[-1], min(s["oklch_l"] for s in swatches))

    x_vals = [s["x_pos"] for s in swatches]
    x_min_data, x_max_data = min(x_vals), max(x_vals)
    grid_x0 = x_min_data - 0.34
    grid_x1 = x_max_data + 0.42

    # Reference Lightness Gridlines + Left Labels
    for idx, lv in enumerate(levels):
        is_base = idx == len(levels) - 1
        ax.plot(
            [grid_x0, grid_x1],
            [lv, lv],
            color=colors_cfg["baseline"] if is_base else colors_cfg["grid"],
            linestyle="-" if is_base else (0, (4, 4)),
            linewidth=1.45 if is_base else 0.95,
            zorder=1,
        )
        ax.text(
            grid_x0 - 0.06,
            lv,
            f"L={lv:.2f}",
            ha="right",
            va="center",
            fontsize=font_cfg["label_size"],
            color=colors_cfg["muted_text"],
            weight="bold" if is_base else "normal",
        )

    # Vertical Pillars for Teal and Burgundy groups
    teal_nodes = [s for s in swatches if s["axis_group"] == "teal"]
    burg_nodes = [s for s in swatches if s["axis_group"] == "burgundy"]
    if len(teal_nodes) >= 2:
        tx = teal_nodes[0]["x_pos"]
        tys = [s["oklch_l"] for s in teal_nodes]
        ax.plot(
            [tx, tx],
            [min(tys), max(tys)],
            color=mcolors.to_rgba(colors_cfg["teal_pillar"], diag_cfg["pillar_alpha"]),
            linewidth=diag_cfg["pillar_width"],
            zorder=2,
        )
    if len(burg_nodes) >= 2:
        bx = burg_nodes[0]["x_pos"]
        bys = [s["oklch_l"] for s in burg_nodes]
        ax.plot(
            [bx, bx],
            [min(bys), max(bys)],
            color=mcolors.to_rgba(colors_cfg["burgundy_pillar"], diag_cfg["pillar_alpha"]),
            linewidth=diag_cfg["pillar_width"],
            zorder=2,
        )

    # Equal-Lightness Symmetric Mist Connector (top teal <-> top burgundy)
    if teal_nodes and burg_nodes:
        top_teal = max(teal_nodes, key=lambda s: s["oklch_l"])
        top_burg = max(burg_nodes, key=lambda s: s["oklch_l"])
        if abs(top_teal["oklch_l"] - top_burg["oklch_l"]) < 0.03:
            ym = 0.5 * (top_teal["oklch_l"] + top_burg["oklch_l"])
            ax.plot(
                [top_teal["x_pos"], top_burg["x_pos"]],
                [ym, ym],
                color=colors_cfg["mist_connector"],
                linestyle=(0, (5, 4)),
                linewidth=diag_cfg["connector_width"],
                zorder=2.5,
            )
            mist_text = text_cfg["mist_axis_zh"] if lang == "zh" else text_cfg["mist_axis_en"]
            draw_mixed_label(
                ax,
                (0.5 * (top_teal["x_pos"] + top_burg["x_pos"]), ym),
                mist_text,
                latin_family=latin_sans,
                cjk_font_path=cjk_path,
                fontsize=font_cfg["label_size"],
                color=colors_cfg["muted_text"],
                weight="bold",
                ha="center",
                va="bottom",
                offset_pts=(0.0, 9.0),
            )

    # Swatch Circles + Crisp Offset Labels
    for s in swatches:
        ew = diag_cfg["primary_edge_width"] if s["is_primary"] else diag_cfg["node_edge_width"]
        ax.plot(
            s["x_pos"],
            s["oklch_l"],
            marker="o",
            markersize=s["size_pt"],
            markerfacecolor=s["hex"],
            markeredgecolor=colors_cfg["axis"],
            markeredgewidth=ew,
            linestyle="None",
            zorder=4,
        )
        lbl = s["label_zh"] if lang == "zh" else s["label_en"]
        draw_mixed_label(
            ax,
            (s["x_pos"], s["oklch_l"]),
            lbl,
            latin_family=latin_sans,
            cjk_font_path=cjk_path,
            fontsize=font_cfg["size"] if s["is_primary"] else font_cfg["label_size"],
            color=s["text_color"],
            weight="bold",
            ha=s["align"],
            va="center",
            offset_pts=(s["dx_pt"], s["dy_pt"]),
            zorder=5,
        )

    # Bottom Role Axis Titles
    base_y = l_bot - 0.042
    if teal_nodes:
        draw_mixed_label(
            ax,
            (teal_nodes[0]["x_pos"], base_y),
            text_cfg["left_axis_zh"] if lang == "zh" else text_cfg["left_axis_en"],
            latin_family=latin_sans,
            cjk_font_path=cjk_path,
            fontsize=font_cfg["size"],
            color=colors_cfg["teal_pillar"],
            weight="bold",
            ha="center",
            va="top",
        )
    bridge_nodes = [s for s in swatches if s["axis_group"] == "bridge"]
    if bridge_nodes:
        mid_x = sum(s["x_pos"] for s in bridge_nodes) / len(bridge_nodes)
        draw_mixed_label(
            ax,
            (mid_x, base_y),
            text_cfg["mid_axis_zh"] if lang == "zh" else text_cfg["mid_axis_en"],
            latin_family=latin_sans,
            cjk_font_path=cjk_path,
            fontsize=font_cfg["size"],
            color=colors_cfg["muted_text"],
            weight="bold",
            ha="center",
            va="top",
        )
    if burg_nodes:
        draw_mixed_label(
            ax,
            (burg_nodes[0]["x_pos"], base_y),
            text_cfg["right_axis_zh"] if lang == "zh" else text_cfg["right_axis_en"],
            latin_family=latin_sans,
            cjk_font_path=cjk_path,
            fontsize=font_cfg["size"],
            color=colors_cfg["burgundy_pillar"],
            weight="bold",
            ha="center",
            va="top",
        )

    ax.set_xlim(grid_x0 - 0.50, grid_x1 + 0.14)
    ax.set_ylim(l_bot - 0.092, l_top + 0.076)
    ax.set_xticks([])
    ax.set_yticks([])

    title = text_cfg["title"] or (text_cfg["title_zh"] if lang == "zh" else text_cfg["title_en"])
    if title:
        if any("\u4e00" <= ch <= "\u9fff" for ch in title) and cjk_path is not None:
            ax.set_title(" ", pad=14)
            draw_mixed_label(
                ax,
                (0.5, 1.0),
                title,
                latin_family=latin_sans,
                cjk_font_path=cjk_path,
                fontsize=font_cfg["title_size"],
                color=colors_cfg["axis"],
                weight="bold",
                ha="center",
                va="bottom",
                offset_pts=(0.0, 9.0),
                xycoords="axes fraction",
            )
        else:
            ax.set_title(title, pad=10, weight="bold")

    if fig_cfg["tight_layout"]:
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message=r"Glyph 108 .* missing from font")
            warnings.filterwarnings("ignore", message=r"Glyph 112 .* missing from font")
            fig.tight_layout()
    return fig


def save_figure(fig: plt.Figure, output: Path, pdf: bool, config: dict[str, Any]) -> list[Path]:
    output.parent.mkdir(parents=True, exist_ok=True)
    transparent = bool(config["figure"]["transparent"])
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=r"Glyph 108 .* missing from font")
        warnings.filterwarnings("ignore", message=r"Glyph 112 .* missing from font")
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
        description="Plot the Luojia Indigo-Green x CityU Burgundy OKLCH lightness & role map."
    )
    parser.add_argument("input", type=Path, nargs="?", help="Optional swatch CSV/TSV/JSON table.")
    parser.add_argument("--config", type=Path, default=None, help="Optional JSON/YAML config.")
    parser.add_argument("--preset", choices=["luojia-cityu"], default=None)
    parser.add_argument("--lang", choices=["zh", "en"], default=None)
    parser.add_argument("--title", default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument(
        "--bundle-dir",
        type=Path,
        default=None,
        help="Bundle root for data/config/code and png/, pdf/ images.",
    )
    parser.add_argument("--pdf", action="store_true", default=None, help="Also save a companion PDF.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = deep_merge(DEFAULT_CONFIG, load_config(args.config))
    validate_config(config)

    data = config["data"]
    if args.preset is not None:
        data["preset"] = args.preset
    if args.lang is not None:
        config["diagram"]["lang"] = args.lang
    if args.title is not None:
        config["text"]["title"] = args.title

    validate_config(config)

    input_path = args.input or (Path(data["input"]) if data["input"] else None)
    if args.input is None and args.config and input_path is not None and not input_path.is_absolute():
        input_path = args.config.parent / input_path

    output = resolve_output(args, config, "oklch_palette_map.png")
    pdf = config["output"]["pdf"] if args.pdf is None else args.pdf
    config["output"]["pdf"] = pdf

    bundle_data_path = output.parent.parent / f"{output.stem}_data.csv"
    if input_path is not None:
        fields, swatches = load_swatches(input_path)
        if input_path.resolve() == bundle_data_path.resolve() and fields != CANONICAL_FIELDS:
            raise ValueError("Input conflicts with the chart-ready data path; choose a different --output name.")
        if data["source"] is None:
            data["source"] = str(input_path.resolve())
        source_for_bundle = str(input_path.resolve())
    elif data["preset"] == "luojia-cityu":
        swatches = copy.deepcopy(BUILTIN_SWATCHES)
        if data["source"] is None:
            data["source"] = str(Path(__file__).resolve())
        source_for_bundle = ""
    else:
        raise ValueError("Provide an input swatch file or set data.preset to 'luojia-cityu'.")

    fig = render_oklch_map(swatches, config)
    saved = save_figure(fig, output, pdf, config)
    plt.close(fig)

    canonical_rows = [
        {
            "swatch_id": s["swatch_id"],
            "axis_group": s["axis_group"],
            "hex": s["hex"],
            "x_pos": repr(float(s["x_pos"])),
            "oklch_l": repr(float(s["oklch_l"])),
            "size_pt": repr(float(s["size_pt"])),
            "label_zh": s["label_zh"],
            "label_en": s["label_en"],
            "text_color": s["text_color"],
            "align": s["align"],
            "dx_pt": repr(float(s["dx_pt"])),
            "dy_pt": repr(float(s["dy_pt"])),
            "is_primary": "true" if s["is_primary"] else "false",
        }
        for s in swatches
    ]

    data["input"] = source_for_bundle
    saved.extend(write_bundle(output, config, canonical_rows, CANONICAL_FIELDS, args.config))
    for path in saved:
        print(f"[SUCCESS] {path}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        raise SystemExit(f"[FAIL] {exc}") from exc
