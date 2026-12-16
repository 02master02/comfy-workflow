# -*- coding: utf-8 -*-
"""
批量生成「角色表情种类」一套（三框精细版：左眼 / 右眼 / 嘴巴）。
默认 seed 20251213，原图 _expr_src.png (1168x1704)。

用法:
  python make_expr_pack.py                 # 跑全部
  python make_expr_pack.py --only tongue   # 只跑名字含 tongue 的
  python make_expr_pack.py --list          # 只列出清单
  python make_expr_pack.py --denoise 0.62  # 统一覆盖 denoise（调试用）
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WF3 = os.path.join(HERE, "Krea2-表情重绘（框选眼+嘴 三框精细版）.json")
PROMPT_DIR = os.path.join(HERE, "prompts")

# 三框坐标（原图像素 x,y,w,h）——顺序固定：左眼 → 右眼 → 嘴巴
EYE_L = "458,476,118,76"
EYE_R = "635,412,112,84"
MOUTH_N = "580,590,105,52"      # 闭口/小嘴
MOUTH_B = "566,585,116,83"      # 张嘴/吐舌（y 585 起：避开嘴角上方的脸颊高光区，向下留空间给舌头，避开两侧手指）

PREFIX = ("modern Japanese anime illustration, high-end semi-realistic painterly rendering, "
          "soft airbrushed gradients over visible thick brush strokes, close-up of her face, ")
SUFFIX = ("identical aqua-teal iris colour and identical iris pattern, identical eyelash count, "
          "identical skin tone, identical light direction from the lower left, same head angle and "
          "face orientation, bangs and loose hair strands keep their exact shape and colour, "
          "clean matte skin, no extra glossy highlights on skin or hair")

# name, 中文名, 分类, 提示词(或 '@文件名' 复用 prompts/ 下已有), mouth box, denoise
DEFS = [
    # ---- 笑 / 开心 ----
    ("gentle_smile", "温柔微笑", "笑/开心", "@box_tight_gentle_smile.txt", MOUTH_N, 0.60),
    ("sly_smirk", "眯眼坏笑", "笑/开心", "@box_v2_sly.txt", MOUTH_N, 0.62),
    ("big_laugh", "张嘴大笑", "笑/开心",
     "a bright joyful open-mouthed laugh, lips parted wide in a happy grin showing her upper teeth and the tip of her tongue, "
     "cheeks lifted, both eyes squeezed shut into deep happy crescent arcs with long lashes fanning out, eyebrows lifted cheerfully",
     MOUTH_B, 0.64),
    ("wink_smile", "俏皮眨眼", "笑/开心",
     "a playful wink, her right eye (on the viewer's right) closed in a curved smiling wink with thick lashes, "
     "her left eye wide open and sparkling with a bright aqua-teal iris gazing at the viewer, a small playful open-mouthed smile showing a hint of teeth",
     MOUTH_B, 0.62),

    # ---- 惊讶 ----
    ("shock_gasp", "惊讶张嘴", "惊讶", "@box_tight_shock_gasp.txt", MOUTH_N, 0.62),

    # ---- 生气 / 不悦 ----
    ("angry_glare", "生气瞪眼", "生气/不悦",
     "an angry annoyed glare, eyebrows sharply drawn down and knitted together, eyes narrowed and glaring straight at the viewer, "
     "a tight grumpy closed mouth with corners pulled down and lips pressed firmly together",
     MOUTH_N, 0.62),
    ("pout_glance", "嘟嘴撇眼", "生气/不悦", "@box_tight_pout_glance.txt", MOUTH_N, 0.60),

    # ---- 委屈 / 伤心 ----
    ("teary_pout", "委屈欲哭", "委屈/伤心",
     "a hurt about-to-cry expression, both eyes brimming with big shimmering tears welling up along the lower lids, a glassy watery gaze, "
     "inner eyebrows raised and pinched in distress, a small trembling downturned mouth with her lower lip pushed up in a pout",
     MOUTH_N, 0.62),

    # ---- 冷淡 / 无表情 ----
    ("half_lid", "半阖眼慵懒", "冷淡/无表情", "@box_tight_half_lid.txt", MOUTH_N, 0.62),
    ("deadpan", "冷脸无表情", "冷淡/无表情",
     "a cool deadpan expression, eyelids relaxed and half-lowered over calm dull eyes staring blankly at the viewer, "
     "eyebrows flat and neutral, mouth closed in a small flat straight line with no smile",
     MOUTH_N, 0.58),

    # ---- 舌头系 ----
    ("tongue_playful", "俏皮吐舌", "舌头系",
     "a playful cheeky expression, both eyes shut into happy crescent arcs, her mouth wide open in a cheerful laugh with a pink tongue sticking out playfully, "
     "the tongue hanging out over her lower lip",
     MOUTH_B, 0.66),
    ("tongue_sly", "坏笑吐舌", "舌头系",
     "a mischievous teasing expression, her mouth open in a lopsided smirk with a pink tongue sticking out sideways, "
     "the tongue protruding clearly beyond the corner of her lips and curling upward at the tip, both eyes half-lidded with a sly sideways glance",
     MOUTH_B, 0.66),
    ("tongue_lick", "舔嘴唇", "舌头系",
     "a teasing flirtatious expression, mouth slightly open, the tip of her pink tongue licking the center of her upper lip, "
     "eyes half-lidded looking at the viewer",
     MOUTH_B, 0.62),
    ("tongue_wink", "眨眼吐舌", "舌头系",
     "a cheeky playful expression, her right eye (on the viewer's right) closed in a wink, her left eye open and sparkling, "
     "mouth open with a pink tongue sticking out playfully",
     MOUTH_B, 0.62),
    ("tongue_daze", "失神吐舌", "舌头系",
     "sleepy dazed half-lidded eyes with the upper lids drooping low over the top of the irises, unfocused blank stare, "
     "mouth hanging slackly open with a pink tongue lolling all the way out over her lower lip",
     MOUTH_B, 0.64),
]


# ===== 表情包 B：对应角色卡/聊天 UI 里的表情选项（平静/垂眼羞怯/挑衅/微张唇/含泪/喘息/翻眼/咬唇/媚眼/忍耐/湿润唇/露齿笑/龇牙）=====
# 说明：潮红/满脸红晕需改脸颊皮肤（在眼/嘴框外）→ 做不了；咬唇试 3 次仍只出普通微笑/高光斑 → 未收录；浅笑/半阖眼/失神/舔唇 已在 A 包
DEFS_B = [
    ("calm", "平静", "基础",
     "a calm neutral expression, eyes relaxed and softly open gazing straight at the viewer, eyebrows level and at ease, "
     "lips closed and resting in a soft straight line with no smile",
     MOUTH_N, 0.58),
    ("bashful", "垂眼羞怯", "羞怯/视线",
     "a shy bashful expression, her irises lowered toward the bottom of her eyes looking down, upper eyelids half closed demurely with thick lashes, "
     "a small timid closed-mouth smile with lips pressed shyly together",
     MOUTH_N, 0.64),
    ("provoke", "挑衅", "强势/挑衅",
     "a provocative challenging look, both eyes half-lidded and narrowed staring down at the viewer with a cool confident gaze, "
     "one eyebrow slightly raised, mouth curled into a lopsided taunting smirk with one corner raised high showing a hint of canine tooth",
     MOUTH_N, 0.64),
    ("lips_parted", "微张唇", "唇部",
     "a soft subtle expression, lips softly parted with a small gap between them showing a hint of teeth, "
     "relaxed half-lidded eyes with a calm gentle gaze toward the viewer",
     MOUTH_N, 0.60),
    ("tearful", "含泪", "委屈/伤心",
     "a deeply moved tearful expression, both eyes brimming with shimmering tears about to spill over, big glossy wet eyes, "
     "inner eyebrows raised in emotion, lips pressed together and slightly trembling in a tiny quivering pout",
     MOUTH_N, 0.64),
    ("panting", "喘息", "气息",
     "a slightly breathless expression, lips parted in a small open pant with a hint of pink tongue tip and teeth visible, "
     "hazy half-lidded eyes gazing at the viewer, eyebrows slightly knitted",
     MOUTH_N, 0.62),
    ("eye_roll", "翻眼", "夸张",
     "both eyes rolled up toward the top of her head showing only the whites of her eyes, the irises completely hidden under the upper lids, "
     "eyelids pulled low, mouth hanging slightly open in a small gasp",
     MOUTH_N, 0.80),
    ("flirty", "媚眼", "眼神",
     "a sultry coquettish look, both eyes half-lidded with heavy drooping upper lids and a warm teasing gaze at the viewer through her lashes, "
     "lips puckered in a soft pout with one corner curved up in a knowing smile",
     MOUTH_N, 0.62),
    ("endure", "忍耐", "忍耐/闭眼",
     "an expression of holding back, both eyes squeezed tightly shut with lashes pressed together and eyebrows knitted, "
     "mouth pressed into a tight thin line with lips clamped firmly together, a faint tense furrow",
     MOUTH_N, 0.64),
    ("glossy_lips", "湿润唇", "唇部",
     "a soft alluring look, lips slightly parted and coated in a glossy wet shine with bright specular highlights on the lower lip, "
     "dewy moist lip texture, eyes half-lidded with a warm gaze at the viewer",
     MOUTH_N, 0.62),
    ("toothy_smile", "露齿笑", "笑/开心",
     "a big bright toothy smile, mouth open in a wide grin showing a full row of upper teeth, "
     "both eyes curved into happy smiling crescents with raised cheeks",
     MOUTH_B, 0.64),
    ("bared_teeth", "龇牙", "强势/挑衅",
     "an angry snarl with her lips pulled back baring her clenched teeth, both upper and lower teeth visible in a grimace, "
     "eyebrows sharply drawn down and knitted together, eyes glaring fiercely at the viewer",
     MOUTH_N, 0.62),
]


def build_prompt(text):
    if text.startswith("@"):
        raw = open(os.path.join(PROMPT_DIR, text[1:]), encoding="utf-8").read().strip()
        return raw
    return PREFIX + text + ", " + SUFFIX


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    ap.add_argument("--pack", default="a", choices=["a", "b", "all"], help="a=初版15种, b=UI选项补充包, all=全部")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--denoise", type=float, default=None)
    ap.add_argument("--seed", type=int, default=20251213)
    ap.add_argument("--skip-done", action="store_true")
    a = ap.parse_args()

    base = DEFS if a.pack == "a" else DEFS_B if a.pack == "b" else DEFS + DEFS_B
    sel = [d for d in base if (not a.only or a.only in d[0] or (a.pack != "b" and a.only in d[2]))]
    if a.list:
        for n, cn, cat, _, _, dn in sel:
            print(f"{cat}\t{cn}\t{n}\tdenoise={dn}")
        return

    os.makedirs(os.path.join(PROMPT_DIR, "pack"), exist_ok=True)
    for name, cn, cat, ptxt, mbox, dn in sel:
        out_img = os.path.join(HERE, "out", "box", f"pack_{name}_成图.png")
        if a.skip_done and os.path.exists(out_img):
            print(f"SKIP  {name}")
            continue
        prompt = build_prompt(ptxt)
        pf = os.path.join(PROMPT_DIR, "pack", f"pack_{name}.txt")
        with open(pf, "w", encoding="utf-8") as f:
            f.write(prompt)
        boxes = f"{EYE_L};{EYE_R};{mbox}"
        cmd = [sys.executable, os.path.join(HERE, "run_box_test.py"),
               "--wf", WF3, "--name", f"pack_{name}", "--boxes", boxes,
               "--prompt-file", pf, "--denoise", str(a.denoise if a.denoise is not None else dn),
               "--seed", str(a.seed)]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        try:
            info = json.loads((r.stdout or "").strip())
            ok = info.get("status") == "success" and not info.get("errors")
            print(f"{'OK ' if ok else 'ERR'} {name:15s} {cn}  {info.get('wall_s')}s  errors={info.get('errors')}")
        except Exception:
            print(f"ERR {name:15s} {cn}  rc={r.returncode}  {(r.stdout or r.stderr or '')[-500:]}")


if __name__ == "__main__":
    main()
