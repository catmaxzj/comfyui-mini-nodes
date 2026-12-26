# ComfyUI Mini Nodes

[![License](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![ComfyUI](https://img.shields.io/badge/ComfyUI-0.49.0%2B-green)](https://github.com/comfyanonymous/ComfyUI)

[**English**](README.md) | 中文

一组简洁的 ComfyUI 自定义节点：参数化分辨率选择、图像与视频校色、带工作流元数据的图片保存。

## v1.1.0 更新说明

- **`mini_resolution` 重构**：取消按模型分类的预设长列表，改为 `长宽比` + `分辨率级别` + `边长步进` 三个参数，计算方式与官方 `Resolution Selector` 一致。`长宽比` 选择 `自定义宽高` 时隐藏分辨率和步进，改为手动输入宽高；内置 `0.98 MP (768p)` 档位：`16:9` + 步进 `32` 得到 `1344×768`（MiniMax H3 官方 768p），`9:16` 得到 `768×1344`。
- **`mini_video_color_match` 重构**：不再需要单独截取锚点图。直接连接 `target_video` 与 `ref_video`（参考可以是视频，也可以是单张参考图），通过 `target_frame` / `ref_frame` 选择锚点帧（默认第 1 帧，支持负数帧号）。计算改为在目标设备上分块执行的仿射变换，移除 `cv2` 依赖。
- **`mini_color_match`**：移除 `cv2` 依赖；输出固定为 float32（修复 MKL 输出 float64 的问题）；`Linear` 缩放限制在 `[0.5, 2.0]`。
- **`mini_image_save`**：命名规则与官方 `Save Image` 对齐；`文件名头` 默认留空，留空时使用 `ComfyUI`。
- **不兼容旧版**：`mini_resolution` 的输入项已全部更换；`mini_video_color_match` 移除了 `target_image` / `ref_image`，新增 `ref_video` / `target_frame` / `ref_frame`。旧工作流需要重新选择参数或重新连线。
- 所有节点不再依赖 `cv2`，只使用 ComfyUI 自带的 `torch`、`numpy`、`Pillow`。

---

## 🔍 mini_resolution — 参数化分辨率选择

![mini_resolution](assets/mini_resolution.png)

按“长宽比 × 分辨率级别 × 边长步进”计算宽高，计算方式与官方 `Resolution Selector` 一致：

```text
总像素 = 分辨率级别(MP) × 1024²
scale  = sqrt(总像素 / (宽比 × 高比))
宽度   = round(宽比 × scale / 步进) × 步进
高度   = round(高比 × scale / 步进) × 步进
```

- **长宽比**：`1:1`、`4:3`、`3:4`、`3:2`、`2:3`、`16:9`、`9:16`、`21:9`、`自定义宽高`
- **分辨率级别**：`0.2 / 0.25 / 0.3 / 0.4 / 0.5 / 0.6 / 0.7 / 0.8 / 0.9 / 0.98 (768p) / 1.0 / 1.5 / 2.0 / 2.25 / 4.0 (2K) MP`
- **边长步进**：`8`、`16`、`32`（悬停各选项可看说明：8 = Krea 2 常用；16 = MOSS Image 必须；32 = Qwen Image 2.1 建议、MiniMax H3 必须）
- **自定义宽高**：长宽比选择 `自定义宽高` 时出现，`64–8192`，默认 `1024×1024`
- **输出**：`宽度 (Width)`、`高度 (Height)` 两个 INT

![mini_resolution 自定义宽高](assets/mini_resolution_custom.png)

**常用组合**

| 场景 | 长宽比 | 分辨率级别 | 边长步进 | 输出 |
|---|---|---|---|---|
| Krea 2 RAW / 默认 | 1:1 | 1.0 MP | 8 | 1024×1024 |
| Krea 2 Turbo 1K–2K | 1:1 | 4.0 MP (2K) | 8 | 2048×2048 |
| Krea 2 Turbo 16:9 2K | 16:9 | 2.25 MP | 8 | 2048×1152 |
| MOSS Image（推荐 1M / 1.5M / 2M） | 1:1 | 1.0 / 1.5 / 2.0 MP | 16 | 1024×1024 / 1248×1248 / 1456×1456 |
| MOSS Image 3:2 1M | 3:2 | 1.0 MP | 16 | 1248×832 |
| Qwen Image 2.1 1K / 2K | 1:1 | 1.0 / 4.0 MP | 32 | 1024×1024 / 2048×2048 |
| Qwen Image 2.1 16:9 2K | 16:9 | 4.0 MP (2K) | 32 | 2720×1536 |
| MiniMax H3 768p 横屏 | 16:9 | 0.98 MP (768p) | 32 | 1344×768 |
| MiniMax H3 768p 竖屏 | 9:16 | 0.98 MP (768p) | 32 | 768×1344 |

**模型分辨率参考**

- **MOSS Image**：推荐总像素 1M / 1.5M / 2M；可外推到 0.25M（512×512）–4M；任意长宽比，宽高必须是 16 的倍数。
- **Qwen Image 2.1**：默认 1MP（1024×1024），原生 2K 用 4MP（2048×2048）；建议宽高为 32 的倍数。官方 README 的 2K 比例表为 1:1 `2048×2048`、4:3 `2400×1792`、3:4 `1792×2400`、3:2 `2528×1696`、2:3 `1696×2528`、16:9 `2752×1536`、9:16 `1536×2752`；需要这些精确尺寸时请选 `自定义宽高`。
- **Krea 2**：RAW 单边不超过 1024；Turbo 单边 1024–2048（1K–2K）；官方模板默认 1MP + 步进 8，文档示例 4.0MP 1:1 → 2048×2048、2.25MP 16:9 → 2048×1152。
- **MiniMax H3 视频**：短边 768，面积上限 768×1344，宽高必须是 32 的倍数。16:9 + 步进 32 时各档位：

  | 级别 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 | **0.98** |
  |---|---|---|---|---|---|---|---|---|---|
  | 输出 | 608×352 | 736×416 | 864×480 | 960×544 | 1056×608 | 1152×640 | 1216×672 | 1280×736 | **1344×768** |

  不要使用 1.0 MP（16:9 会得到 1376×768，超出 768×1344 面积上限）。

---

## 🎨 mini_color_match — 图像校色

![mini_color_match](assets/mini_color_match.png)

用参考图（或参考图上的遮罩区域）给目标图校色，适合编辑模型偏色修正、扩图肤色对齐、风格化调色。

**输入**

- `target_image`、`ref_image`：目标图与参考图
- `method`：
  - `Linear`：分别匹配 R/G/B 的均值与标准差（缩放限制在 `0.5–2.0`），有遮罩时最直接
  - `Mean`：只平移均值，保留目标图对比度，有遮罩时最稳定
  - `MKL`：协方差白化 + 参考分布重着色（3×3 线性变换），无遮罩全局映射首选
  - `Wavelet`：参考图缩放到目标尺寸后，用 σ=15 的高斯低频差做白平衡迁移，适合同构图 / 同机位
- `strength`：`0.0–1.0` 强度混合
- `target_mask`、`ref_mask`（可选）：各自在原始分辨率下统计；遮罩只决定参与统计的像素，校色作用于整张图；分辨率不同会自动缩放；阈值 `> 0.1`

输出固定为 float32，不依赖 `cv2`。

---

## 🎬 mini_video_color_match — 视频校色

![mini_video_color_match](assets/mini_video_color_match.png)

直接用参考视频（或单张参考图）给整段视频校色，锚点帧在输入视频里按帧号选取，无需提前截图。

**输入**

- `target_video`：要校色的视频帧序列
- `ref_video`：参考视频**或单张参考图**（单张图像时始终使用第 1 帧）
- `target_frame` / `ref_frame`：锚点帧号，默认 `1`（从 1 开始；`-1` 表示最后一帧；越界自动夹到有效范围并记录日志）
- `method`：`Linear` / `Mean` / `MKL`
- `start_frame` / `start_strength` / `end_frame` / `end_strength`：强度曲线。`start_frame` 之前取 `start_strength`，`[start_frame, end_frame]` 线性过渡，之后取 `end_strength`；`end_frame = -1` 表示最后一帧；`end_frame <= start_frame` 时在 `start_frame` 处直接切换
- `target_mask` / `ref_mask`（可选）：多帧遮罩取与锚点帧同序号的一帧（帧数不足取最后一帧），并缩放到锚点帧分辨率

**说明**

- 只在两个锚点帧上计算一次全局变换（固定参数，逐帧不漂移、不闪烁），再应用到整段视频。
- 三种方法统一为像素级仿射变换 `x @ M + b`，在 `target_video` 原设备上按约 400 万像素一块分块执行，峰值显存/内存有上限，输出 float32。
- `Linear` 缩放同样限制在 `[0.5, 2.0]`；有效像素少于 50 时跳过校色并原样返回视频。
- 遮罩只影响统计像素，校色作用于整帧。

---

## 💾 mini_image_save — 带工作流元数据的图片保存

![mini_image_save](assets/mini_image_save.png)

命名规则与官方 `Save Image` 对齐，通过 `保存工作流` 开关决定是否把工作流写入 PNG 元数据。

**输入**

- `图像`：要保存的图像
- `文件名头`：默认留空；留空或纯空白时使用 `ComfyUI`
- `保存工作流`：默认开启，写入 `prompt` 与 `extra_pnginfo`

**命名规则**

- 前缀原样传给 `folder_paths.get_save_image_path`，支持子目录（如 `foo/bar`，越界会被拒绝）和官方占位符
- 文件名格式：`{前缀}_{5 位编号}_.png`，编号从已有文件中自动递增
- 占位符：

| 占位符 | 示例 | 展开位置 |
|---|---|---|
| `%date:yyyy-MM-dd%` 等日期格式 | `2026-12-26` | 前端（`web/mini_image_save.js`） |
| `%节点标题.控件名%` / `%节点名称.控件名%` | `%Empty Latent Image.width%` | 前端 |
| `%width%`、`%height%` | `1024` | 后端 |
| `%year%`、`%month%`、`%day%`、`%hour%`、`%minute%`、`%second%` | `2026`、`12`… | 后端 |
| `%batch_num%` | 批内序号（从 0 开始） | 后端 |

示例：空值 → `ComfyUI_00001_.png`；`Krea2_%date:yyyy-MM-dd%/portrait_%batch_num%` → `Krea2_2026-12-26/portrait_0_00001_.png`。

---

## 🚀 安装

1. 进入 `ComfyUI/custom_nodes/` 目录：
   ```bash
   git clone https://github.com/catmaxzj/comfyui-mini-nodes.git
   ```
2. 重启 ComfyUI 并刷新浏览器页面（`web/` 下的前端扩展负责动态控件和文件名占位符展开）。
3. 本项目无额外依赖，只使用 ComfyUI 自带的 `torch`、`numpy` 和 `Pillow`。

📜 许可证：MIT，详见 [LICENSE](LICENSE)。
