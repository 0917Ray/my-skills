"""Luojia Indigo-Green x CityU Burgundy scientific color palette & Matplotlib helpers."""

from __future__ import annotations

from cycler import cycler
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt

LUOJIA_CITYU_SWATCHES: dict[str, str] = {
    "luojia_green": "#004E51",      # Primary structural / training / strong baseline
    "luojia_teal": "#02797C",       # Mid-tone sequential / light-mode link
    "luojia_celadon": "#7FB1B1",    # L=0.73 mist / green uncertainty band / Base SFT
    "celadon_gray": "#9BBEC0",      # Single-bar baseline base color (#CBDDDE after 0.52 white glaze)
    "cityu_burgundy": "#971B49",    # Primary focal / validation / Ours highlight / Pareto front
    "cityu_crimson": "#AC2B5B",     # Mid-tone diverging positive step
    "cityu_rose": "#CC95A1",        # L=0.73 symmetric mist / burgundy band / 3rd bar
    "harbour_slate": "#4C79A2",     # 3rd series / learning rate (1.0 opacity) / DPO
    "ginkgo_ochre": "#BE8747",      # 4th series / warm ablation contrast
    "bauhinia_plum": "#80587E",     # 5th series / categorical bridge
    "mineral_ink": "#283236",       # 2.5pt closed frame, ticks, scatter & bar borders
    "deep_ink": "#182024",          # Bold bar borders & heatmap titles
    "grid_mist": "#DCE3E5",         # 0.75pt dashed major grid
}

LUOJIA_CITYU_CYCLE: list[str] = [
    "#004E51",
    "#971B49",
    "#4C79A2",
    "#BE8747",
    "#80587E",
    "#7FB1B1",
]

SINGLE_BAR_COLORS: dict[str, str] = {
    "baseline": "#9BBEC0",          # Non-focal baselines (#CBDDDE after 0.52 white-knockout glaze)
    "highlight": "#971B49",         # Focal bar / Ours / optimal (#C988A0 after 0.52 white-knockout glaze)
    "edge": "#182024",              # Unified 1.95 pt mineral-ink bar outline
}

GROUPED_BAR_5_PALETTE: list[str] = [
    "#7FB1B1",  # 1. Base SFT (Celadon Mist)
    "#4C79A2",  # 2. DPO (Harbour Slate)
    "#CC95A1",  # 3. SimPO (Rosewater Mist)
    "#004E51",  # 4. GRPO (Luojia Primary Green)
    "#971B49",  # 5. Ours (CityU Primary Burgundy)
]


def tint_on_white(hex_color: str, alpha: float) -> tuple[float, float, float, float]:
    """Blend hex_color over pure white into an opaque RGBA (knockout_white).

    Prevents background gridlines or Pareto frontier strokes from piercing
    through soft-tinted markers, scatter bubbles, or bar interiors while
    preserving 100% transparent figure/axes outer backgrounds in vector PDFs.
    """
    r, g, b = mcolors.to_rgb(hex_color)
    return (
        r * alpha + (1.0 - alpha),
        g * alpha + (1.0 - alpha),
        b * alpha + (1.0 - alpha),
        1.0,
    )


def build_diverging_glaze_cmap(glaze_strength: float = 0.54) -> mcolors.LinearSegmentedColormap:
    """Return the white-blended Luojia-CityU diverging colormap for porcelain heatmaps."""
    def _glaze(hex_c: str, s: float) -> tuple[float, float, float]:
        s_clamped = max(0.0, min(1.0, s))
        r, g, b = mcolors.to_rgb(hex_c)
        return (
            r * s_clamped + (1.0 - s_clamped),
            g * s_clamped + (1.0 - s_clamped),
            b * s_clamped + (1.0 - s_clamped),
        )

    g = float(glaze_strength)
    stops = [
        _glaze("#004E51", g + 0.04),
        _glaze("#02797C", g - 0.02),
        _glaze("#7FB1B1", g - 0.06),
        mcolors.to_rgb("#F7F9F9"),
        _glaze("#CC95A1", g - 0.06),
        _glaze("#AC2B5B", g - 0.02),
        _glaze("#971B49", g + 0.04),
    ]
    return mcolors.LinearSegmentedColormap.from_list("luojia_cityu_glaze", stops, N=256)


def apply_luojia_cityu_style() -> None:
    """Apply publication-ready Matplotlib rcParams with transparent vector PDF output."""
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.size": 12.0,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "figure.facecolor": "none",
            "axes.facecolor": "none",
            "axes.prop_cycle": cycler(color=LUOJIA_CITYU_CYCLE),
            "axes.linewidth": 2.5,
            "axes.edgecolor": "#283236",
            "axes.labelcolor": "#283236",
            "axes.titlecolor": "#283236",
            "xtick.direction": "in",
            "ytick.direction": "in",
            "xtick.top": True,
            "ytick.right": True,
            "xtick.color": "#283236",
            "ytick.color": "#283236",
            "grid.color": "#DCE3E5",
            "grid.linestyle": "--",
            "grid.linewidth": 0.75,
            "grid.alpha": 0.80,
            "legend.frameon": False,
            "savefig.format": "pdf",
            "savefig.dpi": 300,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.04,
            "savefig.transparent": True,
        }
    )
