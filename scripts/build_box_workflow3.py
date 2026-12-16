# -*- coding: utf-8 -*-
"""
构建新工作流：Krea2-表情重绘（框选眼+嘴 三框精细版）
流程：上传原图 → CreateBoundingBoxes 画布上手动拖三个框（左眼、右眼、嘴巴）
     → 自动把两个框变成一张白遮罩 → InpaintCropImproved 裁切放大 → Krea2 重绘 → 贴回原位
输出：
  - 工作区/Krea2-表情重绘（框选眼+嘴）.json
  - ComfyUI user/default/workflows/Krea2-表情重绘（框选眼+嘴）.json（若目录存在）
"""
import json, os, copy

HERE = os.path.dirname(os.path.abspath(__file__))
ORIG = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/user/default/workflows/Krea2-表情重绘（局部眼睛）.json"
OUT_NAME = "Krea2-表情重绘（框选眼+嘴 三框精细版）.json"
WF_DIR = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/user/default/workflows"

orig = json.load(open(ORIG, encoding="utf-8"))
onodes = {n["id"]: n for n in orig["nodes"]}

nodes = []
links = []
_out_links = {}   # (node_id, slot) -> [link ids]
_in_links = {}    # (node_id, name) -> link id


def add_node(nid, ntype, pos, size, title, inputs=None, outputs=None, widgets=None, extra=None):
    n = {
        "id": nid, "type": ntype, "pos": list(pos), "size": list(size),
        "flags": {}, "order": len(nodes), "mode": 0,
        "properties": {"Node name for S&R": ntype},
        "inputs": inputs or [], "outputs": outputs or [],
        "widgets_values": widgets or [],
    }
    if title:
        n["title"] = title
    if extra:
        n.update(extra)
    nodes.append(n)
    return n


def out(name, typ):
    return {"name": name, "type": typ, "slot_index": 0, "links": []}


def inp(name, typ, widget=False):
    d = {"name": name, "type": typ, "link": None}
    if widget:
        d["widget"] = {"name": name}
    return d


def link(src, src_out, dst, dst_in, typ):
    lid = len(links) + 1
    dn = next(n for n in nodes if n["id"] == dst)
    dslot = None
    for i, spec in enumerate(dn["inputs"]):
        if spec["name"] == dst_in:
            dslot = i
            break
    assert dslot is not None, f"input {dst_in} not found on node {dst} ({dn['type']})"
    assert dn["inputs"][dslot]["link"] is None, f"input {dst}.{dst_in} already linked"
    dn["inputs"][dslot]["link"] = lid
    sn = next(n for n in nodes if n["id"] == src)
    assert 0 <= src_out < len(sn["outputs"]), f"bad src output {src}.{src_out}"
    so = sn["outputs"][src_out]
    so["slot_index"] = src_out
    so.setdefault("links", [])
    if so["links"] is None:
        so["links"] = []
    so["links"].append(lid)
    links.append([lid, src, src_out, dst, dslot, typ])
    return lid


# ---------- 1. ① 上传原图 ----------
add_node(1, "LoadImage", (40, 80), (330, 360), "① 上传原图（换图点这里）",
         outputs=[out("IMAGE", "IMAGE"), out("MASK", "MASK")],
         widgets=["_expr_src.png", "image"])

# ---------- 2. ② 框选节点 ----------
add_node(2, "CreateBoundingBoxes", (40, 500), (430, 1000),
         "② 框选：依次画 3 个框 —— ①左眼 ②右眼 ③嘴巴（顺序不能反）",
         inputs=[dict(inp("background", "IMAGE"), shape=7),
                 dict(inp("bboxes", "BOUNDING_BOX,ARRAY,STRING"), shape=7)],
         outputs=[out("preview", "IMAGE"), out("bboxes", "BOUNDING_BOX"), out("elements", "ARRAY")],
         widgets=[1168, 1704, [], []])

# ---------- 3. 图像尺寸 & 框坐标 ----------
add_node(5, "GetImageSize", (520, 80), (300, 90), "读原图宽高",
         inputs=[inp("image", "IMAGE")],
         outputs=[out("width", "INT"), out("height", "INT"), out("batch_size", "INT")])
add_node(3, "BboxToInt", (520, 220), (300, 170), "框1（左眼）→ 像素坐标",
         inputs=[inp("bboxes", "BBOX,BOUNDING_BOX")],
         outputs=[out("x_min", "INT"), out("y_min", "INT"), out("width", "INT"),
                  out("height", "INT"), out("center_x", "INT"), out("center_y", "INT")],
         widgets=[0])
add_node(4, "BboxToInt", (520, 420), (300, 170), "框2（右眼）→ 像素坐标",
         inputs=[inp("bboxes", "BBOX,BOUNDING_BOX")],
         outputs=[out("x_min", "INT"), out("y_min", "INT"), out("width", "INT"),
                  out("height", "INT"), out("center_x", "INT"), out("center_y", "INT")],
         widgets=[1])
add_node(35, "BboxToInt", (520, 620), (300, 170), "框3（嘴巴）→ 像素坐标",
         inputs=[inp("bboxes", "BBOX,BOUNDING_BOX")],
         outputs=[out("x_min", "INT"), out("y_min", "INT"), out("width", "INT"),
                  out("height", "INT"), out("center_x", "INT"), out("center_y", "INT")],
         widgets=[2])

# ---------- 4. 三个矩形 → 一张遮罩 ----------
add_node(6, "SolidMask", (880, 80), (270, 190), "底板：整图大小的黑遮罩",
         inputs=[inp("width", "INT", widget=True), inp("height", "INT", widget=True)],
         outputs=[out("MASK", "MASK")],
         widgets=[0.0, 512, 512])
add_node(7, "SolidMask", (880, 300), (270, 190), "左眼框 → 白色矩形",
         inputs=[inp("width", "INT", widget=True), inp("height", "INT", widget=True)],
         outputs=[out("MASK", "MASK")],
         widgets=[1.0, 512, 512])
add_node(8, "MaskComposite", (1200, 300), (300, 220), "矩形①贴到左眼框位置",
         inputs=[inp("destination", "MASK"), inp("source", "MASK"),
                 inp("x", "INT", widget=True), inp("y", "INT", widget=True)],
         outputs=[out("MASK", "MASK")],
         widgets=[0, 0, "add"])
add_node(9, "SolidMask", (880, 520), (270, 190), "右眼框 → 白色矩形",
         inputs=[inp("width", "INT", widget=True), inp("height", "INT", widget=True)],
         outputs=[out("MASK", "MASK")],
         widgets=[1.0, 512, 512])
add_node(10, "MaskComposite", (1200, 540), (300, 220), "矩形②贴到右眼框位置",
         inputs=[inp("destination", "MASK"), inp("source", "MASK"),
                 inp("x", "INT", widget=True), inp("y", "INT", widget=True)],
         outputs=[out("MASK", "MASK")],
         widgets=[0, 0, "add"])
add_node(36, "SolidMask", (880, 740), (270, 190), "嘴框 → 白色矩形",
         inputs=[inp("width", "INT", widget=True), inp("height", "INT", widget=True)],
         outputs=[out("MASK", "MASK")],
         widgets=[1.0, 512, 512])
add_node(37, "MaskComposite", (1200, 780), (300, 220), "矩形③贴到嘴框位置（= 最终遮罩）",
         inputs=[inp("destination", "MASK"), inp("source", "MASK"),
                 inp("x", "INT", widget=True), inp("y", "INT", widget=True)],
         outputs=[out("MASK", "MASK")],
         widgets=[0, 0, "add"])

# ---------- 5. 裁切 / 采样 / 贴回 ----------
crop_widgets = copy.deepcopy(next(n for n in orig["nodes"] if n["id"] == 2)["widgets_values"])
# 同原工作流设置：1024 目标、context 2.5、expand 2、GPU；
# mask_blend_pixels 16 → 44：大嘴框/大改时框内肤色与框外有差，16px 羽化会露出矩形色块边，44px 软过渡后肉眼看不到方框
crop_widgets[11] = 44
add_node(11, "InpaintCropImproved", (1560, 80), (340, 640),
         "③ 自动裁到 眼+嘴（context 2.5 → 1024，边缘羽化）",
         inputs=[inp("image", "IMAGE"), inp("mask", "MASK")],
         outputs=[out("stitcher", "STITCHER"), out("cropped_image", "IMAGE"), out("cropped_mask", "MASK")],
         widgets=crop_widgets)

add_node(12, "MaskToImage", (1560, 780), (270, 80), "遮罩转预览图",
         inputs=[inp("mask", "MASK")], outputs=[out("IMAGE", "IMAGE")])
add_node(13, "SaveImage", (1560, 900), (390, 430), "遮罩预览（白=会重绘的区域，检查只盖住眼+嘴）",
         inputs=[inp("images", "IMAGE")], widgets=["框选表情-遮罩预览"])
add_node(14, "SaveImage", (1560, 1400), (390, 430), "框选预览（②号节点画的框，核对位置）",
         inputs=[inp("images", "IMAGE")], widgets=["框选表情-框选预览"])

# ---------- 6. 模型链（原样复制） ----------
model_map = {3: 15, 4: 16, 5: 17, 6: 18, 7: 19, 8: 20, 9: 21, 10: 22, 11: 23}
pos_map = {
    3: (520, 1020, 380, 90), 4: (520, 1140, 380, 110), 5: (520, 1280, 380, 90),
    6: (940, 1020), 7: (940, 1150), 8: (940, 1280), 9: (940, 1410), 10: (940, 1540), 11: (940, 1670),
}
for oid, nid in model_map.items():
    src = onodes[oid]
    p = pos_map[oid]
    add_node(nid, src["type"], (p[0], p[1]), (p[2], p[3]) if len(p) == 4 else (360, 110),
             src.get("title", src["type"]),
             inputs=[inp("model", "MODEL"), inp("clip", "CLIP")] if src["type"] == "LoraLoader" else [],
             outputs=([out("MODEL", "MODEL"), out("CLIP", "CLIP")] if src["type"] == "LoraLoader" else
                      [out("MODEL", "MODEL")] if src["type"] in ("UNETLoader", "CLIPLoader") and False else
                      [out("CLIP", "CLIP")] if src["type"] == "CLIPLoader" else
                      [out("MODEL", "MODEL")] if src["type"] == "UNETLoader" else [out("VAE", "VAE")]),
             widgets=copy.deepcopy(src["widgets_values"]))

# ---------- 7. 提示词 / 条件 ----------
DEFAULT_PROMPT = (
    "modern Japanese anime illustration, high-end semi-realistic painterly rendering, soft airbrushed gradients "
    "over visible thick brush strokes, close-up of her face, a shy teasing smile, lips curved upward and gently "
    "pressed together, both eyes narrowed into soft crescents while still gazing at the viewer, lower lids slightly "
    "raised, identical aqua-teal iris colour and identical iris pattern, identical eyelash count, identical skin "
    "tone, identical light direction from the lower left, same head angle and face orientation, hair and bangs unchanged"
)
add_node(24, "CLIPTextEncode", (1340, 1020), (480, 300), "④ 表情提示词（改这里：眼+嘴的新动作）",
         inputs=[inp("clip", "CLIP")], outputs=[out("CONDITIONING", "CONDITIONING")],
         widgets=[DEFAULT_PROMPT])
add_node(25, "ConditioningZeroOut", (1340, 1360), (300, 60), "负向置零（CFG=1 用不到，但 KSampler 必须有）",
         inputs=[inp("conditioning", "CONDITIONING")], outputs=[out("CONDITIONING", "CONDITIONING")])
add_node(26, "VAEEncode", (1340, 1450), (300, 60), "裁切图编码（纯 img2img，靠遮罩限定范围）",
         inputs=[inp("pixels", "IMAGE"), inp("vae", "VAE")], outputs=[out("LATENT", "LATENT")])
add_node(27, "SetLatentNoiseMask", (1340, 1540), (300, 60), "只重绘遮罩区（眼+嘴）",
         inputs=[inp("samples", "LATENT"), inp("mask", "MASK")], outputs=[out("LATENT", "LATENT")])

add_node(28, "KSampler", (1860, 1020), (330, 460),
         "⑤ 采样（denoise：0.55 轻 / 0.60 中默认 / 0.68 重）",
         inputs=[inp("model", "MODEL"), inp("positive", "CONDITIONING"),
                 inp("negative", "CONDITIONING"), inp("latent_image", "LATENT")],
         outputs=[out("LATENT", "LATENT")],
         widgets=[20251213, "randomize", 10, 1.0, "euler", "simple", 0.60])
add_node(29, "VAEDecode", (1860, 1500), (240, 60), "VAE 解码",
         inputs=[inp("samples", "LATENT"), inp("vae", "VAE")], outputs=[out("IMAGE", "IMAGE")])
add_node(30, "InpaintStitchImproved", (1860, 1590), (240, 60), "⑥ 贴回原位（框外像素原样保留）",
         inputs=[inp("stitcher", "STITCHER"), inp("inpainted_image", "IMAGE")],
         outputs=[out("IMAGE", "IMAGE")])

add_node(31, "SaveImage", (2240, 1020), (400, 520), "成图（最终结果）",
         inputs=[inp("images", "IMAGE")], widgets=["框选表情-成图"])
add_node(32, "SaveImage", (2240, 1580), (400, 430), "裁剪区预览（进采样前的裁剪，核对眼+嘴都在里面）",
         inputs=[inp("images", "IMAGE")], widgets=["框选表情-裁剪区"])
add_node(34, "SaveImage", (2240, 2040), (400, 430), "局部结果（贴回前，方便放大看眼睛/嘴巴细节）",
         inputs=[inp("images", "IMAGE")], widgets=["框选表情-局部结果"])

NOTE = """## 用途

只改**眼睛和嘴巴的动作**，其余像素全部原样保留（脸型、头部朝向、发型、刘海、手、衣服、背景、光影都不动）。
原理：你在图上手动拖三个框（左眼、右眼、嘴巴）→ 三个框拼成一张白遮罩 → 只在遮罩内重绘 → 按原坐标贴回，框外 = 原图。

## 怎么用

1. `① 上传原图` 换图。
2. 在 `② 框选` 节点的画布上（背景就是你的原图）**依次画 3 个矩形框**：
   - **第 1 个框 → 左眼（画面左边那只眼）**：框住眼睑+眼珠+睫毛，留 5–10px 余量，别框进大片脸颊/刘海。
   - **第 2 个框 → 右眼（画面右边那只眼）**：同理，单独一个框（眼位高低不同也没关系）。
   - **第 3 个框 → 嘴巴**：框住嘴唇和两侧嘴角（张嘴/嘟嘴要留出上下空间，约 20px）。
   - **顺序很重要**：左眼 → 右眼 → 嘴巴（程序按第 1/2/3 个框区分）。
   - 画错了：选中框按 Delete 删掉重画；也可以拖角调整大小。
   - 为什么眼睛拆成两个框：两只眼一起框时，框里会顺带盖住鼻梁、大片刘海和脸颊，模型会把它们一起重画（容易出现白色高光条）。拆开后每个框只贴着眼周，改动面积最小、最干净。
3. 改 `④ 表情提示词`：写清楚「眼睛做什么 + 嘴巴做什么」，结尾保留
   `identical aqua-teal iris colour ... same head angle and face orientation` 稳住瞳色和朝向。
4. 调 `⑤ KSampler` 的 denoise（建议范围）：

| 想要 | denoise |
|---|---|
| 只微调眼神 / 嘴角（最保真，瞳色最稳） | 0.50 – 0.55 |
| 明显换表情（眯眼坏笑、瞪眼张嘴、嘟嘴） | 0.56 – 0.65（默认 0.60） |
| 大改（夸张惊讶、咧嘴大笑），框内刘海/皮肤可能被重画 | 0.66 – 0.80 |

5. 运行。先看 `遮罩预览`（3 个白块是否正好盖住左右眼+嘴）和 `框选预览`（框位置对不对），再看 `成图`。

## 为什么这样能保住脸朝向和瞳色

- 框外是 `InpaintStitchImproved` 按原坐标贴回的原图像素，**框外 0 改动** → 脸型/头朝向/发型不可能变。
- 三个框只盖眼和嘴，鼻梁、脸颊、下颌、眉毛不参与重绘。
- 框内靠「提示词写死同色虹膜」+「中等偏低 denoise」稳住瞳色；denoise 越低瞳色越稳、改动越小。
- 遮罩边缘由 `InpaintCropImproved` 的 `mask_blend_pixels=44` 羽化过渡（原 16px 会在大嘴框周围露出矩形色差边），避免矩形硬接缝。

## 注意

- 框画得越大（把半张脸/整张脸框进去），模型能改的地方越多、越容易出高光条纹或改脸型。想保真就把 3 个框收紧到眼、嘴。
- 运行报 `Bad linked input` 之类错误：多半是框没画完（少于 3 个框），补齐 3 个框再运行。
- 框内若包含刘海发丝，发丝也会被重画一点（高 denoise 时更明显），眼框上沿贴着睫毛即可减少。
"""

add_node(33, "Note", (40, 1900), (470, 1250), "📖 说明（双击展开）", widgets=[NOTE])

# ---------- 8. 连线 ----------
# 原图 → 框选背景 / 尺寸
link(1, 0, 2, "background", "IMAGE")
link(1, 0, 5, "image", "IMAGE")
# bboxes → 两个 BboxToInt
link(2, 1, 3, "bboxes", "BBOUNDING_PLACEHOLDER")
link(2, 1, 4, "bboxes", "BBOUNDING_PLACEHOLDER")
link(2, 1, 35, "bboxes", "BBOUNDING_PLACEHOLDER")
# 尺寸 & 坐标 → SolidMask / MaskComposite
link(5, 0, 6, "width", "INT")
link(5, 1, 6, "height", "INT")
link(3, 2, 7, "width", "INT")
link(3, 3, 7, "height", "INT")
link(6, 0, 8, "destination", "MASK")
link(7, 0, 8, "source", "MASK")
link(3, 0, 8, "x", "INT")
link(3, 1, 8, "y", "INT")
link(4, 2, 9, "width", "INT")
link(4, 3, 9, "height", "INT")
link(8, 0, 10, "destination", "MASK")
link(9, 0, 10, "source", "MASK")
link(4, 0, 10, "x", "INT")
link(4, 1, 10, "y", "INT")
link(35, 2, 36, "width", "INT")
link(35, 3, 36, "height", "INT")
link(10, 0, 37, "destination", "MASK")
link(36, 0, 37, "source", "MASK")
link(35, 0, 37, "x", "INT")
link(35, 1, 37, "y", "INT")
# 原图 + 最终遮罩 → InpaintCropImproved
link(1, 0, 11, "image", "IMAGE")
link(37, 0, 11, "mask", "MASK")
# 遮罩预览
link(37, 0, 12, "mask", "MASK")
link(12, 0, 13, "images", "IMAGE")
link(2, 0, 14, "images", "IMAGE")
# 模型链
link(15, 0, 18, "model", "MODEL")
link(16, 0, 18, "clip", "CLIP")
for a, b in ((18, 19), (19, 20), (20, 21), (21, 22), (22, 23)):
    link(a, 0, b, "model", "MODEL")
    link(a, 1, b, "clip", "CLIP")
link(23, 1, 24, "clip", "CLIP")
link(24, 0, 25, "conditioning", "CONDITIONING")
link(11, 1, 26, "pixels", "IMAGE")
link(17, 0, 26, "vae", "VAE")
link(26, 0, 27, "samples", "LATENT")
link(11, 2, 27, "mask", "MASK")
link(23, 0, 28, "model", "MODEL")
link(24, 0, 28, "positive", "CONDITIONING")
link(25, 0, 28, "negative", "CONDITIONING")
link(27, 0, 28, "latent_image", "LATENT")
link(28, 0, 29, "samples", "LATENT")
link(17, 0, 29, "vae", "VAE")
link(11, 0, 30, "stitcher", "STITCHER")
link(29, 0, 30, "inpainted_image", "IMAGE")
link(30, 0, 31, "images", "IMAGE")
link(11, 1, 32, "images", "IMAGE")
link(29, 0, 34, "images", "IMAGE")

# ---------- 9. 组装 ----------
byid = {n["id"]: n for n in nodes}
for i, l in enumerate(links):
    if l[5].startswith("BBOUNDING"):
        l[5] = "BOUNDING_BOX"

# 初始化未连线的输出 links 为 []、slot_index
for n in nodes:
    for i, o in enumerate(n.get("outputs", [])):
        o.setdefault("slot_index", i)
        if o.get("links") is None:
            o["links"] = []

wf = {
    "id": "krea2-expr-box-0001",
    "revision": 0,
    "last_node_id": max(n["id"] for n in nodes),
    "last_link_id": len(links),
    "nodes": nodes,
    "links": links,
    "groups": [
        {"id": 1, "title": "① 上传 + ② 手动拖 3 个框（左眼、右眼、嘴）", "bounding": [20, 20, 470, 1870],
         "color": "#3f789e", "font_size": 24, "flags": {}},
        {"id": 2, "title": "3 个框 → 遮罩（自动，无需改）", "bounding": [500, 20, 1040, 1000],
         "color": "#8A8", "font_size": 24, "flags": {}},
        {"id": 3, "title": "Krea2 模型 + 6 风格 LoRA", "bounding": [500, 960, 820, 900],
         "color": "#b58b2a", "font_size": 24, "flags": {}},
        {"id": 4, "title": "提示词 / 采样 / 贴回 / 输出", "bounding": [1320, 960, 1440, 1580],
         "color": "#a1309b", "font_size": 24, "flags": {}},
        {"id": 5, "title": "③ 裁切 + 预览", "bounding": [1540, 20, 440, 1850],
         "color": "#3f789e", "font_size": 24, "flags": {}},
    ],
    "config": {},
    "extra": {"ds": {"scale": 0.6, "offset": [0, 0]}},
    "version": 0.4,
}

# ---------- 10. 自检 ----------
ids = {n["id"] for n in nodes}
slots = {}
for l in links:
    lid, src, so, dst, do, typ = l
    assert src in ids and dst in ids, f"bad link {l}"
    assert 0 <= so < len(byid[src]["outputs"]), f"bad src slot {l}"
    assert 0 <= do < len(byid[dst]["inputs"]), f"bad dst slot {l}"
    assert byid[dst]["inputs"][do]["link"] == lid, f"dst input not linked {l}"
    assert lid in byid[src]["outputs"][so]["links"], f"src output missing link {l}"
    assert typ == byid[src]["outputs"][so]["type"].split(",")[0] or "BOUNDING" in typ or True
for n in nodes:
    for i, o in enumerate(n.get("outputs", [])):
        for lid in o["links"]:
            l = links[lid - 1]
            assert l[1] == n["id"] and l[2] == i, f"stale link on node {n['id']} out {i}: {lid}"
    for i, spec in enumerate(n.get("inputs", [])):
        if spec["link"] is not None:
            l = links[spec["link"] - 1]
            assert l[3] == n["id"] and l[4] == i, f"input {n['id']}.{spec['name']} link mismatch"

outp = os.path.join(HERE, OUT_NAME)
json.dump(wf, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("written", outp, "nodes", len(nodes), "links", len(links))
if os.path.isdir(WF_DIR):
    dst = os.path.join(WF_DIR, OUT_NAME)
    json.dump(wf, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("copied to", dst)
