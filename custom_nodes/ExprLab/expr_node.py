# -*- coding: utf-8 -*-
"""ExprLab 节点：手选表情 → 输出 Qwen 图生图编辑指令（单张 / 四宫格 2×2 / 3×2 图鉴）。

设计照 OutfitLab：
  · 只有表情一页，不碰角色 / 画风 / 服装。
  · 面板点卡片选表情，写回节点「表情」widget（存 item id，多选用逗号分隔）。
  · 表情库是 presets/expr_library.json，改文件即生效（带 mtime 缓存）。
"""
from __future__ import annotations
import json, os

try:                      # 只有在 ComfyUI 里才有；独立跑装配测试时允许缺失
    import folder_paths  # noqa: F401
except Exception:
    folder_paths = None
try:
    from aiohttp import web
except Exception:         # 独立测试环境可能没有 aiohttp
    web = None

from . import expr_core as C

HERE = os.path.dirname(os.path.abspath(__file__))
ROUTE = "/exprlab"
THUMB_DIR = os.path.join(HERE, "presets", "thumbs")


class ExprLabPicker:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "随机种子": ("INT", {"default": 0, "min": 0, "max": 0xFFFFFFFF}),
                "每次重随机": ("BOOLEAN", {"default": False}),
            },
            "optional": {
                # 「模式」和「表情」由面板写入；表情为空时按种子随机
                "模式": (C.MODES, {"default": "单张编辑"}),
                "表情": ("STRING", {"default": "smile_soft"}),   # 面板写这里，存 item id（多选逗号分隔）
                "保留句": ("STRING", {"default": C.DEFAULT_LOCK, "multiline": True}),
                "前缀": ("STRING", {"default": ""}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("提示词", "自检报告", "元数据")
    FUNCTION = "generate"
    CATEGORY = "Qwen2.1/ExprLab"

    @classmethod
    def IS_CHANGED(cls, 每次重随机=True, **kw):
        import time
        return time.time() if 每次重随机 else 0

    def generate(self, 随机种子=0, 每次重随机=False, 模式="单张编辑", 表情="smile_soft",
                 保留句=C.DEFAULT_LOCK, 前缀=""):
        text, rep, meta = C.build(模式, 表情, lock=保留句, prefix=前缀, seed=随机种子)
        if 每次重随机 and not C._parse_ids(表情):
            rep = "（每次重随机：按种子在库里换一个/一组）\n" + rep
        return (text, rep, meta)


class ExprLabBatch:
    """★ 表情多选 · 4/8连发：面板选张数（4 张 / 8 张）+ 8 个槽位各自选表情。
    输出 提示词1..8 → 每条生成分支的 TextEncodeQwenImage21.prompt；
    未选 / 超出张数的槽位直接输出 ExecutionBlocker(None)，对应分支整条跳过（不采样、不存图）。
    """

    @classmethod
    def INPUT_TYPES(cls):
        ch = C.slot_choices()
        req = {
            "张数": (C.BATCH_COUNTS, {"default": "4 张",
                                    "tooltip": "4 张 = 只跑槽位 1-4；8 张 = 槽位 1-8 全开"}),
        }
        for i in range(1, C.BATCH_SLOTS + 1):
            req[f"表情{i}"] = (ch, {"default": ch[0],
                                     "tooltip": f"槽位 {i}：未选 = 该分支不生成；🎲 随机 = 按随机种子抽一个"})
        return {
            "required": req,
            "optional": {
                "随机种子": ("INT", {"default": 0, "min": 0, "max": 0xFFFFFFFF}),
                "保留句": ("STRING", {"default": C.DEFAULT_LOCK, "multiline": True}),
                "前缀": ("STRING", {"default": ""}),
            },
        }

    RETURN_TYPES = tuple(["STRING"] * C.BATCH_SLOTS) + ("STRING",)
    RETURN_NAMES = tuple([f"提示词{i}" for i in range(1, C.BATCH_SLOTS + 1)]) + ("说明",)
    FUNCTION = "generate"
    CATEGORY = "Qwen2.1/ExprLab"

    def generate(self, 张数="4 张", 随机种子=0, 保留句=C.DEFAULT_LOCK, 前缀="", **kw):
        slots = [kw.get(f"表情{i}") for i in range(1, C.BATCH_SLOTS + 1)]
        prompts, rep, meta = C.build_batch(张数, slots, lock=保留句, prefix=前缀, seed=随机种子)
        try:
            from comfy_execution.graph_utils import ExecutionBlocker
        except Exception:                                   # 独立测试环境
            ExecutionBlocker = None
        outs = []
        for p in prompts:
            if p:
                outs.append(p)
            elif ExecutionBlocker is not None:
                outs.append(ExecutionBlocker(None))     # 该分支被挡住：静默跳过
            else:
                outs.append("")
        return tuple(outs) + (rep + "\n" + meta,)


# ---------------- 路由：给面板取库 / 需图 / 预览 ----------------

def register_routes() -> None:
    if web is None:
        return
    try:
        from server import PromptServer
        routes = PromptServer.instance.routes
    except Exception:
        return   # 独立脚本 import 时没有 PromptServer

    @routes.get(ROUTE + "/library")
    async def _library(request):
        lib = C.load_lib()
        return web.json_response({
            "meta": lib.get("_meta", {}),
            "groups": lib.get("groups", []),
            "items": C.items(),
            "modes": C.MODES,
            "defaults": {
                "single": C.DEFAULT_SINGLE,
                "grid": C.DEFAULT_GRID,
                "sheet": C.DEFAULT_SHEET,
                "lock": C.DEFAULT_LOCK,
            },
        })

    @routes.get(ROUTE + "/build")
    async def _build(request):
        q = request.query
        try:
            text, rep, meta = C.build(
                q.get("mode", "单张编辑"), q.get("ids", ""),
                lock=q.get("lock", C.DEFAULT_LOCK), seed=q.get("seed", 0))
        except Exception as e:
            return web.json_response({"error": str(e)}, status=400)
        return web.json_response({"text": text, "report": rep, "meta": json.loads(meta)})

    @routes.get(ROUTE + "/batch_build")
    async def _batch_build(request):
        q = request.query
        try:
            slots = (q.get("slots", "") or "").split("|")
            prompts, rep, meta = C.build_batch(
                q.get("count", "4 张"), slots,
                lock=q.get("lock", C.DEFAULT_LOCK), prefix=q.get("prefix", ""),
                seed=q.get("seed", 0))
        except Exception as e:
            return web.json_response({"error": str(e)}, status=400)
        m = json.loads(meta)
        return web.json_response({"prompts": prompts, "slots": m.get("slots", []),
                                  "report": rep, "meta": m})

    @routes.get(ROUTE + "/reload")
    async def _reload(request):
        C._cache["mtime"] = None
        lib = C.load_lib()
        return web.json_response({"ok": True, "count": len(C.items())})

    @routes.get(ROUTE + "/thumb/{name}")
    async def _thumb(request):
        name = os.path.basename(request.match_info.get("name", ""))
        fp = os.path.join(THUMB_DIR, name)
        if not os.path.isfile(fp):
            return web.Response(status=404)
        return web.FileResponse(fp, headers={"Cache-Control": "max-age=3600"})
