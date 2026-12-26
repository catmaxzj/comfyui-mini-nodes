import logging

import numpy as np
import torch

from .nodes_color_match import resize_float

logger = logging.getLogger(__name__)

MIN_PIXELS = 50
CHUNK_PIXELS = 4_000_000

# =========================================================
# 核心统计量 / 仿射变换计算（只在两个锚点帧上计算一次）
# 所有方法统一为 corrected = x @ matrix + offset
# =========================================================

def compute_linear_affine(t_pixels, r_pixels):
    t_mean, t_std = np.mean(t_pixels, axis=0), np.std(t_pixels, axis=0)
    r_mean, r_std = np.mean(r_pixels, axis=0), np.std(r_pixels, axis=0)
    scale = np.clip(r_std / (t_std + 1e-5), 0.5, 2.0)
    matrix = np.diag(scale).astype(np.float32)
    offset = (r_mean - t_mean * scale).astype(np.float32)
    return matrix, offset

def compute_mean_affine(t_pixels, r_pixels):
    matrix = np.eye(3, dtype=np.float32)
    offset = (np.mean(r_pixels, axis=0) - np.mean(t_pixels, axis=0)).astype(np.float32)
    return matrix, offset

def compute_mkl_affine(t_pixels, r_pixels):
    mu_t = np.mean(t_pixels, axis=0)
    mu_r = np.mean(r_pixels, axis=0)

    cov_t = np.cov(t_pixels - mu_t, rowvar=False) + np.eye(3) * 1e-6
    cov_r = np.cov(r_pixels - mu_r, rowvar=False) + np.eye(3) * 1e-6

    try:
        evals_t, evecs_t = np.linalg.eigh(cov_t)
        inv_sqrt_t = evecs_t @ np.diag(1.0 / np.sqrt(np.maximum(evals_t, 1e-6))) @ evecs_t.T

        evals_r, evecs_r = np.linalg.eigh(cov_r)
        sqrt_r = evecs_r @ np.diag(np.sqrt(np.maximum(evals_r, 0))) @ evecs_r.T

        matrix = (sqrt_r @ inv_sqrt_t).T
    except np.linalg.LinAlgError:
        matrix = np.diag(np.std(r_pixels, axis=0) / (np.std(t_pixels, axis=0) + 1e-6))

    matrix = matrix.astype(np.float32)
    offset = (mu_r - mu_t @ matrix).astype(np.float32)
    return matrix, offset

# =========================================================
# 帧号 / 强度曲线
# =========================================================

def resolve_frame_index(frame, num_frames, label):
    """1-based 正帧号；负数从末尾数（-1 为最后一帧）；越界夹到有效范围。"""
    raw = num_frames + frame if frame < 0 else max(frame, 1) - 1
    idx = min(max(raw, 0), num_frames - 1)
    if idx != raw:
        logger.warning("[mini_video_color_match] %s=%s 超出范围 1..%d，已使用第 %d 帧", label, frame, num_frames, idx + 1)
    return idx

def compute_strength_curve(num_frames, start_frame, start_strength, end_frame, end_strength):
    """start_frame 之前取 start_strength，之后在 [start_frame, end_frame] 线性过渡到 end_strength 并保持不变；
    end_frame <= start_frame 时在 start_frame 处直接切换。帧号均为 1-indexed，end_frame=-1 表示末帧。"""
    s_idx = max(start_frame - 1, 0)
    e_idx = num_frames - 1 if end_frame == -1 else end_frame - 1
    idx = np.arange(num_frames, dtype=np.float32)

    if e_idx <= s_idx:
        return np.where(idx < s_idx, start_strength, end_strength).astype(np.float32)

    t = np.clip((idx - s_idx) / (e_idx - s_idx), 0.0, 1.0)
    return (start_strength + (end_strength - start_strength) * t).astype(np.float32)

def select_mask_frame(mask_tensor, frame_idx, target_hw):
    """取与锚点帧同序号的遮罩帧（不足时取最后一帧），并缩放到锚点帧分辨率。"""
    m = mask_tensor.cpu().float().numpy()
    if m.ndim == 2:
        m = m[None, ..., None]
    elif m.ndim == 3:
        m = m[..., None]
    m = m[min(frame_idx, m.shape[0] - 1)]
    if m.shape[0] != target_hw[0] or m.shape[1] != target_hw[1]:
        m = resize_float(m[..., 0], target_hw[1], target_hw[0])[..., None]
    return m

# =========================================================
# 节点主体
# =========================================================

class mini_video_color_match:
    DESCRIPTION = "用参考视频（或单张参考图）的指定帧为视频校色。参考输入为单张图像时，仅使用该图像作为参考锚点。"

    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "target_video": ("IMAGE",),
                "ref_video": ("IMAGE",),
                "target_frame": ("INT", {
                    "default": 1, "min": -999999, "max": 999999,
                    "tooltip": "target_video 中作为校色锚点的帧（从 1 开始；-1 表示最后一帧；越界自动夹到有效范围）",
                }),
                "ref_frame": ("INT", {
                    "default": 1, "min": -999999, "max": 999999,
                    "tooltip": "ref_video 中作为参考锚点的帧（从 1 开始；-1 表示最后一帧；接单张参考图时始终为第 1 帧）",
                }),
                "method": (["Linear", "Mean", "MKL"], {
                    "default": "Linear",
                    "tooltip": "Linear: 遮罩校色,RGB独立缩放,色彩参考最直接\nMean: 遮罩校色,平移均值保留原图对比度\nMKL: 无遮罩,通用全局映射,快捷校色最方便"
                }),
                "start_frame": ("INT", {"default": 1, "min": 1, "max": 999999}),
                "start_strength": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 1.0, "step": 0.01}),
                "end_frame": ("INT", {"default": -1, "min": -1, "max": 999999,
                                       "tooltip": "-1 表示视频最后一帧"}),
                "end_strength": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 1.0, "step": 0.01}),
            },
            "optional": {
                "target_mask": ("MASK",),
                "ref_mask": ("MASK",),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("video",)
    FUNCTION = "match"
    CATEGORY = "mini_nodes"

    def match(self, target_video, ref_video, target_frame, ref_frame, method,
              start_frame, start_strength, end_frame, end_strength,
              target_mask=None, ref_mask=None):

        num_frames = target_video.shape[0]
        t_idx = resolve_frame_index(target_frame, num_frames, "target_frame")
        r_idx = resolve_frame_index(ref_frame, ref_video.shape[0], "ref_frame")

        t_anchor = target_video[t_idx].cpu().float().numpy()
        r_anchor = ref_video[r_idx].cpu().float().numpy()

        if target_mask is not None:
            tm = select_mask_frame(target_mask, t_idx, t_anchor.shape[:2])
        else:
            tm = np.ones((t_anchor.shape[0], t_anchor.shape[1], 1), dtype=np.float32)

        if ref_mask is not None:
            rm = select_mask_frame(ref_mask, r_idx, r_anchor.shape[:2])
        else:
            rm = np.ones((r_anchor.shape[0], r_anchor.shape[1], 1), dtype=np.float32)

        t_pixels = t_anchor[tm[..., 0] > 0.1]
        r_pixels = r_anchor[rm[..., 0] > 0.1]

        if len(t_pixels) < MIN_PIXELS or len(r_pixels) < MIN_PIXELS:
            logger.warning(
                "[mini_video_color_match] 锚点帧有效像素过少 (target=%d, ref=%d)，低于阈值 %d，跳过校色",
                len(t_pixels), len(r_pixels), MIN_PIXELS,
            )
            return (target_video,)

        if method == "Linear":
            matrix, offset = compute_linear_affine(t_pixels, r_pixels)
        elif method == "Mean":
            matrix, offset = compute_mean_affine(t_pixels, r_pixels)
        elif method == "MKL":
            matrix, offset = compute_mkl_affine(t_pixels, r_pixels)
        else:
            matrix, offset = np.eye(3, dtype=np.float32), np.zeros(3, dtype=np.float32)

        weights = compute_strength_curve(
            num_frames, start_frame, start_strength, end_frame, end_strength
        )

        device = target_video.device
        matrix_t = torch.from_numpy(matrix).to(device)
        offset_t = torch.from_numpy(offset).to(device)
        weights_t = torch.from_numpy(weights).to(device).view(-1, 1, 1, 1)

        frame_pixels = target_video.shape[1] * target_video.shape[2]
        frames_per_chunk = max(1, CHUNK_PIXELS // max(frame_pixels, 1))

        out = torch.empty(target_video.shape, dtype=torch.float32, device=device)
        for start in range(0, num_frames, frames_per_chunk):
            end = min(start + frames_per_chunk, num_frames)
            chunk = target_video[start:end].to(dtype=torch.float32)
            corrected = torch.matmul(chunk, matrix_t) + offset_t
            blended = chunk + (corrected - chunk) * weights_t[start:end]
            out[start:end] = blended.clamp(0.0, 1.0)

        return (out,)
