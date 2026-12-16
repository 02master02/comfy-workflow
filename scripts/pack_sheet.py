# -*- coding: utf-8 -*-
"""把表情包成图裁到脸部，带中文标签拼成一张图鉴。
用法: python pack_sheet.py [--out out/box/pack_sheet.png]
"""
import argparse, os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_expr_pack import DEFS, DEFS_B

ap = argparse.ArgumentParser()
ap.add_argument("--pack", default="a", choices=["a", "b"])
ap.add_argument("--out", default=None)
ap.add_argument("--crop", default="400,350,800,690")
ap.add_argument("--scale", type=float, default=1.4)
ap.add_argument("--cols", type=int, default=4)
a = ap.parse_args()
if a.out is None:
    a.out = os.path.join(HERE, "out", "box", "pack_sheet.png" if a.pack == "a" else "pack_b_sheet.png")
PDEFS = DEFS if a.pack == "a" else DEFS_B

x0, y0, x1, y1 = [int(v) for v in a.crop.split(",")]
items = [(os.path.join(HERE, "out", "box", "src_base.png"), "原图（基准表情：浅笑）")]
for name, cn, cat, *_ in PDEFS:
    p = os.path.join(HERE, "out", "box", f"pack_{name}_成图.png")
    if os.path.exists(p):
        items.append((p, f"{cn}  {name}"))

# 原图也写到 out/box/src_base.png 方便统一取裁
src = r"D:/Comfy-Desktop/ComfyUI-Shared/input/_expr_src.png"
base = os.path.join(HERE, "out", "box", "src_base.png")
if not os.path.exists(base):
    Image.open(src).convert("RGB").save(base)

font = ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc", 24)
small = ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc", 18)
cells = []
for p, lab in items:
    im = Image.open(p).convert("RGB").crop((x0, y0, x1, y1))
    im = im.resize((int(im.width * a.scale), int(im.height * a.scale)), Image.LANCZOS)
    cells.append((im, lab))
cw, ch = cells[0][0].size
top, pad, cols = 42, 12, a.cols
rows = (len(cells) + cols - 1) // cols
W = cols * cw + (cols + 1) * pad
H = rows * (ch + top) + (rows + 1) * pad
sheet = Image.new("RGB", (W, H), (20, 20, 24))
d = ImageDraw.Draw(sheet)
for i, (im, lab) in enumerate(cells):
    r, c = divmod(i, cols)
    x = pad + c * (cw + pad); y = pad + r * (ch + top)
    d.text((x + 6, y + 6), lab, fill=(240, 240, 245), font=font)
    sheet.paste(im, (x, y + top))
sheet.save(a.out)
print("saved", a.out, sheet.size, "cells", len(cells))
