# -*- coding: utf-8 -*-
"""Qwen-Image 2.1 实测量化：编辑结果 vs 原图的改动分布、脸部保真、虹膜青色指标。
用法: python qwen_eval.py [--only name]
"""
import argparse, colorsys, json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "qwtest")
SRC = r"D:/Comfy-Desktop/ComfyUI-Shared/input/_expr_src.png"
CANVAS = r"D:/Comfy-Desktop/ComfyUI-Shared/input/qw_outpaint_canvas.png"


def teal_stats(arr, region):
    """arr: HxWx3 uint8, region: HxW bool。返回青色像素数、中位 RGB、平均色相(deg)、饱和度。"""
    vals = arr[region].astype(np.float32) / 255.0
    r, g, bl = vals[:, 0], vals[:, 1], vals[:, 2]
    mx = vals.max(axis=1); mn = vals.min(axis=1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    sel = (g - r > 0.12) & (bl - r > 0.06) & (sat > 0.28) & (mx > 0.22)
    n = int(sel.sum())
    if n == 0:
        return None
    med = np.median(vals[sel] * 255, axis=0)
    hs = []
    for rr, gg, bb in vals[sel][::max(1, n // 4000)]:
        h, s, v = colorsys.rgb_to_hsv(float(rr), float(gg), float(bb))
        hs.append(h * 360)
    return dict(n=n, med=[round(float(v), 1) for v in med], hue=round(float(np.mean(hs)), 1),
                sat=round(float(sat[sel].mean()), 3))


def eval_edit(name, src_img):
    p = os.path.join(OUT, name + ".png")
    if not os.path.exists(p):
        return None
    out = Image.open(p).convert("RGB")
    S = np.array(src_img.resize(out.size, Image.LANCZOS)).astype(np.int16)
    O = np.array(out).astype(np.int16)
    diff = np.abs(O - S).max(axis=2)
    H, W = diff.shape
    rec = dict(name=name, size=f"{W}x{H}")
    rec["mae"] = round(float(np.abs(O - S).mean()), 2)
    rec["pct>12"] = round(float((diff > 12).mean() * 100), 1)
    rec["pct>40"] = round(float((diff > 40).mean() * 100), 1)
    # 脸部框（换算到输出尺寸）：原图脸部大致 x 430..800, y 360..720
    fx0, fx1 = int(430 * W / 1168), int(800 * W / 1168)
    fy0, fy1 = int(360 * H / 1704), int(720 * H / 1704)
    face = np.zeros((H, W), bool); face[fy0:fy1, fx0:fx1] = True
    rec["face_mae"] = round(float(np.abs(O - S)[face].mean()), 2)
    # 改动>25 的区域范围
    ys, xs = np.where(diff > 25)
    if len(xs):
        rec["changed_bbox"] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        rec["changed>25_pct"] = round(float((diff > 25).mean() * 100), 1)
    # 虹膜青色
    ex0, ex1 = int(430 * W / 1168), int(820 * W / 1168)
    ey0, ey1 = int(380 * H / 1704), int(660 * H / 1704)
    er = np.zeros((H, W), bool); er[ey0:ey1, ex0:ex1] = True
    ts = teal_stats(S.astype(np.uint8), er)
    to = teal_stats(O.astype(np.uint8), er)
    if ts and to:
        rec["teal_src"] = ts
        rec["teal_out"] = to
        rec["teal_hue_d"] = round(to["hue"] - ts["hue"], 1)
        rec["teal_rgb_maxd"] = round(float(np.abs(np.array(to["med"]) - np.array(ts["med"])).max()), 1)
    elif ts:
        rec["teal_src"] = ts
        rec["teal_out"] = None
    return rec


def eval_outpaint(name):
    p = os.path.join(OUT, name + ".png")
    if not os.path.exists(p):
        return None
    O = np.array(Image.open(p).convert("RGB")).astype(np.int16)
    C = Image.open(CANVAS).convert("RGB")
    if C.size != (O.shape[1], O.shape[0]):
        C = C.resize((O.shape[1], O.shape[0]), Image.LANCZOS)
    Cn = np.array(C).astype(np.int16)
    H, W = O.shape[:2]
    grayish = (np.abs(O - 128).max(axis=2) <= 6)
    # 中央原图内容区：canvas 中 702x1024 @ (337,0)
    rec = dict(name=name, size=f"{W}x{H}")
    rec["gray_pixels_left_pct"] = round(float(grayish.mean() * 100), 2)
    # 两边补全区（x<337 或 x>1039）
    side = np.zeros((H, W), bool); side[:, :337] = True; side[:, 1039:] = True
    rec["side_gray_pct"] = round(float(grayish[side].mean() * 100), 2)
    center = ~side
    # 中央与外补区相似度
    d = np.abs(O - Cn).max(axis=2)
    rec["center_mae_vs_canvas"] = round(float(np.abs(O - Cn)[center].mean()), 2)
    rec["center_std"] = round(float(O[center].std()), 1)
    rec["side_std"] = round(float(O[side].std()), 1)
    # 中央区相对 canvas 原图区（canvas 里非灰的像素）
    real = center & ~grayish
    rec["center_real_mae"] = round(float(np.abs(O - Cn)[real].mean()), 2) if real.sum() else None
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    a = ap.parse_args()
    src_img = Image.open(SRC).convert("RGB")
    skip = ("sheet_", "t2i_", "q25_t2i")
    names = sorted([f[:-4] for f in os.listdir(OUT)
                    if f.endswith(".png") and not f.startswith("_") and not f.startswith(skip)])
    lines = []; results = []
    for n in names:
        if a.only and a.only not in n:
            continue
        if n == "l_outpaint":
            r = eval_outpaint(n)
        else:
            r = eval_edit(n, src_img)
        if not r:
            continue
        results.append(r)
        if r.get("teal_out"):
            lines.append(f"{n:20s} {r['size']:9s} mae={r['mae']:5.2f} >12:{r['pct>12']:4.1f}% >40:{r['pct>40']:4.1f}% "
                         f"face_mae={r['face_mae']:5.2f}  teal: n={r['teal_out']['n']}(src {r['teal_src']['n']}) "
                         f"hue {r['teal_src']['hue']}→{r['teal_out']['hue']} (Δ{r['teal_hue_d']:+.1f}°) rgbΔ{r['teal_rgb_maxd']}")
        elif n == "l_outpaint":
            lines.append(f"{n:20s} {r['size']:9s} 残灰:{r['gray_pixels_left_pct']}% 边灰:{r['side_gray_pct']}% "
                         f"中心vs画布 mae={r['center_mae_vs_canvas']} 中心std={r['center_std']} 外补std={r['side_std']}")
        else:
            lines.append(f"{n:20s} {r['size']:9s} mae={r['mae']:5.2f} >12:{r['pct>12']:4.1f}% >40:{r['pct>40']:4.1f}% face_mae={r['face_mae']:5.2f} teal_out=None")
    txt = "\n".join(lines)
    print(txt)
    open(os.path.join(OUT, "eval.txt"), "w", encoding="utf-8").write(txt + "\n")
    json.dump(results, open(os.path.join(OUT, "eval.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
