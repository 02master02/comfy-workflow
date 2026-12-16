# -*- coding: utf-8 -*-
"""生成 ComfyUI UI 格式的「Qwen2.1 角色表情批量」工作流：
一次入队 = 顺序跑完 N 个表情分支（共享模型/参考图加载，每个分支独立提示词 + 采样 + 存图）。

用法：
  python build_qwen_expr_workflow.py                 # 生成 8 连发 + 4 张四宫格批量
  python build_qwen_expr_workflow.py --names smile_soft,shy,wink
  python build_qwen_expr_workflow.py --mode grid --names grid_basic,grid_cute
  python build_qwen_expr_workflow.py --install       # 额外复制到 ComfyUI workflows 目录
"""
import argparse, json, os, shutil, sys, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from qwen_exprs import EXPRS, GRIDS

WF_DIR = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/user/default/workflows"
UNET = "chatrlabs_qwen21_s90000_int8convrot.safetensors"
CLIP = "qwen3vl_8b_int8_convrot.safetensors"
VAE = "qwen_image_2.1_vae_bf16.safetensors"
LORA_CONSIST = "Qwen2.1 一致性无偏移_GH_V1.0.safetensors"

DEFAULT_SINGLE = ["smile_soft", "laugh", "surprised", "shy", "angry", "sulk", "wink", "yawn"]
DEFAULT_GRID = ["grid_basic", "grid_cute", "grid_daily", "grid_strong"]

NOTE_SINGLE = """# Qwen2.1 角色表情批量（单张 · {n} 连发）

**一次入队 = 顺序出 {n} 张不同表情**，共享同一套模型/参考图，每张约 30s。

## 怎么用
1. 最左 `① 角色参考图` 节点：换成你的角色图（建议半身/脸占画面 1/3 以上）。
2. 每个分支的紫色提示词框 = 一个表情，直接改文字即可。
3. 点 **Run（队列）** → 依次出 {n} 张，存到 `output/qwexpr/`。
4. 想换表情组合：改各分支的提示词框；想增减分支：复制/删除整组（编码器+采样器+解码+存图）。
5. 每次入队建议换个 seed（或把 KSampler 的 fixed 改 randomize）。

## 参数（官方标准，别改）
25 步 · euler · simple · CFG 1.0 · resolution 1024 · 负面提示词留空。
8 步 Turbo 档实测会掉写实度/糊字/漂移，不用。

## 可选 LoRA
左侧 `一致性无偏移 LoRA` 默认 **旁路（紫色）**。若发现脸有轻微偏移，选中它按 Ctrl+B 启用，强度 0.7。
表情专用 LoRA（需自行去 CivitAI 下载，放到 models/loras）：
- Expressions Sheet（ladaagency）：3×2 表情图鉴直出，触发词见其模型页
- Q21 Emote V1（AirbagGuy）：短语式表情控制，建议强度 0.25–0.5（作者自认过拟合）
本机目前没有安装这两款。

## 提示词写法
`只修改图中女孩的表情：<眉/眼/嘴/脸颊的具体变化>。她的脸型、脸部朝向、发型、姿势与手势、服装、背景和画风都完全保持不变。`
只写“开心一点”效果会弱；把眉毛、眼睛、嘴巴、脸颊分别写清楚最稳。
"""

NOTE_GRID = """# Qwen2.1 角色表情批量（四宫格 · {n} 连发）

**一次入队 = 顺序出 {n} 张 2×2 表情图鉴**，每张含 4 个表情，每张约 33–40s。

## 怎么用
1. 最左 `① 角色参考图`：换成你的角色图（脸部越清楚越好）。
2. 每个分支一个四宫格提示词：`左上…、右上…、左下…、右下…`，外加“细白线分隔、浅灰底、不要文字”。
3. 点 **Run** → 依次出 {n} 张四宫格图（输出 2:3 竖版，每格≈头肩胸像）。

## 注意
- 四宫格只锁表情，不改姿势/手势/朝向；想全身或换动作请走姿势迁移流程。
- 单格表情要“一眼可辨”的差别（微笑 vs 大笑、生气 vs 嫌恶），别把两个相近情绪放同一张。
- 本机无表情专用 LoRA；四宫格自身一致性靠提示词“同一个人物、同样发型服装”+ 参考图锁定。
"""


class G:
    def __init__(self):
        self.nodes = []
        self.links = []
        self.nid = 10
        self.lid = 1
        self.order = 0

    def node(self, ntype, pos, size, widgets, inputs=None, outputs=None, title=None, mode=0, color=None):
        n = {
            "id": self.nid, "type": ntype, "pos": list(pos), "size": list(size),
            "flags": {}, "order": self.order, "mode": mode,
            "inputs": inputs or [], "outputs": outputs or [],
            "properties": {"Node name for S&R": ntype},
            "widgets_values": widgets,
        }
        if title: n["title"] = title
        if color: n.update(color)
        self.nodes.append(n)
        self.nid += 1; self.order += 1
        return n

    def out(self, node, slot):
        return (node, slot)

    def link(self, src, sslot, dst, dslot, ltype):
        lid = self.lid; self.lid += 1
        self.links.append([lid, src["id"], sslot, dst["id"], dslot, ltype])
        src["outputs"][sslot].setdefault("links", [])
        if src["outputs"][sslot]["links"] is None: src["outputs"][sslot]["links"] = []
        src["outputs"][sslot]["links"].append(lid)
        dst["inputs"][dslot]["link"] = lid
        return lid


def o(name, ltype, slot=None):
    d = {"name": name, "type": ltype, "links": []}
    if slot is not None: d["slot_index"] = slot
    return d


def i(name, ltype):
    return {"name": name, "type": ltype, "link": None}


def build(items, ref="_expr_src.png", seed=20251213, steps=25, res=1024, prefix="qwexpr", mode="single"):
    g = G()
    n = len(items)
    # ---- 模型 / 参考图 ----
    unet = g.node("UNETLoader", [40, 80], [430, 82], [UNET, "default"], outputs=[o("MODEL", "MODEL")])
    clip = g.node("CLIPLoader", [40, 200], [430, 110], [CLIP, "qwen_image", "default"], outputs=[o("CLIP", "CLIP")])
    vae = g.node("VAELoader", [40, 350], [430, 60], [VAE], outputs=[o("VAE", "VAE")])
    cache = g.node("QwenImage21Cache", [530, 100], [280, 90], ["auto", "default"],
                   inputs=[i("model", "MODEL")], outputs=[o("MODEL", "MODEL")])
    g.link(unet, 0, cache, 0, "MODEL")
    lora = g.node("LoraLoaderModelOnly", [530, 235], [430, 82], [LORA_CONSIST, 0.7],
                  inputs=[i("model", "MODEL")], outputs=[o("MODEL", "MODEL")], mode=4,
                  title="可选：一致性无偏移 LoRA（默认旁路，Ctrl+B 启用）",
                  color={"color": "#223", "bgcolor": "#335"})
    g.link(cache, 0, lora, 0, "MODEL")
    model_src = (lora, 0)
    img = g.node("LoadImage", [530, 390], [340, 330], [ref, "image"],
                 outputs=[o("IMAGE", "IMAGE", 0), o("MASK", "MASK", 1)],
                 title="① 角色参考图（换图改这里）", color={"color": "#2a363b", "bgcolor": "#3f5159"})

    note_text = (NOTE_GRID if mode == "grid" else NOTE_SINGLE).format(n=n)
    g.node("MarkdownNote", [40, 470], [460, 760], [note_text], title="使用说明", color={"color": "#432", "bgcolor": "#653"})

    # ---- 分支 ----
    for idx, d in enumerate(items):
        col, row = idx // 4, idx % 4
        x0 = 1120 + col * 1780
        y0 = 80 + row * 690
        tag = src_tag = d["cn"]
        enc = g.node("TextEncodeQwenImage21", [x0, y0], [520, 400], [d["prompt"], "", res],
                     inputs=[
                         i("clip", "CLIP"),
                         {"name": "images", "type": "COMFY_AUTOGROW_V3", "link": None},
                         {"name": "images.image_1", "type": "IMAGE", "shape": 7, "link": None},
                         {"name": "vae", "type": "VAE", "shape": 7, "link": None},
                     ],
                     outputs=[o("positive", "CONDITIONING"), o("negative", "CONDITIONING"), o("latent", "LATENT")],
                     title=f"{idx + 1:02d} · {d['cn']}",
                     color={"color": "#322", "bgcolor": "#533"} if idx % 2 == 0 else {"color": "#233", "bgcolor": "#355"})
        # 该分支的连线条目：clip / image / vae
        g.link(clip, 0, enc, 0, "CLIP")
        g.link(img, 0, enc, 2, "IMAGE")
        g.link(vae, 0, enc, 3, "VAE")

        ks = g.node("KSampler", [x0 + 560, y0], [330, 340], [seed, "fixed", steps, 1.0, "euler", "simple", 1.0],
                    inputs=[i("model", "MODEL"), i("positive", "CONDITIONING"),
                            i("negative", "CONDITIONING"), i("latent_image", "LATENT")],
                    outputs=[o("LATENT", "LATENT")], title=f"采样 · {d['cn']}")
        g.link(model_src[0], 0, ks, 0, "MODEL")
        g.link(enc, 0, ks, 1, "CONDITIONING")
        g.link(enc, 1, ks, 2, "CONDITIONING")
        g.link(enc, 2, ks, 3, "LATENT")

        dec = g.node("VAEDecode", [x0 + 930, y0 + 180], [210, 70], [],
                     inputs=[i("samples", "LATENT"), i("vae", "VAE")], outputs=[o("IMAGE", "IMAGE", 0)])
        g.link(ks, 0, dec, 0, "LATENT")
        g.link(vae, 0, dec, 1, "VAE")

        save = g.node("SaveImage", [x0 + 1170, y0 + 40], [400, 520], [f"{prefix}/{d['name']}"],
                      inputs=[i("images", "IMAGE")], outputs=[], title=f"存图 · {d['cn']}")
        g.link(dec, 0, save, 0, "IMAGE")

    wf = {
        "id": str(uuid.uuid4()),
        "revision": 0,
        "last_node_id": g.nid - 1,
        "last_link_id": g.lid - 1,
        "nodes": g.nodes,
        "links": g.links,
        "groups": [
            {"title": "模型 & 参考图（全批共享）", "bounding": [20, 40, 880, 1220], "color": "#3f789e", "font_size": 26, "font": "Arial"},
            {"title": "表情分支：每个分支 = 1 张成图（独立提示词/采样/存图）", "bounding": [1080, 30, (3500 if n > 4 else 1740), 40 + 690 * min(n, 4)], "color": "#8A8", "font_size": 26, "font": "Arial"},
        ],
        "config": {},
        "extra": {"ds": {"scale": 0.55, "offset": [0, 0]}},
        "version": 0.4,
    }
    return wf


def validate(wf):
    ids = {n["id"] for n in wf["nodes"]}
    assert len(ids) == len(wf["nodes"]), "node id 重复"
    lmap = {}
    for l in wf["links"]:
        lid, oid, osl, tid, tsl, lt = l
        assert lid not in lmap, f"link {lid} 重复"
        lmap[lid] = l
        assert oid in ids and tid in ids, f"link {lid} 端点缺失"
        on = next(n for n in wf["nodes"] if n["id"] == oid)
        tn = next(n for n in wf["nodes"] if n["id"] == tid)
        assert osl < len(on["outputs"]), f"link {lid} 源 slot 越界"
        assert tsl < len(tn["inputs"]), f"link {lid} 目标 slot 越界"
        assert lid in (on["outputs"][osl]["links"] or []), f"link {lid} 未登记在源输出"
        assert tn["inputs"][tsl]["link"] == lid, f"link {lid} 未登记在目标输入"
    for n in wf["nodes"]:
        for inp in n["inputs"]:
            if inp.get("link") is not None:
                assert inp["link"] in lmap, f"节点 {n['id']} 输入 {inp['name']} 指向不存在 link {inp['link']}"
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="both", choices=["single", "grid", "both"])
    ap.add_argument("--names", default=None, help="逗号分隔的 name（默认各 8 个）")
    ap.add_argument("--ref", default="_expr_src.png")
    ap.add_argument("--seed", type=int, default=20251213)
    ap.add_argument("--steps", type=int, default=25)
    ap.add_argument("--prefix", default=None)
    ap.add_argument("--install", action="store_true")
    a = ap.parse_args()

    jobs = []
    if a.mode in ("single", "both"):
        names = [s.strip() for s in a.names.split(",")] if a.names and a.mode == "single" else DEFAULT_SINGLE
        idx = {d["name"]: d for d in EXPRS}
        jobs.append(("single", [idx[n] for n in names], "qwexpr", "Qwen2.1-角色表情批量（8连发）.json"))
    if a.mode in ("grid", "both"):
        names = [s.strip() for s in a.names.split(",")] if a.names and a.mode == "grid" else DEFAULT_GRID
        idx = {d["name"]: d for d in GRIDS}
        jobs.append(("grid", [idx[n] for n in names], "qwexpr_grid", "Qwen2.1-角色四宫格批量（4连发）.json"))
    if a.names and a.mode == "both":
        raise SystemExit("--names 只能配合 --mode single 或 --mode grid 使用")

    for mode, items, prefix, fname in jobs:
        wf = build(items, ref=a.ref, seed=a.seed, steps=a.steps, prefix=a.prefix or prefix, mode=mode)
        validate(wf)
        out = os.path.join(HERE, fname if a.mode != "single" and a.mode != "grid" else fname)
        # 名称里的连发数按实际数量修正
        out = os.path.join(HERE, fname.replace("8连发", f"{len(items)}连发").replace("4连发", f"{len(items)}连发"))
        json.dump(wf, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("saved", out, f"({len(wf['nodes'])} nodes, {len(wf['links'])} links, {len(items)} branches)")
        if a.install:
            dst = os.path.join(WF_DIR, os.path.basename(out))
            shutil.copyfile(out, dst)
            print("  installed ->", dst)


if __name__ == "__main__":
    main()
