# -*- coding: utf-8 -*-
"""生成两份接 ExprLab 的 Qwen2.1 UI 工作流（官方节点格式）：
  1) Qwen2.1-表情手选（ExprLab）.json         单张编辑 / 四宫格 2×2（可选一致性 LoRA 0.7）
  2) Qwen2.1-表情图鉴手选（ExprLab+SheetLoRA）.json   3×2 图鉴（Expressions Sheet LoRA×1.0 + 灰底画布）

用法: /d/anaconda3/python.exe build_exprlab_workflows.py [--install]
"""
import argparse, json, os, shutil, sys, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
WF_DIR = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/user/default/workflows"
UNET = "chatrlabs_qwen21_s90000_int8convrot.safetensors"
CLIP = "qwen3vl_8b_int8_convrot.safetensors"
VAE = "qwen_image_2.1_vae_bf16.safetensors"
LORA_CONSIST = "Qwen2.1_Anime_consistency.safetensors"
LORA_SHEET = "expressions_qwen_edit.safetensors"
LOCK = "她的脸型、脸部朝向、发型、姿势与手势、服装、背景和画风都完全保持不变。"


# ---------------- 节点格式小工具（对齐 ComfyUI 当前前端导出的格式） ----------------

def win(name, wtype):
    return {"localized_name": name, "name": name, "type": wtype, "widget": {"name": name}, "link": None}


def sock(name, wtype):
    return {"localized_name": name, "name": name, "type": wtype, "link": None}


def out(name, wtype):
    return {"localized_name": name, "name": name, "type": wtype, "links": None}


class WF:
    def __init__(self):
        self.nodes, self.links = [], []
        self.nid, self.lid, self.order = 1, 1, 0

    def add(self, ntype, pos, size, widgets, inputs, outputs, title=None, color=None, bgcolor=None):
        n = {
            "id": self.nid, "type": ntype, "pos": list(pos), "size": list(size),
            "flags": {}, "order": self.order, "mode": 0,
            "inputs": inputs, "outputs": outputs,
            "properties": {"Node name for S&R": ntype}, "widgets_values": widgets,
        }
        if title:
            n["title"] = title
        if color:
            n["color"], n["bgcolor"] = color, bgcolor
        self.nid += 1
        self.order += 1
        self.nodes.append(n)
        return n

    def link(self, src, sslot, dst, dname, ltype):
        lid = self.lid
        self.lid += 1
        tslot = next(i for i, x in enumerate(dst["inputs"]) if x["name"] == dname)
        self.links.append([lid, src["id"], sslot, dst["id"], tslot, ltype])
        so = src["outputs"][sslot]
        so["links"] = (so["links"] or []) + [lid]
        dst["inputs"][tslot]["link"] = lid
        return lid


# ---------------- 1) 单张编辑 / 四宫格工作流 ----------------

def build_single():
    g = WF()
    note = g.add("MarkdownNote", [40, 0], [1500, 170], [
        "# Qwen2.1 角色表情手选（ExprLab）\n"
        "**用法**：① 换最左 LoadImage 的角色参考图 → ② 点 ExprLab 节点的「⚙ 打开表情面板」选表情（单张编辑 / 四宫格 2×2 一键切换）→ Run。\n"
        "输出 `output/qwexpr_lab/`。面板里「表情」清空 = 节点按「随机种子」自己抽（适合批量/换种子刷）；批量多表情请用 8 连发工作流。\n"
        "参数已固定官方标准：25 步 · euler · simple · CFG 1.0；一致性 LoRA 默认开 0.7，不想要就选中它 Ctrl+B 旁路。3×2 图鉴请用另一份「表情图鉴手选」工作流。"
    ], [], [], title="使用说明", color="#432", bgcolor="#653")

    unet = g.add("UNETLoader", [40, 220], [430, 110], [UNET, "default"],
                 [win("unet_name", "COMBO"), win("weight_dtype", "COMBO")], [out("MODEL", "MODEL")])
    clip = g.add("CLIPLoader", [40, 360], [430, 130], [CLIP, "qwen_image", "default"],
                 [win("clip_name", "COMBO"), win("type", "COMBO"), win("device", "COMBO")], [out("CLIP", "CLIP")])
    vae = g.add("VAELoader", [40, 520], [430, 90], [VAE],
                [win("vae_name", "COMBO")], [out("VAE", "VAE")])

    cache = g.add("QwenImage21Cache", [520, 220], [300, 110], ["auto", "default"],
                  [sock("model", "MODEL"), win("device", "COMBO"), win("dtype", "COMBO")], [out("MODEL", "MODEL")])
    lora = g.add("LoraLoaderModelOnly", [520, 360], [430, 110], [LORA_CONSIST, 0.7],
                 [sock("model", "MODEL"), win("lora_name", "COMBO"), win("strength_model", "FLOAT")],
                 [out("MODEL", "MODEL")],
                 title="可选：一致性 LoRA（0.7；选中按 Ctrl+B 旁路）", color="#223", bgcolor="#335")
    img = g.add("LoadImage", [520, 520], [360, 340], ["_expr_src.png", "image"],
                [win("image", "COMBO")], [out("IMAGE", "IMAGE"), out("MASK", "MASK")],
                title="① 角色参考图（换图改这里）", color="#223", bgcolor="#335")

    exp = g.add("ExprLabPicker", [1010, 220], [500, 320],
                [20251213, False, "单张编辑", "smile_soft", LOCK, ""],
                [win("随机种子", "INT"), win("每次重随机", "BOOLEAN"), win("模式", "COMBO"),
                 win("表情", "STRING"), win("保留句", "STRING"), win("前缀", "STRING")],
                [out("提示词", "STRING"), out("自检报告", "STRING"), out("元数据", "STRING")],
                title="② 表情手选 · ExprLab（点按钮开面板）", color="#332", bgcolor="#553")

    enc = g.add("TextEncodeQwenImage21", [1570, 220], [520, 420], ["", "", 1024],
                [sock("clip", "CLIP"), win("prompt", "STRING"), win("negative_prompt", "STRING"),
                 win("resolution", "INT"), sock("images.image_1", "IMAGE"), sock("vae", "VAE")],
                [out("positive", "CONDITIONING"), out("negative", "CONDITIONING"), out("latent", "LATENT")],
                title="③ 编码（提示词来自 ExprLab）")
    ks = g.add("KSampler", [2150, 220], [340, 420], [20251213, "randomize", 25, 1.0, "euler", "simple", 1.0],
               [sock("model", "MODEL"), win("seed", "INT"), win("steps", "INT"), win("cfg", "FLOAT"),
                win("sampler_name", "COMBO"), win("scheduler", "COMBO"),
                sock("positive", "CONDITIONING"), sock("negative", "CONDITIONING"),
                sock("latent_image", "LATENT"), win("denoise", "FLOAT")],
               [out("LATENT", "LATENT")], title="④ 采样（25 步 / CFG 1）")
    dec = g.add("VAEDecode", [2550, 260], [240, 90], [],
                [sock("samples", "LATENT"), sock("vae", "VAE")], [out("IMAGE", "IMAGE")], title="解码")
    save = g.add("SaveImage", [2850, 220], [440, 420], ["qwexpr_lab/expr"],
                 [sock("images", "IMAGE"), win("filename_prefix", "STRING")], [out("images", "IMAGE")],
                 title="⑤ 成图", color="#232", bgcolor="#353")

    g.link(unet, 0, cache, "model", "MODEL")
    g.link(cache, 0, lora, "model", "MODEL")
    g.link(clip, 0, enc, "clip", "CLIP")
    g.link(vae, 0, enc, "vae", "VAE")
    g.link(img, 0, enc, "images.image_1", "IMAGE")
    g.link(exp, 0, enc, "prompt", "STRING")
    g.link(lora, 0, ks, "model", "MODEL")
    g.link(enc, 0, ks, "positive", "CONDITIONING")
    g.link(enc, 1, ks, "negative", "CONDITIONING")
    g.link(enc, 2, ks, "latent_image", "LATENT")
    g.link(ks, 0, dec, "samples", "LATENT")
    g.link(vae, 0, dec, "vae", "VAE")
    g.link(dec, 0, save, "images", "IMAGE")

    return g, {
        "id": str(uuid.uuid4()), "revision": 0,
        "last_node_id": g.nid - 1, "last_link_id": g.lid - 1,
        "nodes": g.nodes, "links": g.links,
        "groups": [
            {"title": "模型（本机 chatrlabs Qwen2.1 int8）", "bounding": [20, 190, 480, 460], "color": "#3f789e", "font_size": 24, "font": "Arial"},
            {"title": "表情编辑流水线：参考图 + ExprLab 手选 → 编码 → 采样 → 解码 → 存图", "bounding": [500, 190, 2820, 700], "color": "#8A8", "font_size": 24, "font": "Arial"},
        ],
        "config": {}, "extra": {"ds": {"scale": 0.5, "offset": [40, 60]}}, "version": 0.4,
    }


# ---------------- 2) 3×2 图鉴工作流（补丁官方 Expressions_Sheet.json） ----------------

def build_sheet(src_json):
    w = json.load(open(src_json, encoding="utf-8"))
    sg = w["definitions"]["subgraphs"][0]
    for n in sg["nodes"]:
        if n["type"] == "UNETLoader":
            n["widgets_values"][0] = UNET
        elif n["type"] == "CLIPLoader":
            n["widgets_values"][0] = CLIP
        elif n["type"] == "VAELoader":
            n["widgets_values"][0] = VAE
        elif n["type"] == "LoraLoaderModelOnly":
            n["widgets_values"] = [LORA_SHEET]

    top = {n["id"]: n for n in w["nodes"]}
    # LoadImage
    li = top[1]
    li["widgets_values"][0] = "_expr_src.png"
    li["title"] = "① 角色参考图（换图改这里）"
    li["pos"], li["size"] = [0, 260], [400, 420]
    # 子图实例
    inst = top[2]
    inst["pos"], inst["size"] = [1010, 220], [460, 520]
    inst["title"] = "③ 表情图鉴流水线（Expressions Sheet LoRA ×1.0）"
    inst["inputs"][1]["link"] = None
    for inp in inst["inputs"]:
        if inp["name"] == "prompt":
            inp["link"] = None
    inst["widgets_values"] = [1.0, ""]
    # SaveImage
    sv = top[3]
    sv["widgets_values"] = ["qwexpr_sheet/exprsheet_lab"]
    sv["pos"], sv["size"] = [1520, 220], [440, 420]
    sv["title"] = "④ 3×2 表情图鉴"
    # Note
    note = top[4]
    note["widgets_values"] = [
        "【Qwen2.1 表情图鉴 · ExprLab 版】\n"
        "1. ① 换角色参考图（脸部占画面 1/3 以上的半身/自拍最好）。\n"
        "2. ② ExprLab 节点点「⚙ 打开表情面板」→ 模式已是「图鉴 3×2」→ 点卡片选 6 个表情（左上→右下顺序编号 1-6；不选则按种子随机 6 个）→ 关面板。\n"
        "3. Run。输出 output/qwexpr_sheet/exprsheet_lab_*.png，1344×768 横版 3×2（浅灰底、细白线分隔）。\n"
        "   LoRA：expressions_qwen_edit.safetensors 固定 1.0，25 步 / euler / simple / CFG 1；灰底画布 1344×768（ResizeAndPadImage + ImageBlend 自动垫）。\n"
        "   单张编辑 / 四宫格请用「Qwen2.1-表情手选（ExprLab）」工作流；这个工作流专配 Expressions Sheet LoRA。"
    ]
    note["pos"], note["size"] = [0, 0], [1960, 200]
    note["title"] = "使用说明"

    # 新增 ExprLab 节点（id 5）
    exp = {
        "id": 5, "type": "ExprLabPicker", "pos": [460, 220], "size": [500, 330],
        "flags": {}, "order": 1, "mode": 0,
        "inputs": [
            {"localized_name": "随机种子", "name": "随机种子", "type": "INT", "widget": {"name": "随机种子"}, "link": None},
            {"localized_name": "每次重随机", "name": "每次重随机", "type": "BOOLEAN", "widget": {"name": "每次重随机"}, "link": None},
            {"localized_name": "模式", "name": "模式", "type": "COMBO", "widget": {"name": "模式"}, "link": None},
            {"localized_name": "表情", "name": "表情", "type": "STRING", "widget": {"name": "表情"}, "link": None},
            {"localized_name": "保留句", "name": "保留句", "type": "STRING", "widget": {"name": "保留句"}, "link": None},
            {"localized_name": "前缀", "name": "前缀", "type": "STRING", "widget": {"name": "前缀"}, "link": None},
        ],
        "outputs": [
            {"localized_name": "提示词", "name": "提示词", "type": "STRING", "links": [3]},
            {"localized_name": "自检报告", "name": "自检报告", "type": "STRING", "links": None},
            {"localized_name": "元数据", "name": "元数据", "type": "STRING", "links": None},
        ],
        "title": "② 表情手选 · ExprLab（点按钮开面板）",
        "properties": {"Node name for S&R": "ExprLabPicker"},
        "widgets_values": [42, False, "图鉴 3×2",
                           "neutral,smile_soft,laugh,angry,surprised,wink_tongue", LOCK, ""],
        "color": "#332", "bgcolor": "#553",
    }
    w["nodes"].append(exp)
    # 顶层链接：photo = [1, 1, 0, 2, 0, IMAGE] 保留；prompt = [3, 5, 0, 2, 2, STRING]
    for inp in inst["inputs"]:
        if inp["name"] == "prompt":
            inp["link"] = 3
    w["links"] = [l for l in w["links"] if l[0] != 3] + [[3, 5, 0, 2, 2, "STRING"]]
    w["last_node_id"] = 5
    w["last_link_id"] = 3
    w["groups"] = [
        {"title": "Qwen2.1 表情图鉴（ExprLab 手选 + Expressions Sheet LoRA）", "bounding": [-20, 190, 2000, 580], "color": "#b58b2a", "font_size": 24, "font": "Arial"},
    ]
    w["extra"] = {"ds": {"scale": 0.62, "offset": [20, 40]}}
    return w


# ---------------- 3) 表情多选 · 4/8 连发（8 槽位 → 8 条分支） ----------------

def _slot_choice(cn, id_):
    return f"{cn} · {id_}"


def build_batch():
    g = WF()
    note = g.add("MarkdownNote", [40, 0], [2000, 190], [
        "# Qwen2.1 表情多选 · 4 张 / 8 张连发（ExprLab）\n"
        "**用法**：① 换最左 LoadImage 的参考图（一张就够）→ ② 点 ExprLabBatch 节点上的「⚙ 打开表情多选面板」：选「4 张」或「8 张」→ 点表情卡片放进槽位 ①②③…（槽位号 = 下面分支号）→ Run。\n"
        "选了 4 张 = 只跑分支 1-4；选了 8 张 = 跑分支 1-8。**没选 / 超出张数的槽位对应的分支会被自动挡住（不采样、不存图、不耗时）**。\n"
        "输出在 `output/qwexpr_batch/slot1..slot8_*.png`（槽位号对应）。参数官方标准 25 步 / euler / simple / CFG 1；一致性 LoRA 默认开 0.7（Ctrl+B 旁路）；想换提示词不用改节点，面板选即可。\n"
        "面板：「🎲 随机填满」= 按槽位随机不重复；「推荐组合」= 4 张用 微笑/大笑/惊讶/害羞，8 张再多 生气/委屈/眨眼/哈欠。"
    ], [], [], title="使用说明", color="#432", bgcolor="#653")

    unet = g.add("UNETLoader", [40, 230], [430, 110], [UNET, "default"],
                 [win("unet_name", "COMBO"), win("weight_dtype", "COMBO")], [out("MODEL", "MODEL")])
    clip = g.add("CLIPLoader", [40, 370], [430, 130], [CLIP, "qwen_image", "default"],
                 [win("clip_name", "COMBO"), win("type", "COMBO"), win("device", "COMBO")], [out("CLIP", "CLIP")])
    vae = g.add("VAELoader", [40, 530], [430, 90], [VAE],
                [win("vae_name", "COMBO")], [out("VAE", "VAE")])

    cache = g.add("QwenImage21Cache", [520, 230], [300, 110], ["auto", "default"],
                  [sock("model", "MODEL"), win("device", "COMBO"), win("dtype", "COMBO")], [out("MODEL", "MODEL")])
    lora = g.add("LoraLoaderModelOnly", [520, 370], [430, 110], [LORA_CONSIST, 0.7],
                 [sock("model", "MODEL"), win("lora_name", "COMBO"), win("strength_model", "FLOAT")],
                 [out("MODEL", "MODEL")],
                 title="可选：一致性 LoRA（0.7；选中按 Ctrl+B 旁路）", color="#223", bgcolor="#335")
    img = g.add("LoadImage", [520, 530], [360, 340], ["_expr_src.png", "image"],
                [win("image", "COMBO")], [out("IMAGE", "IMAGE"), out("MASK", "MASK")],
                title="① 角色参考图（换图改这里）", color="#223", bgcolor="#335")

    # ExprLabBatch：张数 + 8 槽位 + 随机种子 + 保留句 + 前缀 → 8 个提示词 + 说明
    slot_defaults = ["smile_soft", "laugh", "surprised", "shy", None, None, None, None]
    lib_path = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/custom_nodes/ExprLab/presets/expr_library.json"
    bx = {d["id"]: d for d in json.load(open(lib_path, encoding="utf-8"))["items"]}
    EMPTY = "（未选）"
    slot_vals = [EMPTY if s is None else _slot_choice(bx[s]["cn"], s) for s in slot_defaults]
    tint = [win("张数", "COMBO")] + [win(f"表情{i}", "COMBO") for i in range(1, 9)] + \
           [win("随机种子", "INT"), win("保留句", "STRING"), win("前缀", "STRING")]
    tout = [out(f"提示词{i}", "STRING") for i in range(1, 9)] + [out("说明", "STRING")]
    exp = g.add("ExprLabBatch", [1010, 230], [480, 380],
                ["4 张"] + slot_vals + [42, LOCK, ""], tint, tout,
                title="② 表情多选 · 4/8连发（点按钮开面板）", color="#332", bgcolor="#553")

    g.link(unet, 0, cache, "model", "MODEL")
    g.link(cache, 0, lora, "model", "MODEL")

    X0, Y0, COLW, ROWH = 1560, 200, 1780, 560
    for i in range(8):
        col, row = i // 4, i % 4
        x = X0 + col * COLW
        y = Y0 + row * ROWH
        enc = g.add("TextEncodeQwenImage21", [x, y], [500, 360], ["", "", 1024],
                    [sock("clip", "CLIP"), win("prompt", "STRING"), win("negative_prompt", "STRING"),
                     win("resolution", "INT"), sock("images.image_1", "IMAGE"), sock("vae", "VAE")],
                    [out("positive", "CONDITIONING"), out("negative", "CONDITIONING"), out("latent", "LATENT")],
                    title=f"槽位{i + 1} · 编码（提示词←ExprLab 输出{i + 1}）")
        ks = g.add("KSampler", [x + 530, y], [320, 400], [20251213, "fixed", 25, 1.0, "euler", "simple", 1.0],
                   [sock("model", "MODEL"), win("seed", "INT"), win("steps", "INT"), win("cfg", "FLOAT"),
                    win("sampler_name", "COMBO"), win("scheduler", "COMBO"),
                    sock("positive", "CONDITIONING"), sock("negative", "CONDITIONING"),
                    sock("latent_image", "LATENT"), win("denoise", "FLOAT")],
                   [out("LATENT", "LATENT")], title=f"槽位{i + 1} · 采样（25步/CFG1）")
        dec = g.add("VAEDecode", [x + 880, y + 40], [210, 90], [],
                    [sock("samples", "LATENT"), sock("vae", "VAE")], [out("IMAGE", "IMAGE")],
                    title=f"槽位{i + 1} · 解码")
        save = g.add("SaveImage", [x + 1120, y], [380, 400], [f"qwexpr_batch/slot{i + 1}"],
                     [sock("images", "IMAGE"), win("filename_prefix", "STRING")], [out("images", "IMAGE")],
                     title=f"槽位{i + 1} · 存图（slot{i + 1}）", color="#232", bgcolor="#353")

        g.link(exp, i, enc, "prompt", "STRING")
        g.link(clip, 0, enc, "clip", "CLIP")
        g.link(vae, 0, enc, "vae", "VAE")
        g.link(img, 0, enc, "images.image_1", "IMAGE")
        g.link(lora, 0, ks, "model", "MODEL")
        g.link(enc, 0, ks, "positive", "CONDITIONING")
        g.link(enc, 1, ks, "negative", "CONDITIONING")
        g.link(enc, 2, ks, "latent_image", "LATENT")
        g.link(ks, 0, dec, "samples", "LATENT")
        g.link(vae, 0, dec, "vae", "VAE")
        g.link(dec, 0, save, "images", "IMAGE")

    return g, {
        "id": str(uuid.uuid4()), "revision": 0,
        "last_node_id": g.nid - 1, "last_link_id": g.lid - 1,
        "nodes": g.nodes, "links": g.links,
        "groups": [
            {"title": "模型（本机 chatrlabs Qwen2.1 int8）", "bounding": [20, 200, 480, 470], "color": "#3f789e", "font_size": 24, "font": "Arial"},
            {"title": "① 参考图 + ② 表情多选（4 张 / 8 张）", "bounding": [500, 200, 1010, 720], "color": "#8A8", "font_size": 24, "font": "Arial"},
            {"title": "生成分支：槽位 1-8 各自读取 ExprLab 对应输出；未选/超出张数的分支自动跳过", "bounding": [1530, 170, 3260, 2280], "color": "#b58b2a", "font_size": 24, "font": "Arial"},
        ],
        "config": {}, "extra": {"ds": {"scale": 0.4, "offset": [30, 60]}}, "version": 0.4,
    }


def validate(wf):
    nodes = {n["id"]: n for n in wf["nodes"]}
    assert len(nodes) == len(wf["nodes"]), "node id 重复"
    lmap = {}
    for l in wf["links"]:
        lid, oid, osl, tid, tsl, lt = l
        assert lid not in lmap, f"link {lid} 重复"
        lmap[lid] = l
        assert oid in nodes and tid in nodes, f"link {lid} 端点缺失"
        on, tn = nodes[oid], nodes[tid]
        assert osl < len(on["outputs"]), f"link {lid} 源 slot 越界"
        assert tsl < len(tn["inputs"]), f"link {lid} 目标 slot 越界"
        assert on["outputs"][osl]["links"] and lid in on["outputs"][osl]["links"], f"link {lid} 未登记在源输出"
        assert tn["inputs"][tsl]["link"] == lid, f"link {lid} 未登记在目标输入"
    for n in wf["nodes"]:
        for inp in n["inputs"]:
            if inp.get("link") is not None:
                assert inp["link"] in lmap, f"节点 {n['id']} 输入 {inp['name']} 指向不存在 link {inp['link']}"
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--install", action="store_true")
    a = ap.parse_args()

    g, wf1 = build_single()
    validate(wf1)
    f1 = os.path.join(HERE, "Qwen2.1-表情手选（ExprLab）.json")
    json.dump(wf1, open(f1, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("saved", f1, f"({len(wf1['nodes'])} nodes, {len(wf1['links'])} links)")

    wf2 = build_sheet(os.path.join(HERE, "downloads", "Expressions_Sheet.json"))
    validate(wf2)
    f2 = os.path.join(HERE, "Qwen2.1-表情图鉴手选（ExprLab+SheetLoRA）.json")
    json.dump(wf2, open(f2, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("saved", f2, f"({len(wf2['nodes'])} nodes, {len(wf2['links'])} links)")

    g3, wf3 = build_batch()
    validate(wf3)
    f3 = os.path.join(HERE, "Qwen2.1-表情多选（4或8张·ExprLab）.json")
    json.dump(wf3, open(f3, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("saved", f3, f"({len(wf3['nodes'])} nodes, {len(wf3['links'])} links)")

    if a.install:
        for f in (f1, f2, f3):
            shutil.copyfile(f, os.path.join(WF_DIR, os.path.basename(f)))
            print("  installed ->", os.path.join(WF_DIR, os.path.basename(f)))


if __name__ == "__main__":
    main()
