# -*- coding: utf-8 -*-
"""ExprLab —— 表情手选 → Qwen 图生图表情编辑指令。

只有表情一页：模式（单张 / 四宫格 2×2 / 3×2 图鉴）+ 分组 chips + 表情卡片（带实测缩略图）。
数据源是本插件自己的 presets/expr_library.json，改文件即生效。
"""
from __future__ import annotations

__version__ = "0.2.0"

from .expr_node import ExprLabPicker, ExprLabBatch, register_routes

NODE_CLASS_MAPPINGS = {
    "ExprLabPicker": ExprLabPicker,
    "ExprLabBatch": ExprLabBatch,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "ExprLabPicker": "★ 表情手选 · ExprLab",
    "ExprLabBatch": "★ 表情多选 · 4/8连发（ExprLab）",
}

WEB_DIRECTORY = "./js"

register_routes()

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS",
           "WEB_DIRECTORY", "__version__"]

print(f"[ExprLab] v{__version__} 已加载：{list(NODE_CLASS_MAPPINGS)}")
