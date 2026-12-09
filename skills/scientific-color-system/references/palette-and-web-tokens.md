# Luojia Indigo-Green × CityU Burgundy Palette & Web Token Reference

## 1. Scientific Swatch Role Matrix

| Role / Token | HEX | OKLCH | Light Contrast (`#F8FAFA`) | Dark Contrast (`#0D1517`) | Canonical Scientific & Web Usage |
| --- | --- | --- | --- | --- | --- |
| **Luojia Deep Green** (`--teal-900`) | `#004E51` | `L 0.39 C 0.07 H 197°` | `8.96 : 1` (AAA) | `1.94 : 1` | Training loss curve, strong baseline (`GRPO`), green optimal star `★`, heatmap negative extreme, light-mode primary accent |
| **Luojia Mid Teal** (`--teal-700`) | `#02797C` | `L 0.52 C 0.09 H 198°` | `4.93 : 1` (AA) | `3.51 : 1` | Diverging/sequential mid-step, light-mode body links & active navigation |
| **Luojia Celadon Mist** (`--teal-300`) | `#7FB1B1` | `L 0.73 C 0.05 H 196°` | `2.25 : 1` | `7.70 : 1` (AAA) | `#004E51` `±1 SD` band, raw training loss trace (`0.42` alpha), 1st grouped bar (`Base SFT`), dark-mode body links |
| **Celadon Baseline Gray** (`bar_gray_face`) | `#9BBEC0` | `L 0.77 C 0.04 H 197°` | — | — | Single-series bar chart non-focal baselines (`#CBDDDE` opaque fill after `0.52` white-knockout glaze) |
| **CityU Deep Burgundy** (`--burgundy-800`) | `#971B49` | `L 0.45 C 0.16 H 5°` | `7.74 : 1` (AAA) | `2.24 : 1` | Validation loss curve, `Ours` highlighted bar & grouped bar, burgundy optimal star `★`, Pareto frontier, link hover & Oral badges |
| **CityU Mid Crimson** (`--burgundy-600`) | `#AC2B5B` | `L 0.51 C 0.17 H 3°` | `6.11 : 1` (AA) | `2.84 : 1` | Diverging positive mid-step, interactive hover transition |
| **Rosewater Mist** (`--burgundy-300`) | `#CC95A1` | `L 0.73 C 0.07 H 4°` | `2.37 : 1` | `7.31 : 1` (AAA) | `#971B49` `±1 SD` band, 3rd grouped bar (`SimPO`), diverging positive light step |
| **Harbour Slate Blue** (`--slate-600`) | `#4C79A2` | `L 0.56 C 0.08 H 247°` | `4.35 : 1` | `3.98 : 1` | Learning-rate schedule (`1.0` full opacity), 2nd grouped bar (`DPO`), 3rd scaling/Pareto family |
| **Ginkgo Ochre** (`--ochre-500`) | `#BE8747` | `L 0.67 C 0.11 H 68°` | `2.95 : 1` | `5.88 : 1` (AA) | 4th curve in multi-method scaling / ablation comparisons |
| **Bauhinia Plum** (`--plum-600`) | `#80587E` | `L 0.52 C 0.08 H 326°` | `5.45 : 1` (AA) | `3.18 : 1` | 5th categorical series bridging teal and burgundy |
| **Mineral Dark Ink** (`--spine-ink`) | `#283236` / `#182024` | `L 0.31 C 0.01 H 212°` | `12.4+ : 1` (AAA) | — | `2.5 pt` 4-side axes frame, inward ticks, `1.70–1.95 pt` bar outlines, `1.60 pt` heatmap tile borders |

---

## 2. Chart-Specific Recipe Summary

1. **Line Curves & Non-Piercing Soft-Core Small Circles**:
   - Always use small circles (`marker: "o"`, `5.8–6.0 pt`) with `tint_on_white(color, 0.30)` opaque interiors and `1.65 pt` series-colored rings—never square/triangle/diamond markers on training or scaling curves, and never let the curve stroke pierce through the circle interior.
   - In dual-curve comparisons (`Training vs. Validation Loss`), stagger training marker indices away from validation step coordinates so markers never collide, and keep `x_margin ≈ 0.022` so endpoint circles clear the `2.5 pt` vertical spines.
2. **Bar Charts (Strict Dual-Rule — No Other Bar Palettes Allowed)**:
   - **Single-series focal highlighted bar charts (`single`)**: strictly locked to two colors — `#9BBEC0` (`#CBDDDE` opaque fill at `0.52` white-knockout glaze) for all non-focal baselines and `#971B49` (`#C988A0` opaque fill at `0.52` white-knockout glaze) for the focal bar (explicit `highlight_label`, else auto-matching `Ours`, else the optimal bar), with unified `1.95 pt` `#182024` borders. Never use multi-color categorical palettes across single-series bars.
   - **Multi-series grouped bar charts (`grouped`)**: ordered 5-series contrast palette `["#7FB1B1", "#4C79A2", "#CC95A1", "#004E51", "#971B49"]` with `face_alpha = 0.52`, `knockout_white = true` (`tint_on_white`), `1.70 pt` `#182024` borders, `group_bar_scale = 0.80` clean inter-bar gaps, and `minor_alpha = 0.0` (no minor horizontal grid clutter).
   - Crown optimal bars with a compact straight-edged miter five-pointed star (`inner_ratio = 0.50`, `size = 9.0 pt` single / `8.5 pt` grouped, `#0C1012` `1.15 pt` border, `#971B49` or `#004E51` fill, and `"Best result"` legend entry—split half-green/half-burgundy when both series win across benchmarks).
3. **Rounded-Porcelain-Tile Correlation Matrix**:
   - Full $N \times N$ rounded tiles (`tile_size = 0.82`, `rounding_size = 0.12`, `edge_width = 1.60 pt` `#1E272B`), `0.54` white-blended diverging glaze, and **all cell numbers uniform `bold` (`#161E22`, `10.0 pt`)**.

---

## 3. Academic Website Light & Dark Mode Mapping

- **Light Mineral Paper (`#F8FAFA` canvas / `#FFFFFF` cards / `#D8E2E2` borders)**:
  - Body ink: `#182326`; secondary ink: `#4E5E62`.
  - Default links & structural pills: `#02797C` (`--teal-700`) / `#004E51` (`--teal-900`).
  - Link hover, active navigation focal indicator, and Oral/Best Paper highlights: `#971B49` (`--burgundy-800`) on `#F8EEF1` subtle tint.
- **Dark Luojia Night (`#0D1517` canvas / `#131F22` cards / `#24363B` borders)**:
  - Body ink: `#E8F0F0`; secondary ink: `#95A9AC`.
  - Default links: `#7FB1B1` (`--teal-300`, AAA contrast).
  - Link hover & focal highlights: `#E8A2B5` over `rgba(151, 27, 73, 0.26)`.
