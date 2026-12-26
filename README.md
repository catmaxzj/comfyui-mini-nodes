# ComfyUI Mini Nodes

[![License](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![ComfyUI](https://img.shields.io/badge/ComfyUI-0.49.0%2B-green)](https://github.com/comfyanonymous/ComfyUI)

English | [**中文说明**](README_zh.md)

A small collection of ComfyUI custom nodes: a parameterized resolution selector, image and video color matching, and metadata-aware image saving.

## What's new in v1.1.0

- **`mini_resolution` rebuilt**: the long per-model preset list is replaced by three parameters: `长宽比` (aspect ratio), `分辨率级别` (resolution level) and `边长步进` (side step). It uses the same math as the official `Resolution Selector`. Selecting `自定义宽高` in the aspect-ratio menu hides the level/step widgets and shows manual width/height inputs. A dedicated `0.98 MP (768p)` level is included: `16:9` with step `32` gives `1344×768` (MiniMax H3 official 768p), `9:16` gives `768×1344`.
- **`mini_video_color_match` rebuilt**: no more separate anchor screenshots. Connect `target_video` and `ref_video` (the reference may be a video or a single image) and pick anchor frames with `target_frame` / `ref_frame` (default frame 1, negative indices supported). The color transform is applied as a chunked affine transform on the target device; the `cv2` dependency is removed.
- **`mini_color_match`**: `cv2` dependency removed; output is always float32 (fixes MKL producing float64); `Linear` scaling is clamped to `[0.5, 2.0]`.
- **`mini_image_save`**: naming now matches the official `Save Image` node; `文件名头` defaults to empty and falls back to `ComfyUI`.
- **Breaking changes**: `mini_resolution` widgets were replaced; `mini_video_color_match` removed `target_image` / `ref_image` and added `ref_video` / `target_frame` / `ref_frame`. Old workflows need to be reconfigured or reconnected.
- No node depends on `cv2` anymore; only ComfyUI's bundled `torch`, `numpy` and `Pillow` are used.

---

## 🔍 mini_resolution — Parameterized resolution selector

![mini_resolution](assets/mini_resolution.png)

Computes width and height from aspect ratio, resolution level and side step, using the same formula as the official `Resolution Selector`:

```text
total_pixels = level(MP) × 1024²
scale        = sqrt(total_pixels / (ratio_w × ratio_h))
width        = round(ratio_w × scale / step) × step
height       = round(ratio_h × scale / step) × step
```

- **Aspect ratio**: `1:1`, `4:3`, `3:4`, `3:2`, `2:3`, `16:9`, `9:16`, `21:9`, `自定义宽高` (custom width/height)
- **Resolution level**: `0.2 / 0.25 / 0.3 / 0.4 / 0.5 / 0.6 / 0.7 / 0.8 / 0.9 / 0.98 (768p) / 1.0 / 1.5 / 2.0 / 2.25 / 4.0 (2K) MP`
- **Side step**: `8`, `16`, `32` (hover each option for its hint: 8 is common for Krea 2, 16 is required by MOSS Image, 32 is recommended for Qwen Image 2.1 and required by MiniMax H3)
- **Custom width / height**: shown when aspect ratio is `自定义宽高`; `64–8192`, default `1024×1024`
- **Outputs**: `宽度 (Width)` and `高度 (Height)` (INT)

![mini_resolution custom size](assets/mini_resolution_custom.png)

**Common combinations**

| Use case | Aspect ratio | Level | Step | Output |
|---|---|---|---|---|
| Krea 2 RAW / default | 1:1 | 1.0 MP | 8 | 1024×1024 |
| Krea 2 Turbo 1K–2K | 1:1 | 4.0 MP (2K) | 8 | 2048×2048 |
| Krea 2 Turbo 16:9 2K | 16:9 | 2.25 MP | 8 | 2048×1152 |
| MOSS Image (recommended 1M / 1.5M / 2M) | 1:1 | 1.0 / 1.5 / 2.0 MP | 16 | 1024×1024 / 1248×1248 / 1456×1456 |
| MOSS Image 3:2 1M | 3:2 | 1.0 MP | 16 | 1248×832 |
| Qwen Image 2.1 1K / 2K | 1:1 | 1.0 / 4.0 MP | 32 | 1024×1024 / 2048×2048 |
| Qwen Image 2.1 16:9 2K | 16:9 | 4.0 MP (2K) | 32 | 2720×1536 |
| MiniMax H3 768p landscape | 16:9 | 0.98 MP (768p) | 32 | 1344×768 |
| MiniMax H3 768p portrait | 9:16 | 0.98 MP (768p) | 32 | 768×1344 |

**Model notes**

- **MOSS Image**: recommended 1M / 1.5M / 2M total pixels; extrapolates from 0.25M (512×512) to 4M; any aspect ratio, width and height must be multiples of 16.
- **Qwen Image 2.1**: default 1MP (1024×1024), native 2K at 4MP (2048×2048); multiples of 32 are preferred. The official 2K table lists 1:1 `2048×2048`, 4:3 `2400×1792`, 3:4 `1792×2400`, 3:2 `2528×1696`, 2:3 `1696×2528`, 16:9 `2752×1536`, 9:16 `1536×2752`; use `自定义宽高` when those exact sizes are required.
- **Krea 2**: RAW supports up to 1024 px per side; Turbo supports 1024–2048 px per side (1K–2K). The official template uses 1MP with step 8; documented examples are 4.0MP 1:1 → 2048×2048 and 2.25MP 16:9 → 2048×1152.
- **MiniMax H3 video**: 768 px short edge, area capped at 768×1344, width and height must be multiples of 32. At 16:9 with step 32:

  | Level | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 | **0.98** |
  |---|---|---|---|---|---|---|---|---|---|
  | Output | 608×352 | 736×416 | 864×480 | 960×544 | 1056×608 | 1152×640 | 1216×672 | 1280×736 | **1344×768** |

  Do not use 1.0 MP for 16:9: it resolves to 1376×768, above the 768×1344 area limit.

---

## 🎨 mini_color_match — Image color matching

![mini_color_match](assets/mini_color_match.png)

Matches the color of a target image to a reference image (or masked regions of both). Useful for fixing color shifts from editing models, skin-tone alignment in outpainting and stylized grading.

**Inputs**

- `target_image`, `ref_image`: target and reference images
- `method`:
  - `Linear`: matches mean and std per RGB channel (scale clamped to `0.5–2.0`); direct choice with masks
  - `Mean`: shifts the mean only and keeps the target contrast; most stable with masks
  - `MKL`: covariance whitening + reference recolor (3×3 linear transform); best for full-frame mapping
  - `Wavelet`: resizes the reference to the target size and transfers a σ=15 Gaussian low-frequency difference; best for identical compositions
- `strength`: `0.0–1.0` blend
- `target_mask`, `ref_mask` (optional): statistics are sampled at each image's native resolution; masks only select which pixels are sampled, the correction applies to the whole image; masks are resized automatically; sampling threshold `> 0.1`

Output is always float32 and no `cv2` is required.

---

## 🎬 mini_video_color_match — Video color matching

![mini_video_color_match](assets/mini_video_color_match.png)

Color-matches a whole clip to a reference video (or a single reference image). Anchor frames are picked by frame index directly from the inputs, no screenshots needed.

**Inputs**

- `target_video`: video frames to correct
- `ref_video`: reference video **or a single image** (a single image is always treated as frame 1)
- `target_frame` / `ref_frame`: anchor frame indices, default `1` (1-based; `-1` means the last frame; out-of-range values are clamped and logged)
- `method`: `Linear` / `Mean` / `MKL`
- `start_frame` / `start_strength` / `end_frame` / `end_strength`: strength curve. Frames before `start_frame` use `start_strength`, frames between `start_frame` and `end_frame` ramp linearly, and frames after `end_frame` use `end_strength`; `end_frame = -1` means the last frame; when `end_frame <= start_frame` the strength switches at `start_frame`
- `target_mask` / `ref_mask` (optional): multi-frame masks use the frame with the same index as the anchor frame (or the last available frame), resized to the anchor frame

**Notes**

- Global transform parameters are computed once from the two anchor frames and then applied to every frame (no drift or flicker).
- All three methods are expressed as a per-pixel affine transform `x @ M + b`, executed in chunks of about 4M pixels on `target_video`'s original device, keeping peak memory bounded; output is float32.
- `Linear` scale is also clamped to `[0.5, 2.0]`; if either anchor has fewer than 50 valid pixels the node skips the correction and returns the video unchanged.
- Masks only select pixels used for statistics; the correction applies to the whole frame.

---

## 💾 mini_image_save — Image save with workflow metadata

![mini_image_save](assets/mini_image_save.png)

Uses the same naming rules as the official `Save Image` node, with a toggle for embedding workflow metadata in the PNG.

**Inputs**

- `图像`: image(s) to save
- `文件名头`: empty by default; empty or whitespace-only falls back to `ComfyUI`
- `保存工作流`: enabled by default; writes `prompt` and `extra_pnginfo`

**Naming rules**

- The prefix is passed to `folder_paths.get_save_image_path`, so subfolders (e.g. `foo/bar`, path traversal rejected) and official placeholders work
- File format: `{prefix}_{5-digit counter}_.png`; the counter continues from existing files
- Placeholders:

| Placeholder | Example | Expanded by |
|---|---|---|
| `%date:yyyy-MM-dd%` and other date formats | `2026-12-26` | Frontend (`web/mini_image_save.js`) |
| `%NodeTitle.widget%` / `%NodeName.widget%` | `%Empty Latent Image.width%` | Frontend |
| `%width%`, `%height%` | `1024` | Backend |
| `%year%`, `%month%`, `%day%`, `%hour%`, `%minute%`, `%second%` | `2026`, `12`, … | Backend |
| `%batch_num%` | index inside the batch (starting at 0) | Backend |

Examples: empty → `ComfyUI_00001_.png`; `Krea2_%date:yyyy-MM-dd%/portrait_%batch_num%` → `Krea2_2026-12-26/portrait_0_00001_.png`.

---

## 🚀 Installation

1. Go to `ComfyUI/custom_nodes/` and run:
   ```bash
   git clone https://github.com/catmaxzj/comfyui-mini-nodes.git
   ```
2. Restart ComfyUI and refresh the browser page (the frontend extensions under `web/` provide dynamic widgets and filename placeholder expansion).
3. No extra dependencies; only ComfyUI's bundled `torch`, `numpy` and `Pillow` are used.

📜 License: MIT, see [LICENSE](LICENSE).
