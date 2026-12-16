# -*- coding: utf-8 -*-
"""量化检查：框外是否 0 改动 + 眼内虹膜青色是否保持。
用法: python eval_box.py --name b1_default --eyes 428,395,286,135 --mouth 540,552,114,72
"""
import argparse, os, colorsys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = r"D:/Comfy-Desktop/ComfyUI-Shared/input/_expr_src.png"

ap = argparse.ArgumentParser()
ap.add_argument("--name", required=True)
ap.add_argument("--result", default=None)
ap.add_argument("--boxes", default=None, help="分号分隔框列表（三框版：左眼;右眼;嘴）")
ap.add_argument("--eyes", default=None)
ap.add_argument("--mouth", default=None)
ap.add_argument("--blend", type=int, default=24, help="允许的羽化过渡带像素")
ap.add_argument("--save-diff", action="store_true")
a = ap.parse_args()

def box(s):
    return [int(round(float(v))) for v in s.split(",")]

src = np.array(Image.open(SRC).convert("RGB")).astype(np.int16)
res_path = a.result or os.path.join(HERE, "out", "box", f"{a.name}_成图.png")
res = np.array(Image.open(res_path).convert("RGB")).astype(np.int16)
H, W = src.shape[:2]
mask = np.zeros((H, W), bool)
if a.boxes:
    allboxes = [box(x) for x in a.boxes.split(";") if x.strip()]
else:
    allboxes = [box(a.eyes), box(a.mouth)]
ex0, ey0, ew, eh = allboxes[0]
box_union = [min(b[0] for b in allboxes), min(b[1] for b in allboxes),
             max(b[0] + b[2] for b in allboxes), max(b[1] + b[3] for b in allboxes)]
for (x0, y0, w, h) in allboxes:
    mask[y0:y0+h, x0:x0+w] = True
# 允许羽化带
allow = np.zeros((H, W), bool)
b = a.blend
for (x0, y0, w, h) in allboxes:
    allow[max(0, y0-b):y0+h+b, max(0, x0-b):x0+w+b] = True

diff = np.abs(res - src).max(axis=2)
outside = ~allow
n_out = int((diff[outside] > 2).sum())
print(f"== {a.name}")
print(f"框外(含羽化带外)像素改动>2 的个数: {n_out} / {int(outside.sum())}  max diff={int(diff[outside].max())}")
changed = diff > 6
ys, xs = np.where(changed)
if len(xs):
    print(f"整图改动>6 像素数 {len(xs)}  范围 x[{xs.min()},{xs.max()}] y[{ys.min()},{ys.max()}]  (mask x[{box_union[0]},{box_union[2]}] y[{box_union[1]},{box_union[3]}])")
n_in = int((diff[mask] > 6).sum())
print(f"框内改动>6 像素数: {n_in} / {int(mask.sum())} = {100*n_in/max(1,int(mask.sum())):.1f}%   框内平均差 {diff[mask].mean():.1f}")
ch_ys, ch_xs = np.where(changed & outside)
if len(ch_xs):
    print(f"框外改动点范围: x[{ch_xs.min()},{ch_xs.max()}] y[{ch_ys.min()},{ch_ys.max()}] 个数 {len(ch_xs)}")

def teal_stats(arr, region, tag):
    sub = arr[region].astype(np.float32) / 255.0
    r, g, bl = sub[:, 0], sub[:, 1], sub[:, 2]
    mx = sub.max(axis=1); mn = sub.min(axis=1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    # teal: green & blue both clearly above red, blue not dominant
    sel = (g - r > 0.12) & (bl - r > 0.06) & (sat > 0.28) & (mx > 0.22)
    n = int(sel.sum())
    if n == 0:
        print(f"  {tag}: 没找到青色像素"); return None
    med = np.median(sub[sel] * 255, axis=0)
    # hue
    hs = []
    for rr, gg, bb in sub[sel][::max(1, n // 4000)]:
        h, s, v = colorsys.rgb_to_hsv(float(rr), float(gg), float(bb))
        hs.append(h * 360)
    print(f"  {tag}: 青色像素 {n}  中位RGB=({med[0]:.0f},{med[1]:.0f},{med[2]:.0f})  平均色相={np.mean(hs):.1f}°  平均饱和度={sat[sel].mean():.2f}")
    return med, n

eye_region = np.zeros((H, W), bool); eye_region[ey0:ey0+eh, ex0:ex0+ew] = True
print("眼框内青色(虹膜/瞳色)统计:")
m1 = teal_stats(src, eye_region, "原图")
m2 = teal_stats(res, eye_region, "结果")
if m1 and m2:
    d = np.abs(m1[0] - m2[0]).max()
    print(f"  中位RGB通道最大差: {d:.1f}  像素数比: {m2[1]/m1[1]:.2f}")

if a.save_diff:
    d8 = np.clip(diff * 6, 0, 255).astype(np.uint8)
    Image.fromarray(d8).save(os.path.join(HERE, "out", "box", f"{a.name}_diff.png"))
    print("saved diff map")
