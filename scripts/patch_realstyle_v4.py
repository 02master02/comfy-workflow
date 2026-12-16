# -*- coding: utf-8 -*-
"""给《真人图鉴》《真人双人图鉴》补真人画风分支（v4 = v3 的 20/21 + 新增 22 真人·仙侠）。

分支：
   20 真人·国风        （写手直通，不挂风格 LoRA；写实汉服古风摄影）
   21 真人·旧版偶像感  （krea2-Cc-MJ-影视柔光 0.6；旧版日系半写实 galgame 偶像手感）
   22 真人·仙侠        （架空仙侠幻想服装；默认写手直通，可改为 wlop LoRA）
可重复执行：每次先还原 .bak-realstyle3-20261216（v3 之前的备份）再打补丁。
"""
import copy, json, os, shutil

WF = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/user/default/workflows"
FILES = [
    "@真人图鉴（StyleLab 真人分支）.json",
    "@真人双人图鉴（StyleLab 双人分支）.json",
]
BAK = ".bak-realstyle3-20261216"

# 仙侠分支风格 LoRA：奇幻写实 0.6（实拍对比：比直通更有真实肤质与布料质感，比 wlop 更接近真人摄影）
XIANXIA_LORA = ("krea2-fantasy-realism.safetensors", 0.6)

BRANCHES = [
    (20, 9335, "20·真人·国风 · 写实汉服古风（写手直通，不挂风格 LoRA）", None),
    (21, 9336, "21·真人·旧版偶像感 · 影视柔光 0.6", ("krea2-Cc-MJ-影视柔光.safetensors", 0.6)),
    (22, 9337, "22·真人·仙侠 · 架空仙侠幻想服装（奇幻写实 0.6）", XIANXIA_LORA),
]

NOTE_TEXT = (
    "📷 真人画风图鉴（真人系多画风）\n\n"
    "· 画风节点＝📷 真人画风 · StyleLab（下拉只有真人系 9 种）：\n"
    "  真人（影视柔光）/ 真人·时尚杂志 / 真人·复古胶片 / 真人·暗黑电影 / 真人·奇幻写实 / 真人·写实油画 / 真人·国风 / 真人·旧版偶像感 / 真人·仙侠\n"
    "· 选「随机」＝每张在 9 种真人画风内随机；选「轮换全部」＝连跑时按顺序轮流出完 9 种（一套真人画风图鉴）。\n"
    "· 每个画风对应 StyleLab 子图里的专属分支（索引 14–22）：14 影视柔光 0.6；15 时尚杂志 0.9；16 复古胶片 0.9；17 暗黑电影 0.8；18 奇幻写实 0.85；19 写实油画 0.85；20 国风（写实汉服古风写真，无风格 LoRA 直通）；21 旧版偶像感（旧版日系半写实 galgame 偶像手感，影视柔光 0.6）；22 仙侠（架空仙侠幻想服装：半透流光薄纱/金绣/飘带/银饰珠链，云海仙宫，奇幻写实 0.6）。\n"
    "· 分支 14–22 前统一串 东亚面孔 LoRA（Asian Mix v6.0-R4 1.0，节点 9341）；双人版自动用 krea2-duo-真人·xx.txt。\n"
    "· 服装 / 背景沿用主库（OutfitLab / SceneLab），TASK 口径与服装门控规则照旧；旧版偶像感的 TASK 由 LabHub 自动切半写实 galgame 口径。"
)


def load(p):
    return json.load(open(p, encoding="utf-8"))


def dump(d, p):
    open(p, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, separators=(",", ":")))


def patch(path):
    d = load(path)
    sg = None
    for s in d["definitions"]["subgraphs"]:
        ids = {n["id"] for n in s["nodes"]}
        if {9300, 9301, 9341, 9329} <= ids:
            sg = s
            break
    assert sg is not None, path + ": StyleLab subgraph not found"
    nodes = {n["id"]: n for n in sg["nodes"]}
    used = {l["id"] for l in sg["links"]}
    n9300, n9301, n9341 = nodes[9300], nodes[9301], nodes[9341]
    tpl = nodes[9329]
    next_link = 9202
    for bi, nid, title, lora in BRANCHES:
        assert nid not in nodes, f"{path}: node {nid} already exists"
        in_m, in_c, out_m, out_c = next_link, next_link + 1, next_link + 2, next_link + 3
        next_link += 4
        assert not ({in_m, in_c, out_m, out_c} & used)
        used |= {in_m, in_c, out_m, out_c}

        for route in (n9300, n9301):
            lbl = f"分支{bi}"
            assert not any(i.get("name") == lbl for i in route["inputs"]), f"{path}: route already has {lbl}"
            route["inputs"].append({"localized_name": lbl, "name": lbl, "type": "*", "link": None})
        slot_m = [i["name"] for i in n9300["inputs"]].index(f"分支{bi}")
        slot_c = [i["name"] for i in n9301["inputs"]].index(f"分支{bi}")

        if lora is None:
            node = {
                "id": nid, "type": "StyleLabBypass", "pos": [2880, 2700 + (bi - 15) * 170], "size": [330, 110],
                "flags": {}, "order": 0, "mode": 0,
                "properties": {"Node name for S&R": "StyleLabBypass"},
                "title": title,
                "inputs": [
                    {"localized_name": "model", "name": "model", "type": "MODEL", "link": in_m},
                    {"localized_name": "clip", "name": "clip", "type": "CLIP", "link": in_c},
                ],
                "outputs": [
                    {"localized_name": "MODEL", "name": "MODEL", "type": "MODEL", "slot_index": 0, "links": [out_m]},
                    {"localized_name": "CLIP", "name": "CLIP", "type": "CLIP", "slot_index": 1, "links": [out_c]},
                ],
                "widgets_values": [],
            }
        else:
            lname, strength = lora
            node = copy.deepcopy(tpl)
            node["id"] = nid
            node["title"] = title
            node["pos"] = [2880, 2700 + (bi - 15) * 170]
            node["widgets_values"] = [lname, strength, strength]
            if isinstance(node.get("widgets_values_named"), dict):
                node["widgets_values_named"].update({"lora_name": lname, "strength_model": strength, "strength_clip": strength})
            node["inputs"][0]["link"] = in_m
            node["inputs"][1]["link"] = in_c
            node["outputs"][0]["links"] = [out_m]
            node["outputs"][1]["links"] = [out_c]

        n9341["outputs"][0]["links"].append(in_m)
        n9341["outputs"][1]["links"].append(in_c)
        n9300["inputs"][slot_m]["link"] = out_m
        n9301["inputs"][slot_c]["link"] = out_c

        sg["nodes"].append(node)
        sg["links"].extend([
            {"id": in_m, "origin_id": 9341, "origin_slot": 0, "target_id": nid, "target_slot": 0, "type": "MODEL"},
            {"id": in_c, "origin_id": 9341, "origin_slot": 1, "target_id": nid, "target_slot": 1, "type": "CLIP"},
            {"id": out_m, "origin_id": nid, "origin_slot": 0, "target_id": 9300, "target_slot": slot_m, "type": "MODEL"},
            {"id": out_c, "origin_id": nid, "origin_slot": 1, "target_id": 9301, "target_slot": slot_c, "type": "CLIP"},
        ])

    hit = 0
    for n in d["nodes"]:
        if n.get("type") == "Note" and n["id"] == 9340:
            n["widgets_values"] = [NOTE_TEXT]
            n["title"] = "📷 真人画风图鉴说明（真人系 9 种画风）"
            hit += 1
    if not hit:
        d["nodes"].append({
            "id": 9340, "type": "Note", "pos": [640, -160], "size": [520, 220], "flags": {}, "order": 0, "mode": 0,
            "properties": {"text": ""}, "title": "📷 真人画风图鉴说明（真人系 9 种画风）", "widgets_values": [NOTE_TEXT],
        })
    return d


def main():
    for fn in FILES:
        p = os.path.join(WF, fn)
        assert os.path.exists(p), p
        if os.path.exists(p + BAK):
            shutil.copy2(p + BAK, p)
        else:
            shutil.copy2(p, p + BAK)
        d = patch(p)
        dump(d, p)
        print("patched", fn, os.path.getsize(p))


if __name__ == "__main__":
    main()
