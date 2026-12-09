---
name: scientific-color-system
description: Apply the Luojia Indigo-Green (#004E51) x CityU Burgundy (#971B49) perceptual OKLCH scientific & academic-web color system, and generate the OKLCH lightness gradient & multi-series role map figure. Use when styling Matplotlib research plots, harmonizing multi-figure paper palettes, creating OKLCH palette specification diagrams, or theming academic homepages and web dashboards in matching light/dark modes.
---

# Scientific Color System (Luojia Indigo-Green × CityU Burgundy)

## Overview

This skill codifies the unified **Luojia Indigo-Green (`#004E51`, Hue ≈ `198°`) × CityU Burgundy (`#971B49`, Hue ≈ `4°`)** OKLCH perceptual color architecture across both **publication vector figures** and **academic web interfaces**, and ships `scripts/plot_oklch_palette.py` to reproducibly render the **OKLCH 明度梯度与多序列角色映射图** (`OKLCH Lightness Gradient & Multi-Series Role Map`) as a portable PNG/PDF bundle.

## Core Design Principles

1. **Deep Dual-Anchor Primary Strokes (`#004E51` + `#971B49`)**:
   - Thin `2 pt` lines on white paper experience spatial-frequency lightness elevation. Anchoring the primary cool series at `#004E51` (`L = 0.39`) and the primary focal/validation/`Ours` series at `#971B49` (`L = 0.45`) ensures crisp print legibility and unambiguous cool-vs-warm separation (including under deuteranopia/protanopia).
2. **Equal-Lightness Mist Twins (`#7FB1B1` ↔ `#CC95A1` at `L = 0.73`)**:
   - Dedicated symmetric light-mist tones for `±1 SD` uncertainty bands, raw-loss background traces, base baselines, and high-contrast dark-mode links (`> 7.3 : 1` on `#0D1517`).
3. **Multi-Series Bridge Trio (`#4C79A2`, `#BE8747`, `#80587E`)**:
   - **Harbour Slate Blue `#4C79A2`** (`L = 0.56`): 3rd series, `100%` opaque learning-rate schedules, and DPO baselines.
   - **Ginkgo Ochre `#BE8747`** (`L = 0.67`): warm high-lightness 4th series for ablation curves.
   - **Bauhinia Plum `#80587E`** (`L = 0.52`): 5th categorical series bridging teal and burgundy.
4. **White-Knockout Soft Glaze (`tint_on_white`, "线条不穿心、网格不透灰")**:
   - Never apply raw alpha transparency directly over gridlines or connecting strokes on markers, bars, or scatter bubbles. Blend `30%–54%` series color with pure white into an opaque `1.0`-alpha fill (`tint_on_white(hex, alpha)`) while keeping outer figure/axes `facecolor="none"` (`transparent: true`).
5. **Mineral-Ink Structural Frame (`#283236` / `#182024`) & `70 : 20 : 10` Balance**:
   - `70%` pure white paper / transparent canvas (`#F8FAFA` on web), `20%` Luojia Indigo-Green structural hierarchy, `10%` CityU Burgundy focal accents (`Ours`, optimal crown stars `★`, Pareto frontier, Oral/Best Paper badges).

## Bundled Resources & Script Usage

- **Render the OKLCH Lightness & Role Map Bundle** (`scripts/plot_oklch_palette.py`):
  ```bash
  # Chinese publication diagram (default)
  python scripts/plot_oklch_palette.py --preset luojia-cityu --lang zh --output oklch_palette_map.png --pdf

  # English supplement diagram
  python scripts/plot_oklch_palette.py --preset luojia-cityu --lang en --output oklch_palette_map_en.png --pdf
  ```
  Produces `<stem>_data.csv`, `<stem>_config.json`, `<stem>_plot.py`, `png/<stem>.png`, and transparent vector `pdf/<stem>.pdf`.
- **Matplotlib Style Sheet**: `resources/luojia_cityu.mplstyle` (`plt.style.use(...)`)
- **Python Palette & Helpers**: `resources/luojia_cityu_palette.py` (`LUOJIA_CITYU_SWATCHES`, `LUOJIA_CITYU_CYCLE`, `SINGLE_BAR_COLORS`, `GROUPED_BAR_5_PALETTE`, `tint_on_white`, `build_diverging_glaze_cmap`, `apply_luojia_cityu_style`)
- **Web Light/Dark CSS Tokens**: `resources/luojia_cityu_tokens.css`
- **Full Token & Role Reference**: Read `references/palette-and-web-tokens.md` when theming academic websites (Jekyll/HTML/CSS) or customizing multi-series plot palettes.
