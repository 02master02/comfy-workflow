# -*- coding: utf-8 -*-
"""给 4 个图鉴工作流的 StyleLab 子图插入「东亚面孔」共用 LoRA 节点 9341：
   hina_Krea2Turbo_asianMix_v6.0-R4.safetensors（Asian Mix v6.0-R4，rank32，0.8/0.8）
   - 真人图鉴 / 真人双人图鉴：串在分支 14–19（全部真人画风）之前，所有真人画风共用
   - 画风图鉴 / 双人动作图鉴：只串在 分支 14（真人）之前，其它动漫分支不受影响
   节点 1304（基础 LoRA 槽，6 只旧 LoRA 全关）→ 9341 东亚 LoRA → 各分支 LoRA → 路由
"""
import copy, json, os, shutil, sys

WF_USER = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/user/default/workflows"
WF_REPO = r"C:/Users/MASTER/WorkBuddy/2026-12-16-09-40-00/comfy-workflow/workflows"
BAK = ".bak-eastasian-20261216"

LORA = "hina_Krea2Turbo_asianMix_v6.0-R4.safetensors"
STRENGTH = 0.8
NODE_ID = 9341
TITLE = "东亚面孔(中日韩) · Asian Mix v6.0-R4 0.8 → 真人分支共用"

# (文件名, 是否真人专用工作流)
FILES = [
    ("@真人图鉴（StyleLab 真人分支）.json", True),
    ("@真人双人图鉴（StyleLab 双人分支）.json", True),
    ("@画风图鉴（StyleLab 分支）.json", False),
    ("@双人动作图鉴（StyleLab 双人分支）.json", False),
]

NOTE_ADD = (
    "\n· 人物固定东亚（中日韩）面孔：共用 LoRA hina_Krea2Turbo_asianMix_v6.0-R4（0.8）串在"
    + ("分支 14–19 之前" if True else "")
    + "；要暂时关掉可在 StyleLab 子图里 bypass 节点 9341（东亚面孔），不改强度。"
)


def patch(path, real_only):
    d = json.load(open(path, encoding="utf-8"))
    sg = None
    for s in d["definitions"]["subgraphs"]:
        ids = {n["id"] for n in s["nodes"]}
        if {9300, 9301, 1304, 9329} <= ids:
            sg = s
            break
    assert sg is not None, path + ": StyleLab subgraph not found"
    nodes = {n["id"]: n for n in sg["nodes"]}
    assert NODE_ID not in nodes, "9341 already exists in " + path
    n1304 = nodes[1304]
    targets = [9329, 9330, 9331, 9332, 9333, 9334] if real_only else [9329]
    for t in targets:
        assert t in nodes and nodes[t]["type"] == "LoraLoader", f"{path}: branch node {t} missing"
    tset = set(targets)

    # 1) 把 1304 → 各真人分支 的 model/clip 链接改挂到 9341 下
    rewired = []
    for l in sg["links"]:
        if l["origin_id"] == 1304 and l["origin_slot"] in (0, 1) and l["target_id"] in tset:
            l["origin_id"] = NODE_ID
            rewired.append((l["origin_slot"], l["id"], l["target_id"]))
    assert len(rewired) == 2 * len(targets), f"{path}: expected {2*len(targets)} links, got {len(rewired)}"

    # 2) 1304 outputs 去掉这些 link id
    for slot in (0, 1):
        ids = [l for l in n1304["outputs"][slot]["links"] if all(l != lid for os_, lid, _ in rewired if os_ == slot)]
        n1304["outputs"][slot]["links"] = ids

    next_id = max(l["id"] for l in sg["links"]) + 1
    link_model = {"id": next_id, "origin_id": 1304, "origin_slot": 0, "target_id": NODE_ID, "target_slot": 0, "type": "MODEL"}
    link_clip = {"id": next_id + 1, "origin_id": 1304, "origin_slot": 1, "target_id": NODE_ID, "target_slot": 1, "type": "CLIP"}
    sg["links"].extend([link_model, link_clip])
    n1304["outputs"][0]["links"].append(link_model["id"])
    n1304["outputs"][1]["links"].append(link_clip["id"])

    # 3) 新建 9341 节点（以分支 14 的 LoraLoader 为模板）
    node = copy.deepcopy(nodes[9329])
    node["id"] = NODE_ID
    node["title"] = TITLE
    node["pos"] = [2480, 2560]
    node["size"] = [360, 130]
    node.pop("widgets_values_named", None)
    node["widgets_values"] = [LORA, STRENGTH, STRENGTH]
    node["widgets_values_named"] = {"lora_name": LORA, "strength_model": STRENGTH, "strength_clip": STRENGTH}
    # 输入：model/clip 接 1304；widget 输入保持空链接
    for inp in node["inputs"]:
        if inp.get("name") == "model":
            inp["link"] = link_model["id"]
        elif inp.get("name") == "clip":
            inp["link"] = link_clip["id"]
        else:
            inp["link"] = None
    # 输出：model/clip 接所有被改挂的分支链接
    node["outputs"][0]["links"] = [lid for os_, lid, _ in rewired if os_ == 0]
    node["outputs"][1]["links"] = [lid for os_, lid, _ in rewired if os_ == 1]
    sg["nodes"].append(node)

    # 4) 更新 Note 9340 文案（有就改）
    for n in d["nodes"]:
        if n["id"] == 9340 and n.get("type") == "Note":
            txt = n["widgets_values"][0]
            add = NOTE_ADD if real_only else (
                "\n· 人物固定东亚（中日韩）面孔：真人分支（分支 14）前串了共用 LoRA hina_Krea2Turbo_asianMix_v6.0-R4（0.8）；"
                "要暂时关掉可在 StyleLab 子图里 bypass 节点 9341（东亚面孔）。"
            )
            if "东亚面孔" not in txt:
                n["widgets_values"][0] = txt.rstrip() + add
    return d


def main():
    for fn, real_only in FILES:
        p = os.path.join(WF_USER, fn)
        if os.path.exists(p) and not os.path.exists(p + BAK):
            shutil.copy2(p, p + BAK)
        d = patch(p, real_only)
        open(p, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        # 同步到仓库
        rp = os.path.join(WF_REPO, fn)
        open(rp, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        print("patched:", fn, "(real_only)" if real_only else "(branch14 only)")


if __name__ == "__main__":
    main()
