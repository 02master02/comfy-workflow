# -*- coding: utf-8 -*-
"""
构建 Krea2 版「一键 表情 / 动作 / 多视图」工作流（原 Qwen-Image 2.1 工作流换 Krea2 引擎）。

- 模型链：krea2_turbo_nvfp4 + qwen3vl-4b-abliterated(krea2) + qwen_image_vae + 6 个现代厚涂 LoRA
- 一致性：Krea2 不能像 Qwen-Image-Edit 那样吃参考图（实测 ref 只会复刻原图），
  所以改成「画风头 + 任务提示词 + 角色设定」三段拼接，角色靠文字设定 + 固定 seed 保持一致。
- 5 个原模式 + 6 三视图：1 表情差分·动漫风 / 2 表情差分·写实风 / 3 动作差分(12选1) /
  4 多角度(12选1) / 5 自定义 / 6 三视图设定
"""
import json, os, copy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_NAME = "Krea2-一键+表情_动作_多视图+生成.json"
WF_DIR = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/user/default/workflows"

# ----------------------------------------------------------------------------
# 文本
# ----------------------------------------------------------------------------
STYLE = (
    "modern Japanese anime illustration, high-end semi-realistic painterly rendering, soft airbrushed "
    "gradients over visible thick brush strokes, luminous translucent skin with soft subsurface scattering, "
    "delicate individual eyelashes, fine hair strands catching rim light, crisp clean lineart, high detail"
)

CHAR = (
    "人物设定：一位冰蓝色长发的年轻女子，一侧垂着粗长的麻花辫，发间别着小朵白色与粉色花朵发饰，"
    "清澈的浅蓝色眼睛，白皙透亮的皮肤，淡粉色腮红；身穿黑色蕾丝挂脖连衣裙，颈间系着黑色缎带颈饰。\n"
    "背景与画质：整片平整的浅紫白色单一底色，柔和均匀的漫射光，画面里看不到地面、投影与任何道具；"
    "画面中不出现任何文字、水印或边框。"
)

EXPR_ANIME = (
    "做一张四列两行的表情差分网格图：同一个人物、同一角度、同一景别（胸部以上）、同一背景与同一光照；"
    "八格从左到右、从上到下依次为：正面平静、微笑、大笑、害羞脸红、惊讶张嘴、生气皱眉、闭眼笑、侧头看向镜头；"
    "每一格只改变表情与头部轻微的朝向，发型、服装、配饰、瞳色与画风在八格中完全一致，格与格之间留出均等的白色间隔。"
)

EXPR_REAL = (
    "做一张四列两行的表情差分网格图：同一个人物、同一角度、同一景别（胸部以上）、同一背景与同一光照；"
    "八格从左到右、从上到下依次为：平静中性、嘴角上扬的微笑、露齿轻笑、眉心收拢的不悦、眉毛上挑眼睛睁大的惊讶、"
    "一侧眉毛扬起并微微眯眼的疑惑、眉毛内端上抬眼角下垂的难过、双眼闭合的放松；"
    "每一格的表情都要一眼可辨，靠眉毛的形态、眼睛的开合程度、嘴角的走向与下颌的松紧来拉开差别，"
    "八格幅度依次覆盖从克制到明显的完整区间，同时不超出真实情绪的自然幅度，不做瞪眼到眼白全露、咧嘴到耳根这类夸张变形；"
    "八格中头部位置、身体朝向与手部位置保持不变，发型、服装、配饰、瞳色与皮肤质感完全一致，格与格之间留出均等的白色间隔。"
)

THREE_VIEW = (
    "生成她的三视图角色设定图：三个等宽的全身立姿视图横向并列，从左到右依次为正面、正侧面、背面，"
    "三格共用浅色背景与同一套光照，人物的头顶与脚底落在同一条水平基线上，身高、头身比例、体型与镜头距离完全一致；"
    "三个视图一律双臂自然下垂并略微离开身体、双脚并拢站立、目视前方，侧视那格只呈现侧脸轮廓且头部不转向镜头，"
    "背面那格完整露出后脑、长发背面、头饰与衣物背面的款式及系带；"
    "三格的脸部、发型、发色与发饰、眼睛、服装、配饰、鞋袜的款式、颜色与数量完全一致；画面中不出现任何文字。"
)

CUSTOM = (
    "画她的正视图全身像：镜头正对人物、从头顶到脚底完整入镜，身体正对镜头、双臂自然下垂、双脚并拢；"
    "整张画面只画这一个角色，人物居中并完整入镜。"
)

ACT_PAIRS = [
    ("踮起脚尖、双臂举过头顶向上伸展", "蹲在地上、双手撑在身前的地面、抬头看向镜头"),
    ("双手交叠在身前、微微屈膝、低头", "趴伏在地、一只手臂撑在地面、上身抬起、另一只手向后上方伸展、侧头看向镜头"),
    ("一手抱在颈后、另一只手插在腰侧、身体侧倾", "凌空跃起、双腿屈起、双臂向两侧张开"),
    ("双臂交抱在胸前、一只手抓住另一侧的手肘", "坐在地面、一条腿曲起抬高、食指抵在唇前做噤声手势、另一只手撑在身侧"),
    ("单腿屈膝抬起、脚背绷直", "跪坐、双手放在膝上、身体前倾"),
    ("低头看向自己的手、另一只手自然垂下", "跪坐在地上、一只手抬起在脸侧、另一只手放在腿上"),
    ("一手抬起到耳侧、头微微侧向镜头", "单膝跪地、一只手撑在地面、另一只手搭在膝上"),
    ("蹲下、双手抱膝、下巴抵在膝上", "侧卧在地面、一只手撑住头部、双腿自然弯曲交叠"),
    ("坐在地上、双腿并拢向前伸展、双手撑在身后", "背对镜头奔跑中回头、身体侧转、一条腿向后抬起"),
    ("双手撑地、双膝着地、身体伏低、抬头看向镜头", "身体侧转、回头看向镜头、一只手向前平伸、掌心朝下"),
    ("身体侧转、向前倾身、一只手向前伸出像在抓取、另一只手向后摆动", "背对镜头跪坐、回头看向镜头、双手放在膝上"),
    ("背对镜头站立、双手交握在身后、肩膀略微下沉", "身体侧转蹲下、一只手撑在膝上、回头看向镜头"),
]
ACTIONS = [f"画一张左右分格的全身动作设定图：画面被中间一条细白线均分成左右两格，同一个人物、同一机位、同一光照；"
           f"左格为{a}；右格为{b}；每格中角色全身从头到脚完整入镜，头顶上方与脚底下方各留白，人物不超出格子也不被裁切；"
           f"两格的姿势都带动作；两格背景都是整片平整的浅紫白色单一底色，没有地面线、投影和道具，两格之间留出均等的白色间隔。"
           for a, b in ACT_PAIRS]

ANGLES = [
    "画她的面部特写：镜头正对面部、取景从头顶到锁骨，五官、眼神与表情清晰可辨；整张画面只画这一个角色，面部居中并填满取景框。",
    "画她的正视图全身像（远景全身）：镜头正对人物、从头顶到脚底完整入镜，头顶上方与脚底下方都留出大片空白，人物高度约占画面高度的三分之二；身体正对镜头、双臂自然下垂、双脚并拢；整张画面只画这一个角色，人物居中并完整入镜。",
    "画她的侧视图全身像（远景全身）：镜头位于人物正左方、与腰部等高并水平拍摄，从头顶到脚底完整入镜，头顶上方与脚底下方都留出大片空白，人物高度约占画面高度的三分之二；身体呈现完整的侧面轮廓、头部不转向镜头；整张画面只画这一个角色，人物居中并完整入镜。",
    "画她的后视图全身像（远景全身）：镜头位于人物正后方、与腰部等高并水平拍摄，从头顶到脚底完整入镜，头顶上方与脚底下方都留出大片空白，人物高度约占画面高度的三分之二；完整露出后脑、长发背面与背部，头部保持背向镜头；整张画面只画这一个角色，人物居中并完整入镜。",
    "画她的头顶俯视特写：从人物头顶正上方垂直向下俯拍，画面正中是头顶的发旋，头发以发旋为圆心向四周散开、覆在肩背之上，肩线与胸部的外轮廓在发旋下方展开；整张画面只画这一个角色，头部与肩胸居中并填满取景框。",
    "画她的高机位俯视全身像：机位在人物头顶斜上方、向下四十五度俯拍，从头顶到脚底完整入镜；人物头部顺势略低、脸部朝向斜下方，画面里最先看到的是头顶发旋与肩背，肩线比胯线更宽、身体略呈前后压缩、腿部向远处收短；整张画面只画这一个角色，人物居中并完整入镜。",
    "画她的侧脸轮廓特写：镜头位于人物左方、与人物等高并水平拍摄，画面里只能看到脸的侧面，额头、鼻尖、嘴唇与下巴连成一条完整的侧向轮廓线，另一侧的脸颊、眼睛与耳朵都看不到；整张画面只画这一个角色，头部居中并填满取景框。",
    "画她的四十五度侧面特写：镜头从人物左前方四十五度方向拍摄、取景从头顶到肩部，脸部呈现明显的侧向轮廓；整张画面只画这一个角色。",
    "画她的左侧半身像：从人物左侧拍摄、取景从头顶到腰胯，身体侧向、面部朝向镜头；整张画面只画这一个角色，人物居中并完整入镜。",
    "画她的背面半身像：从人物正后方拍摄、取景从头顶到腰胯，完整露出后脑、长发背面与背部的造型，头部保持背向镜头；整张画面只画这一个角色，人物居中并完整入镜。",
    "画她的正面四十五度全身像（远景全身）：镜头从人物左前方四十五度方向拍摄、从头顶到脚底完整入镜，头顶上方与脚底下方都留出大片空白，人物高度约占画面高度的三分之二；身体略微侧转、面部朝向镜头；整张画面只画这一个角色，人物居中并完整入镜。",
    "画她的背面四十五度全身像（远景全身）：镜头从人物左后方四十五度方向拍摄、从头顶到脚底完整入镜，头顶上方与脚底下方都留出大片空白，人物高度约占画面高度的三分之二；呈现背面的斜侧轮廓，头部保持背向镜头；整张画面只画这一个角色，人物居中并完整入镜。",
]

# ----------------------------------------------------------------------------
# 构图工具
# ----------------------------------------------------------------------------
nodes = []
links = []
byid = {}


def add_node(nid, ntype, pos, size, title=None, inputs=None, outputs=None, widgets=None, extra=None):
    n = {
        "id": nid, "type": ntype, "pos": list(pos), "size": list(size),
        "flags": {}, "order": len(nodes), "mode": 0,
        "properties": {"Node name for S&R": ntype},
        "inputs": inputs or [], "outputs": outputs or [],
        "widgets_values": widgets if widgets is not None else [],
    }
    if title:
        n["title"] = title
    if extra:
        n.update(extra)
    nodes.append(n)
    byid[nid] = n
    return n


def out(name, typ='*'):
    return {"name": name, "type": typ, "slot_index": 0, "links": []}


def wout(name, typ='*'):
    return {"name": name, "type": typ, "links": []}


def inp(name, typ, widget=False):
    d = {"name": name, "type": typ, "link": None}
    if widget:
        d["widget"] = {"name": name}
    return d


def link(src, src_out, dst, dst_in, typ):
    lid = len(links) + 1
    dn = byid[dst]
    dslot = None
    for i, spec in enumerate(dn["inputs"]):
        if spec["name"] == dst_in:
            dslot = i
            break
    assert dslot is not None, f"input {dst_in} not found on node {dst} ({dn['type']})"
    assert dn["inputs"][dslot]["link"] is None, f"input {dst}.{dst_in} already linked"
    dn["inputs"][dslot]["link"] = lid
    sn = byid[src]
    so = sn["outputs"][src_out]
    so["slot_index"] = src_out
    if so.get("links") is None:
        so["links"] = []
    so["links"].append(lid)
    links.append([lid, src, src_out, dst, dslot, typ])
    return lid


# ----------------------------------------------------------------------------
# 1. 模型链：Krea2 + 6 个风格 LoRA
# ----------------------------------------------------------------------------
add_node(1, "UNETLoader", (40, 90), (330, 82), "Krea2 主模型（krea2_turbo_nvfp4）",
         outputs=[wout("MODEL", "MODEL")], widgets=["krea2_turbo_nvfp4.safetensors", "default"])
add_node(2, "CLIPLoader", (40, 200), (330, 106), "文本编码器（Qwen3-VL 4B · 类型选 krea2）",
         outputs=[wout("CLIP", "CLIP")], widgets=["qwen3vl-4b-abliterated_fp8_e4m3fn.safetensors", "krea2", "default"])
add_node(3, "VAELoader", (40, 340), (330, 60), "VAE（qwen_image_vae）",
         outputs=[wout("VAE", "VAE")], widgets=["qwen_image_vae.safetensors"])

LORAS = [
    ("wlop_c1-st4000.safetensors", 0.30, 0.30),
    ("light_c1-st2000.safetensors", 0.40, 1.00),
    ("Krea2Rella_c1-st8000.safetensors", 0.40, 1.00),
    ("KREA_MIDJ_1.safetensors", 0.25, 0.25),
    ("z3zz4-k2-4_c1-st5000.safetensors", 0.55, 0.55),
    ("si_(wooupp)_000001000.safetensors", 0.25, 0.25),
]
for i, (name, sm, sc) in enumerate(LORAS):
    nid = 4 + i
    lnode = add_node(nid, "LoraLoader", (410, 90 + i * 122), (360, 110),
                     f"风格 LoRA {i+1}：{name.split('.')[0]}（{sm}）· 默认旁路，要厚涂质感再 Ctrl+B 打开",
                     inputs=[inp("model", "MODEL"), inp("clip", "CLIP")],
                     outputs=[wout("MODEL", "MODEL"), wout("CLIP", "CLIP")],
                     widgets=[name, sm, sc])
    lnode["mode"] = 4  # 默认旁路：开启后画面偏灰、提示词服从度下降（已实测）

# ----------------------------------------------------------------------------
# 2. 文本块
# ----------------------------------------------------------------------------
add_node(10, "PrimitiveStringMultiline", (850, 90), (430, 190), "画风头 STYLE（英文画风词，可改）",
         outputs=[wout("STRING", "STRING")], widgets=[STYLE])
add_node(11, "PrimitiveStringMultiline", (850, 300), (430, 230), "角色设定 CHARACTER（换角色改这里）",
         outputs=[wout("STRING", "STRING")], widgets=[CHAR])
add_node(12, "PrimitiveStringMultiline", (850, 550), (430, 150), "自定义提示词（仅 5.自定义 用）",
         outputs=[wout("STRING", "STRING")], widgets=[CUSTOM])
add_node(20, "PrimitiveStringMultiline", (850, 720), (430, 170), "1. 表情差分 · 动漫风（1 张 4×2）",
         outputs=[wout("STRING", "STRING")], widgets=[EXPR_ANIME])
add_node(21, "PrimitiveStringMultiline", (850, 910), (430, 210), "2. 表情差分 · 写实风（1 张 4×2）",
         outputs=[wout("STRING", "STRING")], widgets=[EXPR_REAL])
add_node(22, "PrimitiveStringMultiline", (850, 1140), (430, 180), "6. 三视图设定图（1 张）",
         outputs=[wout("STRING", "STRING")], widgets=[THREE_VIEW])

# 动作 12 个 & 多角度 12 个
for i, t in enumerate(ACTIONS):
    add_node(30 + i, "PrimitiveStringMultiline", (1330 + (i % 3) * 440, 90 + (i // 3) * 150),
             (420, 140), f"动作 {i+1:02d}：{ACT_PAIRS[i][0][:10]}… / {ACT_PAIRS[i][1][:10]}…",
             outputs=[wout("STRING", "STRING")], widgets=[t])
for i, t in enumerate(ANGLES):
    add_node(50 + i, "PrimitiveStringMultiline", (1330 + (i % 3) * 440, 760 + (i // 3) * 130),
             (420, 120), f"视角 {i+1:02d}：{t[3:13]}…",
             outputs=[wout("STRING", "STRING")], widgets=[t])

# ----------------------------------------------------------------------------
# 3. 索引开关
# ----------------------------------------------------------------------------
add_node(70, "easy int", (2680, 130), (250, 58), "动作编号 1–12（模式 3 用）",
         inputs=[inp("value", "INT", widget=True)], outputs=[wout("int", "INT")], widgets=[1],
         extra={"color": "#232", "bgcolor": "#353"})
add_node(71, "easy anythingIndexSwitch", (2960, 90), (260, 560), "动作选择 ← 动作编号",
         inputs=[inp("index", "INT", widget=True)] + [inp(f"value{k}", "*") for k in range(0, 13)],
         outputs=[wout("value", "*")], widgets=[1])
for k in range(1, 13):
    link(30 + k - 1, 0, 71, f"value{k}", "*")
link(70, 0, 71, "index", "INT")

add_node(72, "easy int", (2680, 1000), (250, 58), "视角编号 1–12（模式 4 用）",
         inputs=[inp("value", "INT", widget=True)], outputs=[wout("int", "INT")], widgets=[1],
         extra={"color": "#232", "bgcolor": "#353"})
add_node(73, "easy anythingIndexSwitch", (2960, 960), (260, 560), "视角选择 ← 视角编号",
         inputs=[inp("index", "INT", widget=True)] + [inp(f"value{k}", "*") for k in range(0, 13)],
         outputs=[wout("value", "*")], widgets=[1])
for k in range(1, 13):
    link(50 + k - 1, 0, 73, f"value{k}", "*")
link(72, 0, 73, "index", "INT")

add_node(75, "easy int", (2680, 1600), (250, 58), "总编号 1–6（1表情动漫 2表情写实 3动作 4多角度 5自定义 6三视图）",
         inputs=[inp("value", "INT", widget=True)], outputs=[wout("int", "INT")], widgets=[1],
         extra={"color": "#232", "bgcolor": "#353"})
add_node(74, "easy anythingIndexSwitch", (2960, 1540), (260, 310), "任务选择 ← 总编号",
         inputs=[inp("index", "INT", widget=True)] + [inp(f"value{k}", "*") for k in range(0, 7)],
         outputs=[wout("value", "*")], widgets=[1])
link(20, 0, 74, "value1", "*")
link(21, 0, 74, "value2", "*")
link(71, 0, 74, "value3", "*")
link(73, 0, 74, "value4", "*")
link(12, 0, 74, "value5", "*")
link(22, 0, 74, "value6", "*")
link(75, 0, 74, "index", "INT")

# ----------------------------------------------------------------------------
# 4. 拼接：STYLE + 任务 + 角色设定
# ----------------------------------------------------------------------------
add_node(76, "StringConcatenate", (3280, 90), (280, 150), "任务 + 角色设定",
         inputs=[inp("string_a", "STRING", widget=True), inp("string_b", "STRING", widget=True),
                 inp("delimiter", "STRING", widget=True)],
         outputs=[wout("STRING", "STRING")], widgets=["", "", "\n"])
link(74, 0, 76, "string_a", "STRING")
link(11, 0, 76, "string_b", "STRING")

add_node(77, "StringConcatenate", (3280, 280), (280, 150), "画风头 + 上面",
         inputs=[inp("string_a", "STRING", widget=True), inp("string_b", "STRING", widget=True),
                 inp("delimiter", "STRING", widget=True)],
         outputs=[wout("STRING", "STRING")], widgets=["", "", "\n"])
link(10, 0, 77, "string_a", "STRING")
link(76, 0, 77, "string_b", "STRING")

# ----------------------------------------------------------------------------
# 5. 编码 / 采样 / 输出
# ----------------------------------------------------------------------------
add_node(78, "CLIPTextEncode", (3620, 90), (480, 260), "正向提示词（自动拼好的完整提示词，只读）",
         inputs=[inp("clip", "CLIP"), inp("text", "STRING", widget=True)],
         outputs=[wout("CONDITIONING", "CONDITIONING")], widgets=[""])
link(3 + len(LORAS), 1, 78, "clip", "CLIP")
link(77, 0, 78, "text", "STRING")

add_node(79, "ConditioningKrea2Rebalance", (3620, 390), (330, 170), "Krea2 条件平衡（balanced，官方推荐）",
         inputs=[inp("conditioning", "CONDITIONING")],
         outputs=[wout("CONDITIONING", "CONDITIONING")],
         widgets=["balanced", "1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 2.5, 5.0, 1.1, 4.0, 1.0", 1.0, True])
link(78, 0, 79, "conditioning", "CONDITIONING")

add_node(80, "ConditioningZeroOut", (3620, 590), (300, 60), "负向置零（CFG=1）",
         inputs=[inp("conditioning", "CONDITIONING")], outputs=[wout("CONDITIONING", "CONDITIONING")])
link(79, 0, 80, "conditioning", "CONDITIONING")

add_node(81, "easy int", (3620, 690), (250, 58), "宽度（表情 1024 / 动作 1216 / 多角度 832）",
         inputs=[inp("value", "INT", widget=True)], outputs=[wout("int", "INT")], widgets=[1024],
         extra={"color": "#232", "bgcolor": "#353"})
add_node(82, "easy int", (3620, 770), (250, 58), "高度（表情 1024 / 动作 832 / 多角度 1216）",
         inputs=[inp("value", "INT", widget=True)], outputs=[wout("int", "INT")], widgets=[1024],
         extra={"color": "#232", "bgcolor": "#353"})
add_node(83, "EmptyLatentImage", (3900, 690), (280, 106), "空 latent（宽×高）",
         inputs=[inp("width", "INT", widget=True), inp("height", "INT", widget=True)],
         outputs=[wout("LATENT", "LATENT")], widgets=[1024, 1024, 1])
link(81, 0, 83, "width", "INT")
link(82, 0, 83, "height", "INT")

add_node(84, "KSampler", (4220, 90), (330, 480),
         "采样：euler / simple / 8 步 / CFG 1（seed 固定=同一角色更稳，想随机改 fixed→randomize）",
         inputs=[inp("model", "MODEL"), inp("positive", "CONDITIONING"), inp("negative", "CONDITIONING"),
                 inp("latent_image", "LATENT")],
         outputs=[wout("LATENT", "LATENT")],
         widgets=[20251213, "fixed", 8, 1.0, "euler", "simple", 1.0])
link(3 + len(LORAS), 0, 84, "model", "MODEL")
link(79, 0, 84, "positive", "CONDITIONING")
link(80, 0, 84, "negative", "CONDITIONING")
link(83, 0, 84, "latent_image", "LATENT")

add_node(85, "VAEDecode", (4580, 90), (240, 60), "VAE 解码",
         inputs=[inp("samples", "LATENT"), inp("vae", "VAE")], outputs=[wout("IMAGE", "IMAGE")])
link(84, 0, 85, "samples", "LATENT")
link(3, 0, 85, "vae", "VAE")

add_node(86, "SaveImage", (4580, 190), (420, 520), "保存成图（输出到 output/图片/krea2/）",
         inputs=[inp("images", "IMAGE")], widgets=["图片/krea2/表情动作差分"])
link(85, 0, 86, "images", "IMAGE")

# ----------------------------------------------------------------------------
# 6. 连线：模型链
# ----------------------------------------------------------------------------
link(1, 0, 4, "model", "MODEL")
link(2, 0, 4, "clip", "CLIP")
for i in range(len(LORAS) - 1):
    link(4 + i, 0, 5 + i, "model", "MODEL")
    link(4 + i, 1, 5 + i, "clip", "CLIP")

NOTE = """# Krea2 版「一键 表情 / 动作 / 多视图」

原 Qwen-Image 2.1 工作流把出图引擎换成了 **Krea2 Turbo**（`krea2_turbo_nvfp4` + Qwen3-VL 4B 文本编码器 + 6 个厚涂风格 LoRA）。

## 为什么不能照搬参考图
Qwen-Image-2.1 是图像编辑模型，能读 `<image1>/<image2>` 参考图；本地 Krea2 是文生图模型，实测它的 ref_latents 只会把参考图原样复刻（换提示词也改不动），所以改成：
**同一段「角色设定文字」+ 固定 seed 20251213 + 同一画风头** 来保持人物与画风一致；换角色只改 `角色设定 CHARACTER` 那一个框即可。

## 怎么用
1. 改 `角色设定 CHARACTER`（人物外观 + 服装 + 背景描述）；想换画风改 `画风头 STYLE`；LoRA 链不想要就 Ctrl+B 逐个别掉。
2. 改 `总编号`（1–6）：

| 总编号 | 出图 | 张数 | 说明 |
|:-:|---|:-:|---|
| 1 | 表情差分 · 动漫风（4 列×2 行 8 格） | 1 | 平静/微笑/大笑/害羞/惊讶/生气/闭眼笑/侧头 |
| 2 | 表情差分 · 写实风（4 列×2 行 8 格） | 1 | 靠眉形/眼睑/嘴角/下颌拉开 8 档情绪 |
| 3 | 动作差分（左右两格全身） | 12 选 1 | 用 `动作编号 1–12` 选第几条（原来一次 12 张，现在一次 1 张，选编号或跑脚本批量） |
| 4 | 多角度（12 种机位） | 12 选 1 | 用 `视角编号 1–12` 选（面部特写/正视图/侧视/后视/俯视/侧脸轮廓/45°/半身/背面…） |
| 5 | 自定义 | 1 | 用 `自定义提示词` 那个框随便写 |
| 6 | 三视图设定图（正/侧/背并列） | 1 | 想先立角色设定时用 |

3. 尺寸默认 1024×1024（表情差分 / 三视图）。**动作差分**全身两格建议改成 `宽度 1216 / 高度 832`；**多角度**建议 `宽度 832 / 高度 1216`（竖图，全身像更完整）；改 `宽度/高度` 两个数字即可。
4. 运行，成图存到 `output/图片/krea2/表情动作差分_xxxxx_.png`。

## 关于一致性
- seed 默认 **fixed = 20251213**：同 seed + 同角色设定 → 各模式人物/服装/画风高度一致。
- 如果某张人物跑偏（发色、衣服变了）：先固定 seed 跑两次对比；还可以把 `角色设定` 写得更具体（发长、发饰、衣领款式、颜色）或把 seed 换一个固定值。
- 表情差分里如果某格情绪不明显：把那格的词写得更具体（如「大笑」→「张嘴大笑、眼睛弯成月牙」），一次只改一处。
"""

add_node(90, "Note", (40, 470), (560, 1220), "📖 说明（双击展开）", widgets=[NOTE])

# ----------------------------------------------------------------------------
# 7. 分组
# ----------------------------------------------------------------------------
groups = [
    {"id": 1, "title": "① Krea2 模型 + 6 风格 LoRA（不想要 LoRA 可 Ctrl+B 旁路）", "bounding": [20, 20, 780, 820],
     "color": "#b58b2a", "font_size": 24, "flags": {}},
    {"id": 2, "title": "② 画风头 / 角色设定 / 固定任务提示词", "bounding": [830, 20, 480, 1330],
     "color": "#3f789e", "font_size": 24, "flags": {}},
    {"id": 3, "title": "③ 动作差分 12 条（动作编号选 1 条）", "bounding": [1310, 20, 1360, 640],
     "color": "#8A8", "font_size": 24, "flags": {}},
    {"id": 4, "title": "④ 多角度 12 个（视角编号选 1 个）", "bounding": [1310, 690, 1360, 600],
     "color": "#8A8", "font_size": 24, "flags": {}},
    {"id": 5, "title": "⑤ 编号开关（改这里）", "bounding": [2660, 20, 580, 1860],
     "color": "#a1309b", "font_size": 24, "flags": {}},
    {"id": 6, "title": "⑥ 提示词拼接 → 采样 → 输出", "bounding": [3260, 20, 1780, 900],
     "color": "#3f789e", "font_size": 24, "flags": {}},
]

for n in nodes:
    for i, o in enumerate(n.get("outputs", [])):
        o.setdefault("slot_index", i)
        if o.get("links") is None:
            o["links"] = []

wf = {
    "id": "krea2-pack-0001",
    "revision": 0,
    "last_node_id": max(n["id"] for n in nodes),
    "last_link_id": len(links),
    "nodes": nodes,
    "links": links,
    "groups": groups,
    "config": {},
    "extra": {"ds": {"scale": 0.55, "offset": [0, 0]}},
    "version": 0.4,
}

# 自检
for l in links:
    lid, src, so, dst, do, typ = l
    assert src in byid and dst in byid, f"bad link {l}"
    assert 0 <= so < len(byid[src]["outputs"]), f"bad src slot {l}"
    assert 0 <= do < len(byid[dst]["inputs"]), f"bad dst slot {l}"
    assert byid[dst]["inputs"][do]["link"] == lid, f"dst input not linked {l}"
    assert lid in byid[src]["outputs"][so]["links"], f"src output missing link {l}"

outp = os.path.join(HERE, OUT_NAME)
json.dump(wf, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("written", outp, "nodes", len(nodes), "links", len(links))
os.makedirs(WF_DIR, exist_ok=True)
dst = os.path.join(WF_DIR, OUT_NAME)
json.dump(wf, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("copied to", dst)
