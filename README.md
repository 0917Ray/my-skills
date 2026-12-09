# My Skills

<p align="center">
  <a href="README.md"><strong>English</strong></a>
  ·
  <a href="README.zh-CN.md"><strong>中文</strong></a>
</p>

This repository contains my custom agent skills for creating publication-ready scientific figures in a unified perceptual **Luojia Indigo-Green (`#004E51`) × CityU Burgundy (`#971B49`)** color system, theming academic websites, reading English research papers, and organizing reproducible machine-learning codebases. All skills follow the open [Agent Skills](https://agentskills.io/) format and work across Antigravity, Codex, and compatible coding agents.

## Skills

### `scientific-color-system`

Codifies the perceptual **OKLCH Luojia Indigo-Green (`#004E51`, `198°`) × CityU Burgundy (`#971B49`, `4°`)** scientific and academic-web color architecture (`70 : 20 : 10` chromatic ratio):

- **Dual deep primary anchors** (`#004E51` at `L = 0.39` and `#971B49` at `L = 0.45`) counteract thin-stroke lightness elevation on white paper while remaining distinguishable under deuteranopia and protanopia.
- **Equal-lightness mist twins** (`#7FB1B1` ↔ `#CC95A1` at `L = 0.73`) serve symmetric `±1 SD` uncertainty bands, raw-loss traces, base baselines, and AAA-contrast dark-mode web links.
- **Multi-series bridge trio**: Harbour Slate Blue `#4C79A2` (learning-rate curves at `100%` opacity & 2nd grouped bar), Ginkgo Ochre `#BE8747` (4th ablation curve), and Bauhinia Plum `#80587E` (5th categorical series).
- **White-knockout glaze (`tint_on_white`)**: Blends `30%–54%` pigment over pure white into an opaque `1.0`-alpha fill so gridlines and connecting strokes never pierce markers, bars, or scatter bubbles, while keeping outer figure canvases `100%` transparent (`transparent: true`, Type-42 PDF fonts).
- Includes `scripts/plot_oklch_palette.py` (rendering the **OKLCH Lightness Gradient & Multi-Series Role Map** portable bundle), `resources/luojia_cityu.mplstyle`, Python colormap helpers, and WCAG-verified Light (`#F8FAFA`) / Dark (`#0D1517`) web CSS tokens.

### `plot-training-curves`

Create configurable line plots for LLM and machine-learning training logs (`CSV`, `TSV`, `JSONL`, `JSON`, Hugging Face `trainer_state.json`, or W&B exports):

- `(a)` Training loss (`#004E51` main curve + faint `#7FB1B1` unsmoothed raw trace)
- `(b)` Validation loss (`#971B49` sparse evaluation checkpoints)
- `(c)` Training vs. validation loss (automatically staggers training marker indices away from validation steps so markers never collide)
- `(d)` Learning-rate schedule (`100%` opaque `#4C79A2` Harbour Slate Blue for warmup + cosine decay)

All four subfigures share a closed `2.5 pt` `#283236` axes frame, inward 4-side ticks, and uniform **soft-core non-piercing circular markers** (`marker: "o"`, `marker_knockout: true`). Each run exports full-precision unsmoothed `<stem>_data.csv`, `<stem>_config.json`, and `<stem>_plot.py` at the bundle root alongside `png/` and `pdf/`.

### `plot-bar-charts`

Create configurable single and grouped comparison bar charts with error bars, value labels, and optimal crown stars (`★`):

- **Single highlighted bar charts**: Strictly enforces the two-color focal highlight scheme — `#9BBEC0` (`#CBDDDE` with `0.52` white-knockout glaze) for baselines and CityU Burgundy (`#971B49`, `#C988A0` with `0.52` white-knockout glaze) for the focal bar (auto-matching `Ours` or the optimal bar when `--highlight-label` is omitted, with no multi-color single-bar fallback), paired with crisp `1.95 pt` `#182024` borders and top value labels.
- **Multi-benchmark grouped bar charts**: Uses the 5-color contrast sequence (`#7FB1B1 -> #4C79A2 -> #CC95A1 -> #004E51 -> #971B49`), `1.70 pt` `#182024` borders, `group_bar_scale = 0.80` clean inter-bar air gaps, and major-only y-gridlines.
- **Gridline-knockout soft glaze (`face_alpha: 0.52`, `knockout_white: true`)** keeps light fills clean without gridline bleed.
- **Five-pointed crown star (`best_star`)**: Marks optimal bars with a compact straight-edged miter star (`inner_ratio: 0.50`, `9.0 pt` single / `8.5 pt` grouped) and a `"Best result"` legend entry (automatically rendering a split half-`#004E51` / half-`#971B49` star when both green and burgundy series win across benchmarks).

### `plot-scientific-figures`

Three self-contained, config-validated scripts for advanced multi-dimensional research plots, all sharing the portable replot bundle contract:

- **Compute scaling curves & symmetric uncertainty bands** (`scripts/plot_scaling_curves.py`): Log2/Log10/linear scaling laws pairing primary lines with `L = 0.73` `±1 SD` shaded envelopes and soft-core circular markers.
- **Rounded-porcelain-tile diverging correlation matrix** (`scripts/plot_correlation_matrix.py`): Full $N \times N$ rounded tiles (`tile_size: 0.82`, `rounding_size: 0.12`, `1.60 pt` `#1E272B` borders), `0.54` white-glazed `#004E51 <-> #F7F9F9 <-> #971B49` diverging colormap, and **uniform bold** cell numbers.
- **Accuracy-latency Pareto frontier** (`scripts/plot_pareto_frontier.py`): Bubble scatter with white-knockout interiors (`0.52` glaze, `1.55 pt` `#283236` rings) drawn above the `#971B49` Pareto polyline so frontier strokes never pierce bubble centers.

### `paper-reading`

Read an attached English research paper and produce an evidence-grounded Chinese explanation for a reader who knows basic machine learning but not the paper's domain. The skill covers:

- STAR summary of the motivation, task, method, and results;
- exact method reconstruction with equations, symbols, data flow, training, and inference;
- experiment comparisons and tables when relevant to the question and paper type;
- separation of observations, hypotheses, algorithmic consequences, and experimental support;
- limitations, inconsistencies, uncertainty, and the boundary of the conclusions.

Important claims and numbers are tied to paper locations when available, distinguishing direct evidence, author speculation, reasonable inference, and unreported information. Full analyses are saved as Markdown (`.md`) using `$...$` and `$$...$$`.

### `research-project-workflow`

Build reproducible research and machine-learning workflows covering project layout, coding conventions, multi-seed execution, GPU task scheduling, and step-by-step CLI guides. Connects Conda environments, data preparation, YAML configs, isolated runs, cross-seed statistics (`Markdown`, `JSON`, `CSV`), and portable replot bundles (`plots/png/`, `plots/pdf/`, and root data/config/script snapshots).

## Examples (All 10 Reproducible Figures)

Every preview image below links directly to its transparent-background vector PDF (`pdf.fonttype = 42`). Regenerate all ten previews from deterministic illustrative data with:

```bash
python3 assets/examples/generate_examples.py
```

### 1. Color System — OKLCH Lightness Gradient & Multi-Series Role Map

<p align="center">
  <a href="assets/examples/color_system/pdf/sample_oklch_palette_map.pdf">
    <img src="assets/examples/color_system/png/sample_oklch_palette_map.png" alt="OKLCH lightness gradient and multi-series role map" width="82%">
  </a>
  <br>
  <strong>OKLCH Lightness Gradient &amp; Multi-Series Role Map</strong>
</p>

### 2. Training Curves — Independent Subfigures `(a)`–`(d)`

<table>
  <tr>
    <td align="center" width="50%">
      <a href="assets/examples/training_curves/pdf/sample_llm_training_curves_a_train_loss.pdf">
        <img src="assets/examples/training_curves/png/sample_llm_training_curves_a_train_loss.png" alt="(a) Training Loss" width="100%">
      </a>
      <br>
      <strong>(a) Training loss convergence curve</strong>
    </td>
    <td align="center" width="50%">
      <a href="assets/examples/training_curves/pdf/sample_llm_training_curves_b_val_loss.pdf">
        <img src="assets/examples/training_curves/png/sample_llm_training_curves_b_val_loss.png" alt="(b) Validation Loss" width="100%">
      </a>
      <br>
      <strong>(b) Validation evaluation curve</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <a href="assets/examples/training_curves/pdf/sample_llm_training_curves_c_train_vs_val_loss.pdf">
        <img src="assets/examples/training_curves/png/sample_llm_training_curves_c_train_vs_val_loss.png" alt="(c) Training vs. Validation Loss" width="100%">
      </a>
      <br>
      <strong>(c) Training vs. validation loss comparison</strong>
    </td>
    <td align="center" width="50%">
      <a href="assets/examples/training_curves/pdf/sample_llm_training_curves_d_lr_schedule.pdf">
        <img src="assets/examples/training_curves/png/sample_llm_training_curves_d_lr_schedule.png" alt="(d) Learning Rate Schedule" width="100%">
      </a>
      <br>
      <strong>(d) Warmup &amp; cosine-annealing learning-rate schedule</strong>
    </td>
  </tr>
</table>

### 3. Bar Charts — Single Highlighted & Multi-Benchmark Grouped Comparisons

<table>
  <tr>
    <td align="center" width="50%">
      <a href="assets/examples/bar_charts/pdf/sample_bar_single.pdf">
        <img src="assets/examples/bar_charts/png/sample_bar_single.png" alt="Single highlighted bar chart" width="100%">
      </a>
      <br>
      <strong>Single-series focal highlighted bar chart</strong>
    </td>
    <td align="center" width="50%">
      <a href="assets/examples/bar_charts/pdf/sample_bar_grouped.pdf">
        <img src="assets/examples/bar_charts/png/sample_bar_grouped.png" alt="Multi-benchmark grouped bar chart" width="100%">
      </a>
      <br>
      <strong>Multi-benchmark 5-color grouped bar chart</strong>
    </td>
  </tr>
</table>

### 4. Advanced Scientific Figures — Scaling Bands, Rounded-Tile Matrix & Pareto Frontier

<table>
  <tr>
    <td align="center" width="50%">
      <a href="assets/examples/scientific_figures/pdf/sample_scaling_curves.pdf">
        <img src="assets/examples/scientific_figures/png/sample_scaling_curves.png" alt="Compute scaling curves with uncertainty bands" width="100%">
      </a>
      <br>
      <strong>Multi-method compute scaling curves &amp; ±1 SD bands</strong>
    </td>
    <td align="center" width="50%">
      <a href="assets/examples/scientific_figures/pdf/sample_pareto_frontier.pdf">
        <img src="assets/examples/scientific_figures/png/sample_pareto_frontier.png" alt="Accuracy-latency Pareto frontier" width="100%">
      </a>
      <br>
      <strong>Accuracy-latency Pareto frontier</strong>
    </td>
  </tr>
  <tr>
    <td align="center" colspan="2">
      <a href="assets/examples/scientific_figures/pdf/sample_correlation_matrix.pdf">
        <img src="assets/examples/scientific_figures/png/sample_correlation_matrix.png" alt="Cross-module rounded-tile correlation matrix" width="56%">
      </a>
      <br>
      <strong>Cross-module rounded-porcelain-tile correlation matrix</strong>
    </td>
  </tr>
</table>

### 5. Two-Column Paper-Layout Mockup (All 10 Vector PDFs Embedded)

The two-page manuscript preview embeds all ten vector PDFs directly into a standard two-column `article` layout (`assets/examples/paper_layout/paper_layout_demo.tex`) to verify font legibility, line weights, crown stars, and transparent backgrounds at final print scale:

<p align="center">
  <a href="assets/examples/paper_layout/paper_layout_demo.pdf">
    <img src="assets/examples/paper_layout/paper_layout_page-01.png" alt="Paper layout preview, page 1" width="48%">
  </a>
  <a href="assets/examples/paper_layout/paper_layout_demo.pdf">
    <img src="assets/examples/paper_layout/paper_layout_page-02.png" alt="Paper layout preview, page 2" width="48%">
  </a>
</p>

Recompile from `assets/examples/paper_layout/` with:

```bash
latexmk -pdf paper_layout_demo.tex
```

## Installation

### Antigravity

Install the repository directly as a global Antigravity plugin with `agy`:

```bash
git clone https://github.com/0917Ray/my-skills.git
agy plugin install ./my-skills
```

Or copy individual skill folders to your global Antigravity skills directory (`~/.gemini/config/skills/`):

```bash
mkdir -p ~/.gemini/config/skills
cp -R skills/scientific-color-system ~/.gemini/config/skills/
cp -R skills/plot-training-curves ~/.gemini/config/skills/
cp -R skills/plot-bar-charts ~/.gemini/config/skills/
cp -R skills/plot-scientific-figures ~/.gemini/config/skills/
cp -R skills/paper-reading ~/.gemini/config/skills/
cp -R skills/research-project-workflow ~/.gemini/config/skills/
```

Run `/skills reload` in `agy` (or restart Antigravity) to load the skills.

### Codex

Install all six skills with Codex's GitHub skill installer:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-installer/scripts/install-skill-from-github.py" \
  --repo 0917Ray/my-skills \
  --path skills/scientific-color-system skills/plot-training-curves skills/plot-bar-charts skills/plot-scientific-figures skills/paper-reading skills/research-project-workflow
```

Or manually copy the skill folders into `~/.codex/skills/`:

```bash
mkdir -p ~/.codex/skills
cp -R skills/scientific-color-system ~/.codex/skills/
cp -R skills/plot-training-curves ~/.codex/skills/
cp -R skills/plot-bar-charts ~/.codex/skills/
cp -R skills/plot-scientific-figures ~/.codex/skills/
cp -R skills/paper-reading ~/.codex/skills/
cp -R skills/research-project-workflow ~/.codex/skills/
```

Restart Codex after installation.

## Repository Layout

```text
my-skills/
├── skills/
│   ├── scientific-color-system/
│   │   ├── SKILL.md
│   │   ├── agents/openai.yaml
│   │   ├── references/palette-and-web-tokens.md
│   │   ├── resources/
│   │   │   ├── luojia_cityu.mplstyle
│   │   │   ├── luojia_cityu_palette.py
│   │   │   └── luojia_cityu_tokens.css
│   │   └── scripts/plot_oklch_palette.py
│   ├── plot-training-curves/
│   │   ├── SKILL.md
│   │   ├── agents/openai.yaml
│   │   ├── references/config-interface.md
│   │   └── scripts/plot_training_curves.py
│   ├── plot-bar-charts/
│   │   ├── SKILL.md
│   │   ├── agents/openai.yaml
│   │   ├── references/config-interface.md
│   │   └── scripts/plot_bar_charts.py
│   ├── plot-scientific-figures/
│   │   ├── SKILL.md
│   │   ├── agents/openai.yaml
│   │   ├── references/config-interface.md
│   │   └── scripts/
│   │       ├── plot_scaling_curves.py
│   │       ├── plot_correlation_matrix.py
│   │       └── plot_pareto_frontier.py
│   ├── paper-reading/
│   └── research-project-workflow/
├── assets/
│   └── examples/
│       ├── color_system/
│       ├── training_curves/
│       ├── bar_charts/
│       ├── scientific_figures/
│       ├── paper_layout/
│       └── generate_examples.py
└── tests/
    └── test_plot_bundles.py
```

## Reproducible Bundle Contract & Testing

All six bundled plotting scripts require `matplotlib` and `numpy` (`PyYAML` optional for `.yaml` configs) and enforce the same portable bundle contract:

- `--bundle-dir plots --output figure.png --pdf` writes `figure_data.csv`, `figure_config.json`, and `figure_plot.py` at the bundle root, raster previews in `plots/png/`, and transparent Type-42 vector PDFs in `plots/pdf/`.
- Redrawing via `python plots/figure_plot.py --config plots/figure_config.json` preserves `figure_data.csv` byte-for-byte without needing the original raw logs or analysis code.
- Unknown config fields, invalid types, duplicate categories, non-monotonic steps, and raw-input filename collisions fail explicitly before overwriting data.

Run the behavioral test suite with:

```bash
python3 -m unittest discover -s tests -v
```
