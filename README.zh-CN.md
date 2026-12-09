# 我的 Skills

<p align="center">
  <a href="README.md"><strong>English</strong></a>
  ·
  <a href="README.zh-CN.md"><strong>中文</strong></a>
</p>

本仓库包含我的自定义 Agent Skills，涵盖基于 **珞珈靛绿 (`#004E51`) × 城大紫红 (`#971B49`)** OKLCH 感知色彩体系的出版级科研绘图、学术主页双模式配色、英文科研论文精读，以及可复现机器学习项目工作流。全部技能遵循开放的 [Agent Skills](https://agentskills.io/) 规范，可直接用于 Antigravity、Codex 及其他兼容的编程 Agent。

## Skills 列表

### `scientific-color-system`

固化 **珞珈靛绿 (`#004E51`, 色相 `198°`) × 城大紫红 (`#971B49`, 色相 `4°`)** 的 OKLCH 感知均匀科研与学术网页色彩架构（遵循 `70 : 20 : 10` 版面面积配比）：

- **双深色核心锚点**（`#004E51` `L = 0.39` 与 `#971B49` `L = 0.45`）：克服白底论文上 `2 pt` 细折线的空间频率明度抬升效应，兼具浓郁学术墨感与色觉障碍（红绿弱视）安全区分度。
- **等明度浅雾对称双子**（`#7FB1B1` ↔ `#CC95A1`，`L = 0.73`）：专用于主曲线 `±1 SD` 对称置信阴影带、原始损失浅底轨迹、基础基线填充，以及深色网页（`#0D1517`）下的 AAA 级高可读性超链接。
- **多序列过渡区三色**：海港蓝灰 `#4C79A2`（`100%` 纯正实色学习率曲线与第二序列）、银杏暖金 `#BE8747`（第四序列消融对比）、紫荆暗梅 `#80587E`（第五分类序列）。
- **白底阻断柔化釉面（`tint_on_white`，线条不穿心、网格不透灰）**：将 `30%–54%` 序列色与纯白预混为不透明填充色，彻底阻断背景虚线网格透灰与折线穿心，同时保持图表外部画布 `100%` 透明矢量 PDF 输出（`transparent: true`，Type 42 嵌入字体）。
- 附带 `scripts/plot_oklch_palette.py`（一键可复现绘制 **OKLCH 明度梯度与多序列角色映射图**）、`resources/luojia_cityu.mplstyle`、Python 色带工具及浅色矿石纸（`#F8FAFA`）/ 深色珞珈夜（`#0D1517`）CSS 变量表。

### `plot-training-curves`

从 `CSV`、`TSV`、`JSONL`、`JSON`、Hugging Face `trainer_state.json` 或 W&B 导出日志生成高一致性训练曲线：

- **独立子图 `(a)` 训练损失收敛曲线**：`#004E51` 珞珈主深绿平滑主线 + `#7FB1B1` 浅青雾原始波动浅迹
- **独立子图 `(b)` 验证集评估曲线**：`#971B49` 城大主紫红稀疏评估打点曲线
- **子图 `(c)` 训练与验证损失双曲线对比**：自动错开训练打点与验证步长坐标，双线圆点永不重叠碰撞
- **独立子图 `(d)` Warmup 与余弦退火学习率曲线**：`100%` 不透明纯正 `#4C79A2` 海港蓝灰实线

四张子图统一采用 `2.5 pt` `#283236` 闭合四周边框、四向朝内主次刻度，以及**柔心防穿心小圆圈标记**（`marker: "o"`, `marker_knockout: true`）。每次运行在产物根目录自动保存完整精度未平滑 `<stem>_data.csv`、`<stem>_config.json` 与 `<stem>_plot.py`，并将成品图分类存入 `png/` 与 `pdf/`。

### `plot-bar-charts`

从对比实验表格生成单序列焦点高亮柱状图与多基准分组对比柱状图：

- **单序列焦点高亮柱状图**：严格锁定双色高亮规则（绝不回退为单柱多色调色板）——非焦点基线固定采用柔和青瓷灰 `#9BBEC0`（`0.52` 白底柔釉实色 `#CBDDDE`），焦点柱固定采用城大紫红 `#971B49`（`0.52` 白底柔釉实色 `#C988A0`，未指定 `--highlight-label` 时自动优先匹配 `Ours`，否则自动高亮最优柱），配 `1.95 pt` `#182024` 利落加粗黑边与柱顶数值标注。
- **多基准分组对比柱状图**：采用高对比五色序列（`#7FB1B1 -> #4C79A2 -> #CC95A1 -> #004E51 -> #971B49`）、`1.70 pt` `#182024` 加粗实线柱框、`group_bar_scale = 0.80` 清爽柱间白边间隙，并关闭次级网格噪点。
- **帕累托同款 `0.52` 阻断透灰浅色釉面**（`face_alpha: 0.52`, `knockout_white: true`）：色彩清透雅致且背景虚线绝不穿透柱体。
- **柱顶最优五角星与 `"Best result"` 图例**（`best_star`）：采用 `inner_ratio = 0.50` 利落直边五角星（单组 `9.0 pt` / 分组 `8.5 pt`，深紫红 `#971B49` 或深绿 `#004E51` 填色 + `#0C1012` 黑边）；当不同基准组分别由绿色与紫红方法夺冠时，图例自动渲染左绿右红双色拼接五角星。

### `plot-scientific-figures`

包含三个遵循同一可移植重绘包规范的高阶科研图表脚本：

- **多方法算力缩放曲线与对称置信阴影带**（`scripts/plot_scaling_curves.py`）：支持 `log2` / `log10` / `linear` 横轴，主色实线搭配等明度 `L = 0.73` `±1 SD` 对称置信阴影带与柔心小圆圈标记。
- **跨模块相关性矩阵**（`scripts/plot_correlation_matrix.py`）：全矩阵 $N \times N$ 独立圆角白瓷砖排布（`tile_size: 0.82`, `rounding_size: 0.12`），配 `1.60 pt` `#1E272B` 加粗瓷砖边框、`0.54` 柔化白釉发散色带（`#004E51 <-> #F7F9F9 <-> #971B49`）以及**全局统一加粗（`bold`）**内部相关系数标注。
- **精度与推理延迟帕累托前沿图**（`scripts/plot_pareto_frontier.py`）：`0.52` 白底阻断柔和气泡散点搭配 `#971B49` 帕累托最优折线，折线置于不透明柔心圆点下层，严格实现**“红色折线不穿心、网格不透灰”**。

### `paper-reading`

用于阅读附件中的英文科研论文，并面向具备基础机器学习知识、但不了解论文具体领域的读者，用中文给出有证据依据的深度解析（含 STAR 总结、公式符号与训练推理数据流还原、实验对比核查，以及证据/推测/局限性边界区分，保存为 `.md` 文档）。

### `research-project-workflow`

用于组织可复现的机器学习实验工程结构、多随机种子串行评测与跨 seed 统计汇总（`Markdown`、`JSON`、`CSV`）、单卡/多卡 GPU 队列调度、分步 CLI 指南，以及与训练解耦的独立图表重绘包。

## 实例图库（全部 10 张标准可复现图表）

下方所有预览图均可点击直接打开对应的**透明底矢量 PDF**（`pdf.fonttype = 42`）。在安装了 `matplotlib` 和 `numpy` 的环境中运行以下命令即可一键重绘全部 10 张实例图：

```bash
python3 assets/examples/generate_examples.py
```

### 1. 配色体系 — OKLCH 明度梯度与多序列角色映射图

<p align="center">
  <a href="assets/examples/color_system/pdf/sample_oklch_palette_map.pdf">
    <img src="assets/examples/color_system/png/sample_oklch_palette_map.png" alt="OKLCH 明度梯度与多序列角色映射图" width="82%">
  </a>
  <br>
  <strong>OKLCH 明度梯度与多序列角色映射图</strong>
</p>

### 2. 训练动态曲线 — 独立子图 `(a)`–`(d)`

<table>
  <tr>
    <td align="center" width="50%">
      <a href="assets/examples/training_curves/pdf/sample_llm_training_curves_a_train_loss.pdf">
        <img src="assets/examples/training_curves/png/sample_llm_training_curves_a_train_loss.png" alt="独立子图 (a) 训练损失收敛曲线" width="100%">
      </a>
      <br>
      <strong>独立子图 (a) 训练损失收敛曲线</strong>
    </td>
    <td align="center" width="50%">
      <a href="assets/examples/training_curves/pdf/sample_llm_training_curves_b_val_loss.pdf">
        <img src="assets/examples/training_curves/png/sample_llm_training_curves_b_val_loss.png" alt="独立子图 (b) 验证集评估曲线" width="100%">
      </a>
      <br>
      <strong>独立子图 (b) 验证集评估曲线</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <a href="assets/examples/training_curves/pdf/sample_llm_training_curves_c_train_vs_val_loss.pdf">
        <img src="assets/examples/training_curves/png/sample_llm_training_curves_c_train_vs_val_loss.png" alt="训练与验证损失双曲线对比" width="100%">
      </a>
      <br>
      <strong>训练与验证损失双曲线对比</strong>
    </td>
    <td align="center" width="50%">
      <a href="assets/examples/training_curves/pdf/sample_llm_training_curves_d_lr_schedule.pdf">
        <img src="assets/examples/training_curves/png/sample_llm_training_curves_d_lr_schedule.png" alt="独立子图 (d) Warmup 与余弦退火学习率曲线" width="100%">
      </a>
      <br>
      <strong>独立子图 (d) Warmup 与余弦退火学习率曲线</strong>
    </td>
  </tr>
</table>

### 3. 柱状对比图 — 单序列焦点高亮与多基准五色分组对比

<table>
  <tr>
    <td align="center" width="50%">
      <a href="assets/examples/bar_charts/pdf/sample_bar_single.pdf">
        <img src="assets/examples/bar_charts/png/sample_bar_single.png" alt="单序列焦点高亮柱状图" width="100%">
      </a>
      <br>
      <strong>单序列焦点高亮柱状图</strong>
    </td>
    <td align="center" width="50%">
      <a href="assets/examples/bar_charts/pdf/sample_bar_grouped.pdf">
        <img src="assets/examples/bar_charts/png/sample_bar_grouped.png" alt="多基准分组对比柱状图" width="100%">
      </a>
      <br>
      <strong>多基准分组对比柱状图</strong>
    </td>
  </tr>
</table>

### 4. 高阶科研图表 — 算力缩放阴影带、圆角瓷砖相关性矩阵与帕累托前沿

<table>
  <tr>
    <td align="center" width="50%">
      <a href="assets/examples/scientific_figures/pdf/sample_scaling_curves.pdf">
        <img src="assets/examples/scientific_figures/png/sample_scaling_curves.png" alt="多方法算力缩放曲线与对称置信阴影带" width="100%">
      </a>
      <br>
      <strong>多方法算力缩放曲线与对称置信阴影带</strong>
    </td>
    <td align="center" width="50%">
      <a href="assets/examples/scientific_figures/pdf/sample_pareto_frontier.pdf">
        <img src="assets/examples/scientific_figures/png/sample_pareto_frontier.png" alt="精度与推理延迟帕累托前沿图" width="100%">
      </a>
      <br>
      <strong>精度与推理延迟帕累托前沿图</strong>
    </td>
  </tr>
  <tr>
    <td align="center" colspan="2">
      <a href="assets/examples/scientific_figures/pdf/sample_correlation_matrix.pdf">
        <img src="assets/examples/scientific_figures/png/sample_correlation_matrix.png" alt="跨模块相关性矩阵" width="56%">
      </a>
      <br>
      <strong>跨模块相关性矩阵（圆角瓷砖 + 全局加粗数值）</strong>
    </td>
  </tr>
</table>

### 5. 双栏论文真实排版预演（完整嵌入全部 10 张透明底矢量 PDF）

仓库附带两页双栏论文排版预演（[`assets/examples/paper_layout/paper_layout_demo.tex`](assets/examples/paper_layout/paper_layout_demo.tex)），将上述全部 10 张透明底矢量 PDF 直接嵌入标准双栏页面，直观检验印刷尺度下的字号比例、线宽锐度、五角星图例与圆角矩阵效果：

<p align="center">
  <a href="assets/examples/paper_layout/paper_layout_demo.pdf">
    <img src="assets/examples/paper_layout/paper_layout_page-01.png" alt="论文排版预览第 1 页" width="48%">
  </a>
  <a href="assets/examples/paper_layout/paper_layout_demo.pdf">
    <img src="assets/examples/paper_layout/paper_layout_page-02.png" alt="论文排版预览第 2 页" width="48%">
  </a>
</p>

进入 `assets/examples/paper_layout/` 目录后可通过以下命令重新编译：

```bash
latexmk -pdf paper_layout_demo.tex
```

## 安装方式

### Antigravity

推荐使用 `agy` 一键将本仓库安装为全局插件：

```bash
git clone https://github.com/0917Ray/my-skills.git
agy plugin install ./my-skills
```

或将 `skills/` 下的技能目录手动复制到 Antigravity 全局技能目录（`~/.gemini/config/skills/`）：

```bash
mkdir -p ~/.gemini/config/skills
cp -R skills/scientific-color-system ~/.gemini/config/skills/
cp -R skills/plot-training-curves ~/.gemini/config/skills/
cp -R skills/plot-bar-charts ~/.gemini/config/skills/
cp -R skills/plot-scientific-figures ~/.gemini/config/skills/
cp -R skills/paper-reading ~/.gemini/config/skills/
cp -R skills/research-project-workflow ~/.gemini/config/skills/
```

安装后在 `agy` 中运行 `/skills reload`（或重启 Antigravity）即可加载。

### Codex

使用 Codex 内置安装器从 GitHub 安装全部六个技能：

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-installer/scripts/install-skill-from-github.py" \
  --repo 0917Ray/my-skills \
  --path skills/scientific-color-system skills/plot-training-curves skills/plot-bar-charts skills/plot-scientific-figures skills/paper-reading skills/research-project-workflow
```

或手动复制到本地 `~/.codex/skills/` 目录后重启 Codex：

```bash
mkdir -p ~/.codex/skills
cp -R skills/scientific-color-system ~/.codex/skills/
cp -R skills/plot-training-curves ~/.codex/skills/
cp -R skills/plot-bar-charts ~/.codex/skills/
cp -R skills/plot-scientific-figures ~/.codex/skills/
cp -R skills/paper-reading ~/.codex/skills/
cp -R skills/research-project-workflow ~/.codex/skills/
```

## 仓库目录结构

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

## 可移植图表重绘包契约与测试

全部六个绘图脚本均严格执行统一的可移植产物包与预加载配置校验机制：

- 执行 `--bundle-dir plots --output figure.png --pdf` 时，根目录保存 `figure_data.csv`（完整精度原始观测值）、`figure_config.json` 与 `figure_plot.py`，成品图按格式存入 `plots/png/` 与 `plots/pdf/`。
- 在任意工作目录执行 `python plots/figure_plot.py --config plots/figure_config.json` 即可在无原始实验日志的情况下字节级保真重绘。
- 未知配置字段、类型错误、重复分类或非单调步长均在加载数据前显式报错，绝不静默覆盖。

运行单元测试套件：

```bash
python3 -m unittest discover -s tests -v
```
