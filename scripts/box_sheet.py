# -*- coding: utf-8 -*-
"""把若干张图按同一区域裁剪放大、并排拼图（带中文标签）。
用法: python box_sheet.py --items "path1:标签1,path2:标签2" --box x0,y0,x1,y1 --scale 2 --cols 2 --out out/box/xx.png
"""
import argparse
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--items", required=True)
ap.add_argument("--box", default=None, help="x0,y0,x1,y1 (原图像素坐标)，省略=整图")
ap.add_argument("--scale", type=float, default=1.0)
ap.add_argument("--cols", type=int, default=2)
ap.add_argument("--out", required=True)
a = ap.parse_args()

items = []
for it in a.items.split(","):
    p, lab = it.rsplit(":", 1)
    items.append((p.strip(), lab.strip()))

cells = []
for p, lab in items:
    im = Image.open(p).convert("RGB")
    if a.box:
        x0, y0, x1, y1 = [int(float(v)) for v in a.box.split(",")]
        im = im.crop((x0, y0, x1, y1))
    if a.scale != 1.0:
        im = im.resize((max(1, int(round(im.width * a.scale))), max(1, int(round(im.height * a.scale)))), Image.LANCZOS)
    cells.append((im, lab))

cw = max(c[0].width for c in cells); ch = max(c[0].height for c in cells)
font = ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc", 26)
top = 44; pad = 14
cols = a.cols; rows = (len(cells) + cols - 1) // cols
W = cols * cw + (cols + 1) * pad
H = rows * (ch + top) + (rows + 1) * pad
sheet = Image.new("RGB", (W, H), (22, 22, 26))
d = ImageDraw.Draw(sheet)
for i, (im, lab) in enumerate(cells):
    r, c = divmod(i, cols)
    x = pad + c * (cw + pad); y = pad + r * (ch + top)
    d.text((x + 4, y + 4), lab, fill=(245, 245, 245), font=font)
    sheet.paste(im, (x + (cw - im.width) // 2, y + top))
sheet.save(a.out)
print("saved", a.out, sheet.size)
