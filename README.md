# pindou-pattern

一个 Claude Skill：把任意照片自动转换成拼豆（Perler Beads / MARD）图纸——网格图案 + 每格的 MARD 色号 + 用料清单。

这是一个 [Claude Skill](https://docs.claude.com)，可以直接被 Claude（Claude Code / Cowork / claude.ai）加载使用，也可以单独把 `scripts/` 里的脚本当命令行工具用。

## 效果预览

以方大同《回味未来》专辑封面照片为例：

| 原图 | 像素化预览 | 拼豆图纸（带色号） |
|---|---|---|
| ![input](examples/back_to_the_future_input.png) | ![preview](examples/back_to_the_future_preview.png) | ![pattern](examples/back_to_the_future_pattern.png) |

对应的用料清单（每种色号要用多少颗豆子）：

![legend](examples/back_to_the_future_legend.png)

这张示例用的是 58×58 网格（相当于 2×2 块标准 29×29 拼豆板），K-means 限色到 40 种颜色，实际用了 22 种色号，共 3364 颗豆子。

## 工作原理

1. **裁剪**：按目标网格比例居中裁剪原图（不拉伸变形）
2. **降采样**：用区域平均（BOX滤波，而不是最近邻）把图片缩小到目标网格尺寸，保留色彩信息
3. **限色**：在 Lab 色彩空间对网格像素做 K-means 聚类，避免渐变区域（皮肤、天空）出现噪点式的花色
4. **匹配色号**：把每个聚类中心在 Lab 空间里匹配到最接近的 MARD 拼豆色号（Lab 空间的颜色距离比 RGB 更符合人眼感知）
5. **渲染输出**：生成带色号文字 + 网格线的图纸、像素化预览图、按用量排序的用料清单

色卡数据是 MARD 291 色（标准 221 色 A–H/M 系列 + 扩展 70 色 P/Q/R/T/Y/ZG 系列）。

## 作为 Claude Skill 使用

把整个仓库（或者只要 `SKILL.md` + `scripts/`）放进你的 Claude Skills 目录即可。加载后，只要对 Claude 说类似"把这张照片做成拼豆图纸"，就会自动触发。

## 作为命令行工具单独使用

依赖：Python 3、`numpy`、`Pillow`（不需要 sklearn / scipy，K-means 和 Lab 转换都是纯 numpy 实现）。

```bash
pip install numpy pillow

python3 scripts/pindou_generate.py 你的照片.png \
  --grid 58 \
  --colors 40 \
  --cell 24 \
  --out 输出前缀
```

参数说明：

| 参数 | 说明 | 默认值 |
|---|---|---|
| `--grid` | 网格宽高（正方形）。建议取29的倍数：29=1块拼豆板，58=2×2块（人像推荐），87=3×3块（细节更丰富） | 58 |
| `--colors` | K-means 聚类数，即颜色种类上限，实际用色通常更少 | 40 |
| `--cell` | 渲染时每格的像素大小，格子里要放色号文字，建议不低于20 | 24 |
| `--out` | 输出文件前缀 | output |

会生成三个文件：

- `<out>_pattern.png` —— 图纸，每格填色号+对应颜色背景，深色底自动配白字，每10格加粗网格线方便数格子
- `<out>_preview_pixelated.png` —— 像素化整体效果预览
- `<out>_legend.png` —— 用料清单：色号、色块、颗数、占比，按用量降序排列

## 目录结构

```
pindou-pattern/
├── SKILL.md              Claude Skill 定义文件
├── scripts/
│   ├── pindou_generate.py   核心生成脚本（裁剪/降采样/限色/匹配/渲染）
│   └── pindou_palette.py    MARD 291色色卡数据
└── examples/
    ├── back_to_the_future_input.png     示例原图
    ├── back_to_the_future_preview.png   示例像素化预览
    ├── back_to_the_future_pattern.png   示例拼豆图纸
    └── back_to_the_future_legend.png    示例用料清单
```

## 常见调整

- **颜色太多、买不起豆子**：把 `--colors` 降到 20-25 重新生成
- **想要更清晰的细节**：把 `--grid` 提高到 87（需要 3×3=9 块板）
- **颜色偏灰/发脏**：多半是限色数太低导致聚类centroid偏离，适当调高 `--colors`
