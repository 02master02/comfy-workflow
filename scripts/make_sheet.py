# -*- coding: utf-8 -*-
"""拼对比图: python make_sheet.py --items "baseline_s1:baseline,detailed_s1:+Detailed 0.7" --box 250,335,670,465 --scale 2 --cols 2 --out compare.png"""
import argparse, os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "out")
FONT = r"C:/Windows/Fonts/msyh.ttc"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True, help="name:label,name2:label2（name 为 out/ 下去掉 _crop/_result 的名字）")
    ap.add_argument("--kind", default="crop", choices=["crop", "result"])
    ap.add_argument("--box", default=None, help="x0,y0,x1,y1（默认整图）")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--out", required=True)
    ap.add_argument("--fontsize", type=int, default=30)
    a = ap.parse_args()

    items = []
    for part in a.items.split(","):
        name, label = part.split(":", 1)
        items.append((name.strip(), label.strip()))
    f = ImageFont.truetype(FONT, a.fontsize)
    ims = []
    for name, label in items:
        im = Image.open(os.path.join(OUT, f"{name}_{a.kind}.png")).convert("RGB")
        if a.box:
            im = im.crop(tuple(int(x) for x in a.box.split(",")))
        if a.scale != 1.0:
            im = im.resize((int(im.width * a.scale), int(im.height * a.scale)), Image.LANCZOS)
        ims.append((im, label))
    cw, ch = ims[0][0].size
    pad, top = 14, a.fontsize + 26
    cols = a.cols
    rows = (len(ims) + cols - 1) // cols
    W = cols * cw + (cols + 1) * pad
    H = rows * (ch + top) + (rows + 1) * pad
    sheet = Image.new("RGB", (W, H), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    for i, (im, label) in enumerate(ims):
        c, r = i % cols, i // cols
        x = pad + c * (cw + pad)
        y = pad + r * (ch + top + pad)
        d.text((x + 4, y), label, fill=(240, 240, 240), font=f)
        sheet.paste(im, (x, y + top))
    out = os.path.join(OUT if not os.path.isabs(a.out) else "", a.out)
    sheet.save(out)
    print("saved", out, sheet.size)

if __name__ == "__main__":
    main()
