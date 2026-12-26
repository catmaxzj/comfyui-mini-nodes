import math

from .presets import (
    ASPECT_RATIOS,
    CUSTOM_RATIO,
    RATIO_OPTIONS,
    RESOLUTION_LEVELS,
    LEVEL_OPTIONS,
    STEP_OPTIONS,
)


class mini_resolution:
    DESCRIPTION = "计算方式与官方 Resolution Selector 一致：总像素 = 分辨率级别 × 1024²，按长宽比分配后，宽高分别四舍五入到边长步进的整数倍。"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "长宽比": (RATIO_OPTIONS, {
                    "default": "1:1 (方形)",
                    "tooltip": "选择“自定义宽高”时隐藏分辨率级别与边长步进，改为手动输入宽度和高度。",
                }),
                "分辨率级别": (LEVEL_OPTIONS, {
                    "default": "1.0 MP",
                    "tooltip": "总像素预算（1 MP = 1024×1024）。0.98 MP 对应 MiniMax H3 768p：16:9 + 步进 32 → 1344×768。",
                }),
                "边长步进": (STEP_OPTIONS, {
                    "default": "8",
                    "tooltip": "宽高各自取整到所选步进的整数倍。",
                }),
            },
            "optional": {
                "自定义宽度": ("INT", {"default": 1024, "min": 64, "max": 8192, "step": 8}),
                "自定义高度": ("INT", {"default": 1024, "min": 64, "max": 8192, "step": 8}),
            },
        }

    RETURN_TYPES = ("INT", "INT")
    RETURN_NAMES = ("宽度 (Width)", "高度 (Height)")
    FUNCTION = "run"
    CATEGORY = "mini_nodes"

    def run(self, 长宽比, 分辨率级别, 边长步进, 自定义宽度=1024, 自定义高度=1024):
        if 长宽比 == CUSTOM_RATIO:
            return (自定义宽度, 自定义高度)

        w_ratio, h_ratio = ASPECT_RATIOS[长宽比]
        total_pixels = RESOLUTION_LEVELS[分辨率级别] * 1024 * 1024
        scale = math.sqrt(total_pixels / (w_ratio * h_ratio))
        multiple = int(边长步进)
        width = round(w_ratio * scale / multiple) * multiple
        height = round(h_ratio * scale / multiple) * multiple
        return (width, height)
