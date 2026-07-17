# pindou-pattern

一个同时适配 **Claude、OpenAI Codex 和 Hermes Agent** 的 Agent Skill：把照片或图片转换成 MARD 拼豆（Perler Beads / Hama Beads）图纸。

输出功能与原版保持一致：

1. 带 MARD 色号的网格图纸；
2. 像素化效果预览；
3. 按数量降序排列的用料清单。

## 效果预览

以方大同《回味未来》专辑封面照片为例：

| 原图 | 像素化预览 | 拼豆图纸（带色号） |
|---|---|---|
| ![input](examples/back_to_the_future_input.png) | ![preview](examples/back_to_the_future_preview.png) | ![pattern](examples/back_to_the_future_pattern.png) |

对应的用料清单：

![legend](examples/back_to_the_future_legend.png)

示例使用 58×58 网格，相当于 2×2 块标准 29×29 拼豆板；K-means 颜色上限为 40，实际匹配 22 个 MARD 色号，共 3364 颗豆子。

## 工作原理

1. **裁剪**：按目标比例居中裁剪，不拉伸图片。
2. **降采样**：使用 BOX 区域平均缩小到目标网格。
3. **限色**：在 Lab 色彩空间执行 K-means 聚类。
4. **色号匹配**：将聚类中心匹配到最接近的 MARD 色号。
5. **渲染**：生成图纸、像素化预览和用料清单。

色卡包含 MARD 标准与扩展系列，共 291 色。跨 Agent 适配只涉及调用、环境隔离、字体选择和文件交付说明，不改变以上图像算法、参数或三项输出职责。

## 目录结构

```text
pindou-pattern/
├── SKILL.md
├── README.md
├── requirements.txt
├── scripts/
│   ├── pindou_generate.py
│   ├── pindou_palette.py
│   ├── pindou_run.py
│   ├── pindou_run.sh
│   └── pindou_run.cmd
├── tests/
│   └── test_compat.py
└── examples/
    ├── back_to_the_future_input.png
    ├── back_to_the_future_preview.png
    ├── back_to_the_future_pattern.png
    └── back_to_the_future_legend.png
```

## 依赖

- Python 3
- NumPy
- Pillow

检查当前 Python 环境：

```bash
python3 -c "import numpy; from PIL import Image"
```

安装到独立虚拟环境的示例：

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

不要把依赖安装进 Claude、Codex 或 Hermes 自身的运行环境；优先使用项目虚拟环境或用户已有的 Python 环境。

## 命令行使用

推荐使用能在 Python 启动前清理 Agent 环境变量的系统包装器。

macOS / Linux：

```bash
sh "scripts/pindou_run.sh" "你的照片.png" \
  --grid 58 \
  --colors 40 \
  --cell 24 \
  --out "输出前缀"
```

Windows：

```bat
"scripts\pindou_run.cmd" "你的照片.png" --grid 58 --colors 40 --cell 24 --out "输出前缀"
```

通用 Python 入口仍然可用：

```bash
python3 "scripts/pindou_run.py" "你的照片.png" --grid 58 --colors 40 --cell 24 --out "输出前缀"
```

需要注意：Python 会在执行 `pindou_run.py` 之前处理 `PYTHONHOME`。如果它已经无效，Python 入口无法自行启动；此时应使用 `.sh`/`.cmd` 包装器，或在调用前由 shell 清理环境。三个入口都只负责环境隔离和调用原核心脚本，不修改图片算法、参数或输出格式。

### 参数

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--grid` | 正方形网格宽高；建议 29、58、87 | 58 |
| `--colors` | K-means 聚类数，即颜色数量上限 | 40 |
| `--cell` | 图纸中每格的渲染像素大小 | 24 |
| `--out` | 输出文件前缀 | `output` |

### 输出

```text
<out>_pattern.png
<out>_preview_pixelated.png
<out>_legend.png
```

- `pattern`：每格包含 MARD 色号，深色背景自动使用白字。
- `preview_pixelated`：像素化整体预览。
- `legend`：色号、色块、颗数和占比，按用量降序排列。

## Claude 使用方式

将整个 `pindou-pattern` 目录放到 Claude 支持的 Skills 目录，或在当前项目中向 Claude 提供 `SKILL.md` 的路径。确保 `SKILL.md` 与 `scripts/` 保持在同一 Skill 目录中。

示例提示：

```text
使用 pindou-pattern，把这张照片转换成 58×58、颜色上限 40 的拼豆图纸。
```

Claude 应从 `SKILL.md` 所在目录解析脚本绝对路径，并使用当前客户端真实提供的图片查看或附件能力交付三个结果文件。

## OpenAI Codex 使用方式

Codex 官方支持用户级和项目级 Skills。

### 用户级

```text
~/.agents/skills/pindou-pattern/
```

### 项目级

```text
<repo>/.agents/skills/pindou-pattern/
```

Codex 支持符号链接，因此可以保留本仓库作为单一来源：

```bash
mkdir -p ~/.agents/skills
ln -s "/absolute/path/to/pindou-pattern" "$HOME/.agents/skills/pindou-pattern"
```

如果 Skill 没有立即出现，请重启 Codex。可在提示中显式引用：

```text
$pindou-pattern 把这张图片转换成 58×58 的拼豆图纸，颜色上限 40。
```

Codex 应优先在当前工作区或系统临时目录生成文件。CLI 无法内联展示图片时，应返回三个输出文件的绝对路径；Codex App 或 IDE 可以使用当前界面提供的图片查看能力。

## Hermes Agent 使用方式

可放入 Hermes 用户 Skills 目录，例如：

```text
~/.hermes/skills/creative/pindou-pattern/
```

也可以保留本仓库作为单一来源并创建符号链接：

```bash
mkdir -p ~/.hermes/skills/creative
ln -s "/absolute/path/to/pindou-pattern" "$HOME/.hermes/skills/creative/pindou-pattern"
```

在 Hermes 中：

- 使用 `vision_analyze` 检查生成图片；
- 在回复中使用 `MEDIA:/绝对路径` 交付文件；
- 新安装后如未出现，开启新会话或重新加载 Skills。

示例提示：

```text
使用 pindou-pattern，把这张照片转换成拼豆图纸。
```

## 跨平台字体

脚本会自动寻找 macOS、Linux 和 Windows 上可用的中文/Unicode 字体：

- macOS：PingFang、Arial Unicode 等；
- Linux：Noto Sans CJK、DejaVu Sans 等；
- Windows：微软雅黑、黑体、Arial 等。

也可以显式指定：

```bash
PINDOU_FONT=/absolute/path/to/font.ttf \
sh "scripts/pindou_run.sh" "你的照片.png" --out "output"
```

字体适配只影响文字渲染，不改变颜色量化或 MARD 色号结果。

## 常见调整

- **颜色太多**：将 `--colors` 降到 20–25。
- **细节不清**：将 `--grid` 提高到 87；需要 3×3=9 块板。
- **渐变区域噪点多**：降低 `--colors`。
- **Python 包来自错误环境**：使用 `scripts/pindou_run.py`，不要直接污染 Agent 自身环境。
- **中文显示为方框**：设置 `PINDOU_FONT` 为支持中文的字体。

## 测试

```bash
env -u PYTHONPATH -u PYTHONHOME python3 -m unittest discover -s tests -v
```

兼容测试会验证：

- 污染的 `PYTHONPATH` 不会影响生成子进程；
- POSIX 包装器会在 Python 启动前清理无效的 `PYTHONHOME`；
- 示例仍产生 58×58、22 个实际色号、3364 颗豆子；
- 三个输出 PNG 均存在且尺寸符合契约。

## 兼容性

| 环境 | 状态 | 说明 |
|---|---|---|
| Claude / Claude Code | 支持 | 使用当前客户端的图片与附件能力 |
| OpenAI Codex CLI / App / IDE | 支持 | Skill 目录遵循 `.agents/skills` 规范 |
| Hermes Agent | 支持 | 使用 `vision_analyze` 与 `MEDIA:` 交付 |
| macOS | 支持 | 自动选择系统中文字体 |
| Linux | 支持 | 自动选择 Noto/DejaVu 字体 |
| Windows | 支持 | 自动选择微软雅黑/黑体/Arial |
