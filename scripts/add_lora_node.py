# -*- coding: utf-8 -*-
"""从原工作流派生一份「+ 可选表情 LoRA」副本（原文件不动）。
插入 LoraLoader #23（装在 6 个风格 LoRA 之后、KSampler / 文本编码之前），并加说明 Note #24。
"""
import json, os

WF_DIR = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/user/default/workflows"
SRC = os.path.join(WF_DIR, "Krea2-表情重绘（局部眼睛）.json")
DST = os.path.join(WF_DIR, "Krea2-表情重绘（局部眼睛）+可选表情LoRA.json")
BASE = os.path.dirname(os.path.abspath(__file__))
DST_WS = os.path.join(BASE, "Krea2-表情重绘（局部眼睛）+可选表情LoRA.json")

LORA = "krea2_detailed_emotions_v1.safetensors"
S = 0.8

NOTE = """## 这是什么

原版 `Krea2-表情重绘（局部眼睛）` 的副本，只多了一个可选节点 **⑦ 表情 LoRA**（装在 6 个风格 LoRA 之后）：

`LoRA1…6 → ⑦ 表情 LoRA → CLIPTextEncode / KSampler`

## 怎么用

- 想用表情 LoRA：保持启用，选文件、调强度（model 和 clip 同步）。
- 想回到原版：选中 ⑦ 按 **Ctrl+B** 旁路（或删掉）。
- 换 LoRA 时 `widgets_values` 里的文件名必须是你本地 `models/loras/` 里真实存在的名字。

| 文件 | 推荐强度 | 备注 |
|---|---|---|
| krea2_detailed_emotions_v1.safetensors | 0.7–0.9（实测 0.8） | Detailed Emotions and Expressions，细节最足 |
| krea2_expression_helper_v1.safetensors | 0.7–0.8 | Expression Helper，基础情绪 |
| krea2_natural_expressions_V2.safetensors | 0.8 | Natural Expressions V2，微表情 |

Detailed Emotions 的触发词 `Detailed Emotions and Expressions` 可加在 ③ 提示词开头。

## 实测结论（2026-12-16，同一 seed / 同提示词 / 同遮罩）

- 只遮眼睛时（本工作流原样）：3 个 LoRA 与 baseline 的差异只局限在眼睛，肉眼几乎看不出「更会演」；原提示词（半阖眼上瞟）baseline 已能做到。遮罩内相对 baseline 的平均像素差只有 8.6–10.9/255。
- 翻眼（只剩眼白、瞳孔消失，denoise 1.0 + 强度 1.0）：baseline 就能让**一只眼**变全白，但另一只仍保留青绿虹膜；3 个 LoRA 都**没能**让两只眼同时翻白，只是把另一只眼的虹膜往上推了一点。
- 惊讶（瞪大眼、瞳孔缩成小点，denoise 0.75）：baseline 已能做出，Expression Helper 0.8 的瞪眼最夸张，差异仍属细节级。
- 关键变量其实是**遮罩范围 + 提示词 + denoise**：把遮罩换成整张脸（椭圆覆盖眉/眼/鼻/嘴/脸颊）后，同一提示词连 baseline 都能做出瞪眼张嘴的震惊表情，3 个 LoRA 只是让瞳孔更小、腮红/泪光更多一点。

## 结论

只改眼睛的场景，这些表情 LoRA 不是「刚需」，提升很有限；它们的主战场是整脸表情（嘴、眉、脸颊），而且要和整脸遮罩 + 具体五官描述一起用。
"""

def main():
    d = json.load(open(SRC, encoding="utf-8"))
    nodes = {n["id"]: n for n in d["nodes"]}
    links = {l[0]: l for l in d["links"]}

    # 原 link 15 = CLIP 11→12；link 24 = MODEL 11→17
    assert links[15][1] == 11 and links[15][3] == 12
    assert links[24][1] == 11 and links[24][3] == 17

    new_node = {
        "id": 23, "type": "LoraLoader", "pos": [900, 960], "size": [360, 130],
        "flags": {}, "order": 0, "mode": 0,
        "properties": {"Node name for S&R": "LoraLoader"},
        "inputs": [{"name": "model", "type": "MODEL", "link": 34},
                   {"name": "clip", "type": "CLIP", "link": 35}],
        "outputs": [{"name": "MODEL", "type": "MODEL", "slot_index": 0, "links": [24]},
                    {"name": "CLIP", "type": "CLIP", "slot_index": 1, "links": [15]}],
        "widgets_values": [LORA, S, S],
        "title": "⑦ 表情 LoRA（Ctrl+B 旁路回原版）",
    }
    note_node = {
        "id": 24, "type": "Note", "pos": [40, 1930], "size": [430, 620],
        "flags": {}, "order": 0, "mode": 0,
        "properties": {"Node name for S&R": "Note"},
        "inputs": [], "outputs": [], "widgets_values": [NOTE], "title": "📖 表情 LoRA 说明（实测）",
    }
    d["nodes"].extend([new_node, note_node])

    # 新增 11→23 两条连线
    d["links"].append([34, 11, 0, 23, 0, "MODEL"])
    d["links"].append([35, 11, 1, 23, 1, "CLIP"])
    # 改 15 / 24 的源为 23
    for l in d["links"]:
        if l[0] == 15:
            l[1], l[2] = 23, 1
        if l[0] == 24:
            l[1], l[2] = 23, 0
    # 节点 11 输出槽 links 补上
    nodes[11]["outputs"][0]["links"] = [34]
    nodes[11]["outputs"][1]["links"] = [35]
    # 12 的 clip 输入 link 15 不变（源已改 23）；17 的 model 输入 link 24 不变
    d["last_node_id"] = 24
    d["last_link_id"] = 35
    d["id"] = "krea2-expr-eye-plus-lora-0001"

    for p in (DST, DST_WS):
        with open(p, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
        print("saved", p)

if __name__ == "__main__":
    main()
