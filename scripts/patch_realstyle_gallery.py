# -*- coding: utf-8 -*-
"""把《真人图鉴》《真人双人图鉴》升级为「真人画风图鉴」：
   . StyleLab 子图里新增 分支15..19 的真人画风 LoRA 链（对应 krea2-style-order.json 15..19）：
       15 真人·时尚杂志  krea2-editorial-magazine-fashion  0.9
       16 真人·复古胶片  krea2-lightbox-kodak-portra-400    0.9
       17 真人·暗黑电影  krea2-dark-fantasy-film           0.8
       18 真人·奇幻写实  krea2-fantasy-realism             0.85
       19 真人·写实油画  krea2-grimm-realistic-painting    0.85
   . 顶部节点 9200 从 StyleLabPicker 换成 RealStylePicker（下拉只列真人系画风，默认随机）
   . 更新 Note 9340 说明
"""
import copy, json, os, shutil, sys

WF = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/user/default/workflows"
FILES = [
    "@真人图鉴（StyleLab 真人分支）.json",
    "@真人双人图鉴（StyleLab 双人分支）.json",
]
BAK = ".bak-realstyle2-20261216"

BRANCHES = [
    # (branch_index, node_id, title, lora, strength)
    (15, 9330, "15·真人·时尚杂志 · editorialfashion 0.9", "krea2-editorial-magazine-fashion.safetensors", 0.9),
    (16, 9331, "16·真人·复古胶片 · Kodak Portra 400 0.9", "krea2-lightbox-kodak-portra-400.safetensors", 0.9),
    (17, 9332, "17·真人·暗黑电影 · dark fantasy film 0.8", "krea2-dark-fantasy-film.safetensors", 0.8),
    (18, 9333, "18·真人·奇幻写实 · FantasyRealism 0.85", "krea2-fantasy-realism.safetensors", 0.85),
    (19, 9334, "19·真人·写实油画 · GrimmsPaint 0.85", "krea2-grimm-realistic-painting.safetensors", 0.85),
]

NOTE_TEXT = (
    "📷 真人画风图鉴（真人系多画风）\n\n"
    "· 画风节点＝📷 真人画风 · StyleLab（下拉只有真人系 6 种）：\n"
    "  真人（影视柔光）/ 真人·时尚杂志 / 真人·复古胶片 / 真人·暗黑电影 / 真人·奇幻写实 / 真人·写实油画\n"
    "· 选「随机」＝每张在 6 种真人画风内随机；选「轮换全部」＝连跑时按顺序轮流出完 6 种（一套真人画风图鉴）。\n"
    "· 每个画风对应 StyleLab 子图里的专属分支（索引 14–19，各自挂一只真人写实 LoRA + 同名写手技能；双人版自动用 krea2-duo-真人·xx.txt）。\n"
    "· 服装 / 背景沿用主库（OutfitLab / SceneLab），TASK 口径与服装门控规则照旧。"
)


def load(p):
    return json.load(open(p, encoding="utf-8"))


def dump(d, p):
    open(p, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, separators=(",", ":")))


def patch(path):
    d = load(path)
    # ---------- 1) 子图分支 15..19 ----------
    sg = None
    for s in d["definitions"]["subgraphs"]:
        ids = {n["id"] for n in s["nodes"]}
        if {9300, 9301, 1304, 9328, 9329} <= ids:
            sg = s
            break
    assert sg is not None, path + ": StyleLab subgraph not found"
    nodes = {n["id"]: n for n in sg["nodes"]}
    used_link_ids = {l["id"] for l in sg["links"]}
    n1304 = nodes[1304]
    n9300, n9301 = nodes[9300], nodes[9301]
    tpl = nodes[9329]

    # 分支输入槽位（按名字找，不硬编码）
    def slot_of(node, name):
        for i, inp in enumerate(node["inputs"]):
            if inp.get("name") == name:
                return i
        raise AssertionError(f"{node['id']} has no input {name}")

    new_node_ids = {b[1] for b in BRANCHES}
    assert not (new_node_ids & set(nodes)), "branch nodes already exist: " + path
    next_link = 9180
    for bi, nid, title, lora, strength in BRANCHES:
        assert nid not in nodes
        node = copy.deepcopy(tpl)
        node["id"] = nid
        node["title"] = title
        node["pos"] = [2880, 2700 + (bi - 15) * 170]
        node["size"] = tpl.get("size", [330, 130])
        node["widgets_values"] = [lora, strength, strength]
        if isinstance(node.get("widgets_values_named"), dict):
            node["widgets_values_named"].update({
                "lora_name": lora, "strength_model": strength, "strength_clip": strength})

        in_m, in_c, out_m, out_c = next_link, next_link + 1, next_link + 2, next_link + 3
        next_link += 4
        assert not ({in_m, in_c, out_m, out_c} & used_link_ids)
        used_link_ids |= {in_m, in_c, out_m, out_c}

        node["inputs"][0]["link"] = in_m
        node["inputs"][1]["link"] = in_c
        node["outputs"][0]["links"] = [out_m]
        node["outputs"][1]["links"] = [out_c]

        n1304["outputs"][0]["links"].append(in_m)
        n1304["outputs"][1]["links"].append(in_c)

        s0 = slot_of(n9300, f"分支{bi}")
        s1 = slot_of(n9301, f"分支{bi}")
        assert n9300["inputs"][s0].get("link") is None and n9301["inputs"][s1].get("link") is None
        n9300["inputs"][s0]["link"] = out_m
        n9301["inputs"][s1]["link"] = out_c

        sg["nodes"].append(node)
        sg["links"].extend([
            {"id": in_m, "origin_id": 1304, "origin_slot": 0, "target_id": nid, "target_slot": 0, "type": "MODEL"},
            {"id": in_c, "origin_id": 1304, "origin_slot": 1, "target_id": nid, "target_slot": 1, "type": "CLIP"},
            {"id": out_m, "origin_id": nid, "origin_slot": 0, "target_id": 9300, "target_slot": s0, "type": "MODEL"},
            {"id": out_c, "origin_id": nid, "origin_slot": 1, "target_id": 9301, "target_slot": s1, "type": "CLIP"},
        ])

    # ---------- 2) 顶部 9200 → RealStylePicker ----------
    hit = 0
    for n in d["nodes"]:
        if n["id"] == 9200 and n.get("type") == "StyleLabPicker":
            n["type"] = "RealStylePicker"
            n.setdefault("properties", {})["Node name for S&R"] = "RealStylePicker"
            n["title"] = "📷 真人画风 · StyleLab（随机 / 轮换全部 / 固定真人画风）"
            n["widgets_values"] = ["随机"]
            hit += 1
        elif n.get("type") == "Note" and n["id"] == 9340:
            n["widgets_values"] = [NOTE_TEXT]
            n["title"] = "📷 真人画风图鉴说明（真人系 6 种画风）"
    assert hit == 1, f"{path}: expected 1 StyleLabPicker@9200, got {hit}"
    # 确认曾经有 Note 9340
    assert any(n["id"] == 9340 for n in d["nodes"]), path + ": Note 9340 missing"
    return d


def main():
    for fn in FILES:
        p = os.path.join(WF, fn)
        assert os.path.exists(p), p
        if not os.path.exists(p + BAK):
            shutil.copy2(p, p + BAK)
        d = patch(p)
        dump(d, p)
        print("patched", fn, os.path.getsize(p))


if __name__ == "__main__":
    main()
