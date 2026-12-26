CUSTOM_RATIO = "自定义宽高"

ASPECT_RATIOS = {
    "1:1 (方形)": (1, 1),
    "4:3 (横)": (4, 3),
    "3:4 (竖)": (3, 4),
    "3:2 (横)": (3, 2),
    "2:3 (竖)": (2, 3),
    "16:9 (横屏)": (16, 9),
    "9:16 (竖屏)": (9, 16),
    "21:9 (宽银幕)": (21, 9),
}

RATIO_OPTIONS = [*ASPECT_RATIOS.keys(), CUSTOM_RATIO]

# 分辨率级别按官方 Resolution Selector 的口径换算：1 MP = 1024×1024 像素
RESOLUTION_LEVELS = {
    "0.2 MP": 0.2,
    "0.25 MP": 0.25,
    "0.3 MP": 0.3,
    "0.4 MP": 0.4,
    "0.5 MP": 0.5,
    "0.6 MP": 0.6,
    "0.7 MP": 0.7,
    "0.8 MP": 0.8,
    "0.9 MP": 0.9,
    "0.98 MP (768p)": 0.98,
    "1.0 MP": 1.0,
    "1.5 MP": 1.5,
    "2.0 MP": 2.0,
    "2.25 MP": 2.25,
    "4.0 MP (2K)": 4.0,
}

LEVEL_OPTIONS = list(RESOLUTION_LEVELS.keys())

STEP_OPTIONS = ["8", "16", "32"]
