# -*- coding: utf-8 -*-
"""Krea2 角色差分包拼图鉴：表情 2 张 + 动作 12 张 + 视角 12 张。
用法: python k2_sheet.py [--kind expr|act|ang|all]
"""
import argparse, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "out", "k2pack")
FONT = r"C:/Windows/Fonts/msyh.ttc"
ACT_LABELS = [
    "01 伸展举臂 / 蹲撑抬头", "02 交叠手屈膝 / 俯撑抬身", "03 抱颈侧倾 / 跃起张臂",
    "04 抱胸 / 坐地噤声", "05 单腿抬膝 / 跪坐前倾", "06 低看手 / 跪坐抬手",
    "07 手抬耳侧 / 单膝跪地", "08 抱膝蹲 / 侧卧撑头", "09 坐地前伸 / 背身回跑",
    "10 俯撑伏低 / 侧转回望", "11 倾身抓取 / 背坐回头", "12 背手站立 / 侧蹲回看",
]
ANG_LABELS = [
    "01 面部特写", "02 正视图全身", "03 侧视图全身", "04 后视图全身",
    "05 头顶俯视特写", "06 高机位俯视全身", "07 侧脸轮廓特写", "08 45°侧面特写",
    "09 左侧半身", "10 背面半身", "11 正面45°全身", "12 背面45°全身",
]


def sheet(items, cols, cell_w, cell_h, top=34, pad=10, title=None):
    font = ImageFont.truetype(FONT, 20)
    tfont = ImageFont.truetype(FONT, 30)
    rows = (len(items) + cols - 1) // cols
    head = 52 if title else 0
    W = cols * cell_w + (cols + 1) * pad
    H = head + rows * (cell_h + top) + (rows + 1) * pad
    im = Image.new("RGB", (W, H), (20, 20, 24))
    d = ImageDraw.Draw(im)
    if title:
        d.text((pad, 12), title, fill=(250, 245, 230), font=tfont)
    for i, (p, lab) in enumerate(items):
        r, c = divmod(i, cols)
        x = pad + c * (cell_w + pad)
        y = head + pad + r * (cell_h + top)
        d.text((x + 4, y + 4), lab, fill=(235, 235, 240), font=font)
        if os.path.exists(p):
            cim = Image.open(p).convert("RGB")
            cim.thumbnail((cell_w, cell_h), Image.LANCZOS)
            ox = x + (cell_w - cim.width) // 2
            oy = y + top
            im.paste(cim, (ox, oy))
        else:
            d.rectangle([x, y + top, x + cell_w, y + top + cell_h], outline=(120, 60, 60))
            d.text((x + 10, y + top + 10), "MISSING", fill=(220, 120, 120), font=font)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", default="all", choices=["expr", "act", "ang", "all"])
    ap.add_argument("--outdir", default=SRC)
    a = ap.parse_args()
    out = []

    if a.kind in ("expr", "all"):
        items = [(os.path.join(SRC, "expr_anime.png"), "1. 表情差分 · 动漫风（4×2）"),
                 (os.path.join(SRC, "expr_real.png"), "2. 表情差分 · 写实风（4×2）"),
                 (os.path.join(SRC, "three_view.png"), "6. 三视图设定")]
        im = sheet(items, 3, 640, 640, title="Krea2 角色包 · 表情差分 / 三视图")
        p = os.path.join(a.outdir, "sheet_expr.png"); im.save(p); out.append(p)

    if a.kind in ("act", "all"):
        items = [(os.path.join(SRC, f"act_{i+1:02d}.png"), ACT_LABELS[i]) for i in range(12)]
        im = sheet(items, 4, 440, 300, title="Krea2 角色包 · 动作差分（12 张 / 24 姿势）")
        p = os.path.join(a.outdir, "sheet_act.png"); im.save(p); out.append(p)

    if a.kind in ("ang", "all"):
        items = [(os.path.join(SRC, f"ang_{i+1:02d}.png"), ANG_LABELS[i]) for i in range(12)]
        im = sheet(items, 6, 290, 420, title="Krea2 角色包 · 多角度（12 机位，竖图 832×1216）")
        p = os.path.join(a.outdir, "sheet_ang.png"); im.save(p); out.append(p)
    for p in out:
        im = Image.open(p); print("saved", p, im.size)
        v = im.copy(); v.thumbnail((1500, 1500)); v.save(p.replace(".png", "_view.jpg"), quality=88)


if __name__ == "__main__":
    main()
