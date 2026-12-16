# -*- coding: utf-8 -*-
"""Qwen-Image 2.1 角色表情批量生成（参考图编辑，官方 25 步）。

用法：
  python qwen_expr_batch.py --list
  python qwen_expr_batch.py --only smile_soft,shy,wink
  python qwen_expr_batch.py --group 颜艺            # 基础 / 颜艺 / 强烈
  python qwen_expr_batch.py --all                   # 全部 24 个单张表情
  python qwen_expr_batch.py --mode grid --all       # 4 张四宫格（每张 4 表情）
  python qwen_expr_batch.py --only shy --consist 0.7   # 叠 一致性无偏移 LoRA 保脸
  python qwen_expr_batch.py --all --ref 我的角色.png --seed 42 --out out/qwexpr_v2
"""
import argparse, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qwen_test as qt
from qwen_exprs import EXPRS, GRIDS, GROUPS

DEFAULT_REF = "_expr_src.png"
DEFAULT_OUT = os.path.join(HERE, "out", "qwexpr")
LORA_ALIAS = {
    "consist": "Qwen2.1 一致性无偏移_GH_V1.0.safetensors",
    "remove": "Qwen2.1_万物移除Remove_GH.safetensors",
    "outpaint": "Qwen2.1_扩图_GH_3750.safetensors",
    "pose": "VNCCS_QI2_PoseStudioV1.1.safetensors",
    "anyangle": "QI2.1_AnyAngle.safetensors",
    "animeconsist": "Qwen2.1_Anime_consistency.safetensors",
    "exprsheet": "expressions_qwen_edit.safetensors",
    "charsheet": "character-sheet-qwen-image-2.1-edit-lora-e9.safetensors",
}


def parse_loras(items):
    out = []
    for it in items or []:
        if ":" in it and not it.lower().endswith(".safetensors"):
            nm, s = it.rsplit(":", 1); s = float(s)
        elif it.lower().endswith(".safetensors"):
            nm, s = it, 1.0
        else:
            nm, s = LORA_ALIAS.get(it.lower(), it), 1.0
        if nm in LORA_ALIAS: nm = LORA_ALIAS[nm]
        out.append((nm, s))
    # 简写 "consist":0.7 会被上面的 endswith 判断漏掉，补一次
    fixed = []
    for nm, s in out:
        fixed.append((LORA_ALIAS.get(nm, nm), s))
    return fixed


def select(args):
    items = GRIDS if args.mode == "grid" else EXPRS
    if args.only:
        keys = [k.strip() for k in args.only.split(",") if k.strip()]
        sel = [d for d in items if d["name"] in keys or d["cn"] in keys]
    elif args.group:
        sel = [d for d in items if d.get("group") == args.group]
    elif args.all or not args.only:
        sel = list(items)
    else:
        sel = []
    return sel


def make_sheet(paths, labels, out_png, title, sub=None, cols=4, cell_w=330, cell_h=495):
    """用 qwen_sheet.make_sheet 拼带中文标签的图鉴（不依赖 numpy）。"""
    import qwen_sheet as Q
    Q.make_sheet(list(zip(paths, labels)), out_png, cell_w=cell_w, cell_h=cell_h, cols=cols,
                 title=title, sub=sub)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--mode", default="single", choices=["single", "grid"])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--only", default=None)
    ap.add_argument("--group", default=None, choices=GROUPS)
    ap.add_argument("--ref", default=DEFAULT_REF, help="ComfyUI input 目录下的参考图文件名")
    ap.add_argument("--seed", type=int, default=20251213)
    ap.add_argument("--steps", type=int, default=25)
    ap.add_argument("--res", type=int, default=None, help="目标面积边长，默认沿用 1024")
    ap.add_argument("--prefix", default=None, help="输出文件名前缀，默认 ex / exg")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--lora", action="append", default=[], help="额外 LoRA，可多次：'名称或别名[:强度]'")
    ap.add_argument("--consist", type=float, default=None, help="快捷方式：叠一致性无偏移 LoRA 的强度，如 0.7")
    ap.add_argument("--no-sheet", action="store_true")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    if a.list:
        print("=== 单张表情 EXPRS ===")
        for d in EXPRS:
            print(f"[{d['group']}] {d['name']:12s} {d['cn']}")
        print("=== 四宫格 GRIDS ===")
        for d in GRIDS:
            print(f"{d['name']:12s} {d['cn']}: {' / '.join(d['cells'])}")
        return

    sel = select(a)
    if not sel:
        raise SystemExit("没有匹配的表情")

    loras = parse_loras(a.lora)
    if a.consist is not None:
        loras.append((LORA_ALIAS["consist"], a.consist))

    prefix = a.prefix or ("exg" if a.mode == "grid" else "ex")
    os.makedirs(a.out, exist_ok=True)
    qt.OUT = a.out  # 让 run_one 把成图复制到自定义目录

    recs = []
    for d in sel:
        job = dict(name=d["name"], cn=d["cn"], kind="edit", refs=[a.ref],
                   prompt=d["prompt"], loras=loras)
        if a.res:
            job["res"] = a.res
        if a.steps != 25:
            job["steps"] = a.steps
        out_name = f"{prefix}_{d['name']}"
        if a.dry:
            print(json.dumps(qt.build(job, a.seed, out_name), ensure_ascii=False)[:400])
            continue
        qt.run_one(job, a.seed, out_name)
        recs.append(dict(name=out_name, cn=d["cn"], file=os.path.join(a.out, out_name + ".png")))

    if a.dry or a.no_sheet or not recs:
        return

    missing = [r for r in recs if not os.path.exists(r["file"])]
    if missing:
        print("!! 缺图:", [m["name"] for m in missing])

    sheet_png = os.path.join(a.out, f"sheet_{prefix}.png")
    mode_txt = "四宫格" if a.mode == "grid" else "单张表情"
    extra = f" · LoRA {'+'.join(n for n, _ in loras)}" if loras else ""
    try:
        make_sheet([r["file"] for r in recs], [r["cn"] for r in recs], sheet_png,
                   title=f"Qwen-Image 2.1 角色表情批量 · {mode_txt} · {len(recs)} 张",
                   sub=f"参考 {a.ref} · seed {a.seed} · {a.steps} 步{extra}")
        print("sheet:", sheet_png)
    except Exception as e:
        print(f"!! 拼图鉴失败（成图不受影响）：{type(e).__name__}: {e}；"
              f"请用 D:/anaconda3/python.exe 重跑拼图或本脚本")


if __name__ == "__main__":
    main()
