# -*- coding: utf-8 -*-
"""把 A/B 测试的裁剪预览拼成对比图；并统计结果图与 baseline 在眼睛遮罩区的像素差异。"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "out")
SRC = "D:/Comfy-Desktop/ComfyUI-Shared/input"

FONT_PATH = r"C:/Windows/Fonts/msyh.ttc"
def font(sz):
    try: return ImageFont.truetype(FONT_PATH, sz)
    except Exception: return ImageFont.load_default()

VARIANTS = [
    ("baseline_s1", "① 原版 baseline（6 风格 LoRA）"),
    ("detailed_s1", "② + Detailed Emotions 0.7"),
    ("helper_s1", "③ + Expression Helper 0.7"),
    ("natural_s1", "④ + Natural Expressions V2 0.8"),
]

def make_grid(crop_box, out_name, cols=4, scale=2):
    x0, y0, x1, y1 = crop_box
    cw, ch = (x1 - x0) * scale, (y1 - y0) * scale
    pad, top = 12, 52
    W = cols * cw + (cols + 1) * pad
    H = top + ch + pad * 2
    sheet = Image.new("RGB", (W, H), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    f = font(26)
    for i, (name, label) in enumerate(VARIANTS):
        p = os.path.join(OUT, f"{name}_crop.png")
        im = Image.open(p).convert("RGB").crop(crop_box).resize((cw, ch), Image.LANCZOS)
        x = pad + i * (cw + pad)
        sheet.paste(im, (x, top))
        d.text((x + 6, 12), label, fill=(240, 240, 240), font=f)
    sheet.save(os.path.join(OUT, out_name))
    print("saved", out_name, sheet.size)

def diff_stats():
    src = Image.open(os.path.join(SRC, "_expr_src.png")).convert("RGB")
    base = np.asarray(Image.open(os.path.join(OUT, "baseline_s1_result.png")).convert("RGB"), dtype=np.float32)
    mask = np.asarray(Image.open(os.path.join(SRC, "_expr_mask_eyes.png")).convert("L")) > 128
    print("result size", base.shape, "src size", src.size, "mask px", int(mask.sum()))
    for name, _ in VARIANTS:
        p = os.path.join(OUT, f"{name}_result.png")
        if not os.path.exists(p): continue
        cur = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)
        if cur.shape != base.shape:
            print(name, "shape mismatch", cur.shape); continue
        da = np.abs(cur - base).mean(axis=2)
        inside = da[mask].mean()
        outside = da[~mask].mean()
        print(f"{name:14s} 遮罩内 mean|Δ|={inside:6.2f}  遮罩外={outside:5.3f}  遮罩内>20 比例={100*(da[mask]>20).mean():5.1f}%")
    src_a = np.asarray(src, dtype=np.float32)
    print(f"{'source':14s} 与 baseline 对比: 遮罩内 mean|Δ|={np.abs(base-src_a)[mask].mean():6.2f}")

if __name__ == "__main__":
    # 1024 裁剪预览里眼睛附近（目测大致范围），先出两张：眼部特写 + 眉眼整块
    make_grid((150, 250, 760, 560), "compare_eyes.png", cols=4, scale=1)
    make_grid((150, 150, 760, 760), "compare_face.png", cols=4, scale=1)
    diff_stats()
