# -*- coding: utf-8 -*-
"""给《画风图鉴》《双人动作图鉴》加动漫系第 16 种画风「日漫手绘」分支（全局索引 23）。

- 子图 StyleLab 里加节点 9337：LoraLoader `krea2-detailed-monochrome-manga.safetensors` 1.0，接在 1304（旧 LoRA 槽输出）之后
- 路由节点 9300/9301 追加输入槽「分支23」，并连线
- 可重复执行：每次从 .bak-manga-20261216 还原后再打补丁
"""
import copy, json, os, shutil

WF = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/user/default/workflows"
FILES = [
    "@画风图鉴（StyleLab 分支）.json",
    "@双人动作图鉴（StyleLab 双人分支）.json",
]
BAK = ".bak-manga-20261216"
STYLE_INDEX = 23
NODE_ID = 9337
LORA = "krea2-detailed-monochrome-manga.safetensors"
STRENGTH = 1.0
TITLE = "15·日漫手绘（索引23）· detailed monochrome manga 1"


def patch(path):
    d = json.load(open(path, encoding="utf-8"))
    sg = None
    for s in d["definitions"]["subgraphs"]:
        if 9300 in {n["id"] for n in s["nodes"]} and 9326 in {n["id"] for n in s["nodes"]}:
            sg = s
            break
    assert sg is not None, path
    nodes = {n["id"]: n for n in sg["nodes"]}
    assert NODE_ID not in nodes, "already patched: " + path
    used = {l["id"] for l in sg["links"]}
    for lid in (9176, 9177, 9178, 9179):
        assert lid not in used, f"link {lid} in use"
    n9300, n9301, n1304, tpl = nodes[9300], nodes[9301], nodes[1304], nodes[9326]

    node = copy.deepcopy(tpl)
    node["id"] = NODE_ID
    node["title"] = TITLE
    node["pos"] = [4400, 2090]
    node["inputs"][0]["link"] = 9176
    node["inputs"][1]["link"] = 9177
    node["outputs"][0]["links"] = [9178]
    node["outputs"][1]["links"] = [9179]
    node["widgets_values"] = [LORA, STRENGTH, STRENGTH]
    if isinstance(node.get("widgets_values_named"), dict):
        node["widgets_values_named"].update({"lora_name": LORA, "strength_model": STRENGTH, "strength_clip": STRENGTH})

    n1304["outputs"][0]["links"].append(9176)
    n1304["outputs"][1]["links"].append(9177)

    for route in (n9300, n9301):
        lbl = f"分支{STYLE_INDEX}"
        assert not any(i.get("name") == lbl for i in route["inputs"])
        route["inputs"].append({"localized_name": lbl, "name": lbl, "type": "*", "link": None})
    slot_m = [i["name"] for i in n9300["inputs"]].index(f"分支{STYLE_INDEX}")
    slot_c = [i["name"] for i in n9301["inputs"]].index(f"分支{STYLE_INDEX}")
    n9300["inputs"][slot_m]["link"] = 9178
    n9301["inputs"][slot_c]["link"] = 9179

    sg["nodes"].append(node)
    sg["links"].extend([
        {"id": 9176, "origin_id": 1304, "origin_slot": 0, "target_id": NODE_ID, "target_slot": 0, "type": "MODEL"},
        {"id": 9177, "origin_id": 1304, "origin_slot": 1, "target_id": NODE_ID, "target_slot": 1, "type": "CLIP"},
        {"id": 9178, "origin_id": NODE_ID, "origin_slot": 0, "target_id": 9300, "target_slot": slot_m, "type": "MODEL"},
        {"id": 9179, "origin_id": NODE_ID, "origin_slot": 1, "target_id": 9301, "target_slot": slot_c, "type": "CLIP"},
    ])
    return d


def verify(path):
    d = json.load(open(path, encoding="utf-8"))
    sg = [s for s in d["definitions"]["subgraphs"] if 9300 in {n["id"] for n in s["nodes"]}][0]
    nodes = {n["id"]: n for n in sg["nodes"]}
    ids = {l["id"] for l in sg["links"]}
    assert all(i.get("link") is None or i["link"] in ids for n in sg["nodes"] for i in n.get("inputs", []))
    assert all(o.get("links") is None or all(x in ids for x in o["links"]) for n in sg["nodes"] for o in n.get("outputs", []))
    r = nodes[9300]["inputs"]
    assert r[-1]["name"] == "分支23" and r[-1]["link"] == 9178, r[-1]
    assert nodes[NODE_ID]["widgets_values"][:2] == [LORA, STRENGTH]
    print("  verified", os.path.basename(path), "| links", len(sg["links"]), "| 分支23 slot", len(r) - 2)


def main():
    for fn in FILES:
        p = os.path.join(WF, fn)
        if os.path.exists(p + BAK):
            shutil.copy2(p + BAK, p)
        else:
            shutil.copy2(p, p + BAK)
        d = patch(p)
        open(p, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        verify(p)
        print("patched", fn)


if __name__ == "__main__":
    main()
