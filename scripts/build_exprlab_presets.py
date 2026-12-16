# -*- coding: utf-8 -*-
"""生成 ExprLab 的表情库 JSON 与缩略图（从 qwen_exprs.py + out/qwexpr 成图）。

用法: /d/anaconda3/python.exe build_exprlab_presets.py
产出: custom_nodes/ExprLab/presets/expr_library.json + presets/thumbs/*.jpg
"""
import json, os, shutil
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
NODE_DIR = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/custom_nodes/ExprLab"
PRESET_DIR = os.path.join(NODE_DIR, "presets")
THUMB_DIR = os.path.join(PRESET_DIR, "thumbs")
SRC_DIR = os.path.join(HERE, "out", "qwexpr")
SHEET_SRC = os.path.join(HERE, "out", "qwtest", "xl_expr_sheet_cn.png")

import qwen_exprs as QE

PREFIX = "只修改图中女孩的表情："
LOCK = QE.LOCK

SHEET_PHRASE = {
    "neutral": "平静自然", "smile_soft": "温柔微笑", "laugh": "张嘴大笑", "surprised": "惊讶张嘴",
    "shy": "害羞脸红", "angry": "生气皱眉", "sulk": "委屈巴巴", "cry": "大哭", "sad": "难过低落",
    "wink": "单眼眨眼", "wink_tongue": "眨眼吐舌头", "pout": "鼓脸嘟嘴", "cat_mouth": "猫嘴笑",
    "sparkle": "星星眼", "yawn": "打哈欠", "sly": "狡黠坏笑", "daze": "发呆放空",
    "furious": "暴怒咬牙", "fear": "惊恐", "disgust": "嫌弃", "awkward": "尴尬干笑",
    "pleading": "恳求", "smug": "得意", "blank": "冷漠面瘫", "tear_smile": "含泪微笑",
}

items = [dict(
    id="neutral", cn="平静自然", group="基础",
    detail="表情平静自然，嘴角放松、几乎平直，眼神平和地看着镜头，眉毛舒展。",
    sheet=SHEET_PHRASE["neutral"],
)]
for e in QE.EXPRS:
    p = e["prompt"]
    assert p.startswith(PREFIX) and p.endswith(LOCK), e["name"]
    detail = p[len(PREFIX):-len(LOCK)]
    items.append(dict(id=e["name"], cn=e["cn"], group=e["group"], detail=detail,
                      sheet=SHEET_PHRASE[e["name"]]))

os.makedirs(THUMB_DIR, exist_ok=True)
TW, TH = 220, 330  # 2:3 卡片缩略图

def save_thumb(im, dst):
    im = im.convert("RGB")
    # 居中裁成 2:3 再缩
    w, h = im.size
    target = 2 / 3
    if w / h > target:
        nw = int(h * target); x0 = (w - nw) // 2; im = im.crop((x0, 0, x0 + nw, h))
    else:
        nh = int(w / target); y0 = max(0, (h - nh) // 3); im = im.crop((0, y0, w, y0 + nh))
    im = im.resize((TW, TH), Image.LANCZOS)
    im.save(dst, "JPEG", quality=86)

for it in items:
    dst = os.path.join(THUMB_DIR, it["id"] + ".jpg")
    src = os.path.join(SRC_DIR, f"ex_{it['id']}.png")
    if os.path.exists(src):
        save_thumb(Image.open(src), dst)
    elif it["id"] == "neutral" and os.path.exists(SHEET_SRC):
        sheet = Image.open(SHEET_SRC)
        # 3×2 图鉴左上第一格（平静自然）里的脸部特写
        cell = sheet.crop((60, 0, 350, 384))
        save_thumb(cell, dst)
    else:
        print("missing thumb:", it["id"])

lib = {
    "_meta": {"name": "ExprLab 表情库", "version": "1.0", "count": len(items),
              "note": "来自 qwen_exprs.py 的 24 个实测表情 + 1 个平静自然；detail 为单张编辑细节，sheet 为 3×2 图鉴标签词"},
    "groups": ["基础", "颜艺", "强烈"],
    "defaults": {"single": "smile_soft", "grid": ["smile_soft", "surprised", "angry", "shy"],
                 "sheet": ["neutral", "smile_soft", "laugh", "angry", "surprised", "wink_tongue"]},
    "lock": LOCK,
    "items": items,
}
with open(os.path.join(PRESET_DIR, "expr_library.json"), "w", encoding="utf-8") as f:
    json.dump(lib, f, ensure_ascii=False, indent=1)
print("items:", len(items), "thumbs:", len([f for f in os.listdir(THUMB_DIR) if f.endswith('.jpg')]))
