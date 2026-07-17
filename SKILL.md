---
name: pindou-pattern
description: Use when a user mentions 拼豆、拼豆图纸、像素豆、Perler、Hama、MARD，或需要把照片、图片转换成可照着拼的网格色号图纸。
version: 1.1.0
license: MIT
platforms: [macos, linux, windows]
metadata:
  hermes:
    tags: [pindou, perler, hama, mard, image-processing, pixel-art, claude, codex, hermes]
    related_skills: []
---

# 照片转拼豆图纸

## 概述

把一张照片转换为可直接照着拼的 MARD 拼豆图纸。核心算法和输出契约保持不变：居中裁剪 → BOX 降采样 → Lab 色彩空间 K-means 限色 → 匹配 MARD 色号 → 输出图纸、像素化预览和用料清单。

此 Skill 同时适用于 Claude 系列 Agent、OpenAI Codex 与 Hermes Agent。不要假设特定平台一定存在 `Read`、`present_files`、`vision_analyze` 或固定上传目录；调用脚本后，使用当前 Agent 实际提供的图片检查和文件交付能力。

## 前置检查

需要 Python 3、NumPy 和 Pillow：

```bash
python3 -c "import numpy; from PIL import Image"
```

如果当前平台的 Python 命令不是 `python3`，使用该平台可用的 Python 3 解释器。不要把依赖安装进 Agent 自身的运行环境；优先使用用户现有环境或独立虚拟环境。

## 调用方式

从当前 `SKILL.md` 所在目录解析绝对路径，记为 `<skill-dir>`。不要假设终端当前目录就是 Skill 目录。

优先使用能在 Python 启动前清理环境的系统包装器。

macOS / Linux：

```bash
sh "<skill-dir>/scripts/pindou_run.sh" "<图片路径>" \
  --grid 58 \
  --colors 40 \
  --cell 24 \
  --out "<输出前缀>"
```

Windows：

```bat
"<skill-dir>\scripts\pindou_run.cmd" "<图片路径>" --grid 58 --colors 40 --cell 24 --out "<输出前缀>"
```

如果确认 `PYTHONHOME` 没有破坏当前解释器，也可使用：

```bash
python3 "<skill-dir>/scripts/pindou_run.py" "<图片路径>" --grid 58 --colors 40 --cell 24 --out "<输出前缀>"
```

Python 入口只能在自身成功启动后清理子进程环境；系统包装器才能在 Python 启动前清理 `PYTHONPATH`/`PYTHONHOME`。这些入口都不会改变图像算法、参数含义或输出格式。

参数：

- `--grid`：正方形网格宽高。优先选 29 的倍数：29=1 块板，58=2×2 块板，87=3×3 块板。
- `--colors`：K-means 聚类数，即颜色数量上限；默认推荐 40，省料可用 20–25。
- `--cell`：每格渲染像素大小；默认 24，建议不低于 20。
- `--out`：输出文件前缀。

输出契约保持为三个文件：

- `<out>_pattern.png`：带 MARD 色号的网格图纸。
- `<out>_preview_pixelated.png`：像素化效果预览。
- `<out>_legend.png`：按用量降序排列的色号、色块、颗数和占比清单。

## 工作流程

1. **确认输入路径**：取得 Agent 可访问的本地图片路径；不得臆测固定的 uploads 目录。
2. **确认尺寸偏好**：用户未指定时询问 29/58/87 网格及颜色数量；人像默认推荐 58 和 40 色上限。
3. **选择临时输出**：未获得目标目录写入许可时，先在系统临时目录生成。
4. **执行兼容启动器**：使用绝对脚本路径运行，记录 stdout 中的实际用色数和总豆数。
5. **检查三项输出**：使用当前 Agent 的图片查看能力检查五官辨识度、肤色、噪点、色号文字和清单布局。
6. **交付文件**：
   - Hermes：在回复中使用 `MEDIA:/绝对路径` 交付；需要看图时使用 `vision_analyze`。
   - Claude：使用当前 Claude 客户端提供的文件查看/附件能力；只有工具真实存在时才调用 `Read` 或 `present_files`。
   - Codex：优先在当前工作区或系统临时目录生成，使用 Codex CLI、App 或 IDE 当前提供的图片查看能力；若界面不能内联显示，则返回三个输出文件的绝对路径。
   - 其他 Agent：提供绝对路径或使用其原生附件机制。
7. **报告参数**：说明网格尺寸、拼豆板数量、实际用色数和总豆数。

## 技术约束

- 保持 Lab 空间颜色匹配，不改为 RGB 欧氏距离。
- 保持先 K-means 聚类、再映射 MARD 色号。
- 保持 BOX 降采样、透明图片合成白底、居中裁剪且不拉伸。
- 保持 MARD 291 色数据和 `include_extended=True` 默认行为。
- 保持三种输出的文件名、内容职责和命令行参数。
- 字体由脚本按 macOS、Linux、Windows 顺序自动寻找 CJK/Unicode 字体；也可通过 `PINDOU_FONT` 环境变量指定。字体适配不得改变图像量化结果。

## 常见调整

- 颜色太多：将 `--colors` 降至 20–25。
- 细节不清：将 `--grid` 提高到 87，并提醒需要 3×3=9 块板、约 7500 颗豆子。
- 噪点过多：降低 `--colors`。
- 依赖导入来自错误 Python 环境：通过 `pindou_run.py` 启动，不要直接修改 Agent 自身环境。
- 需要 Excel：在不改变现有三项输出的前提下，另行征得用户同意后扩展；本 Skill 默认不生成 Excel。

## 完成检查

- [ ] 脚本退出状态为 0。
- [ ] 三个 PNG 均存在且非空。
- [ ] stdout 报告网格、实际用色数和总豆数。
- [ ] 图纸色号可读，预览主体可辨认，清单无裁切。
- [ ] 未覆盖用户原图或未经许可的文件。
- [ ] 通过当前 Agent 的原生文件机制交付全部三个输出。
