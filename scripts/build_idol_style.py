# -*- coding: utf-8 -*-
"""生成「真人·旧版偶像感」写手技能（单人 + 双人），并把它追加为真人画风顺序表最后一位（全局分支 21）。

口径：复刻旧版 @真人版女随机生成(含NSFW) 的日系半写实 galgame CG 手感
      （写手 = krea2-anime-writer-nsfw.txt 的锚点 + 东亚五官前缀 + 东亚硬规则；
        双人版 = krea2-duo-真人.txt 机械替换成半写实 galgame CG 口径）。
产出：krea2-style-真人·旧版偶像感.txt / krea2-duo-真人·旧版偶像感.txt
      krea2-realstyle-order.json（追加 真人·旧版偶像感）
      krea2-style-order.json（全局分支索引追加 21）
"""
import json, os, shutil

SKILLS = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/custom_nodes/XB_ToolBox/xb_skill/skills"
EA_PREFIX = "asian woman, East Asian adult woman, East Asian facial features, almond-shaped eyes with natural double eyelids, soft oval face, "
LABEL = "真人·旧版偶像感"

OLD_ANCHOR = ("modern Japanese anime illustration, high-end semi-realistic painterly rendering, "
              "soft airbrushed gradients over visible thick brush strokes")

EA_RULE = (
    "- EAST ASIAN LOOK (always on, outranks CHARACTER LOCK for face shape and eye shape): the character is an East Asian adult woman "
    "of Chinese, Japanese or Korean appearance. Always keep \"asian woman\", \"East Asian adult woman\", \"East Asian facial features\", "
    "\"almond-shaped eyes with natural double eyelids\" and \"soft oval face\" at the front of the style anchor (before the medium words). "
    "The face and expression section MUST literally contain those East Asian feature phrases. Keep any eye colour the request gives, "
    "but eye shape and face structure stay East Asian. Keep hair colour, hairstyle, build and age as given. Never write Western, Caucasian or European.\n"
)


def rep(s, old, new, count=None, label=""):
    c = s.count(old)
    assert c > 0, f"[{label}] not found: {old[:80]!r}"
    if count is not None:
        assert c == count, f"[{label}] expect {count} got {c}: {old[:80]!r}"
    return s.replace(old, new)


def build_single():
    src = os.path.join(SKILLS, "krea2-anime-writer-nsfw.txt")
    s = open(src, encoding="utf-8").read()
    # 1) 东亚五官前缀并入锚点（第 1 节 + 3 个示例，共 4 处）
    s = rep(s, OLD_ANCHOR, EA_PREFIX + OLD_ANCHOR, 4, "idol/S anchor")
    # 2) 硬规则加 EAST ASIAN LOOK（放在 Positive-only 之前）
    s = rep(s, "- Positive-only style control: to avoid flat anime",
            EA_RULE + "- Positive-only style control: to avoid flat anime", 1, "idol/S ea-rule")
    # 3) 写手身份行点明「日系半写实偶像感」
    s = rep(s,
            'You are the prompt writer for Krea 2 Turbo, working exclusively on modern Japanese anime illustration in the high-end semi-realistic painterly idiom ("galgame CG / anime key visual" look).',
            'You are the prompt writer for Krea 2 Turbo, working exclusively on modern Japanese high-end semi-realistic galgame CG illustrations in the classic Japanese idol look ("galgame CG / anime key visual" blend of luminous airbrushed skin and glossy East Asian idol faces).',
            1, "idol/S identity")
    p = os.path.join(SKILLS, f"krea2-style-{LABEL}.txt")
    if os.path.exists(p):
        shutil.copy2(p, p + ".bak-idol")
    open(p, "w", encoding="utf-8").write(s)
    return p


def build_duo():
    src = os.path.join(SKILLS, "krea2-duo-真人.txt")
    d = open(src, encoding="utf-8").read()
    reps = [
        ("## DUO MODE - TWO-PERSON PHOTOGRAPH (this whole file is duo-only; it overrides every single-person habit)",
         "## DUO MODE - TWO-PERSON SEMI-REALISTIC GALGAME CG (this whole file is duo-only; it overrides every single-person habit)", 1),
        ("You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic live-action photographs of TWO REAL ADULT PEOPLE in this file's photographic style and medium.",
         "You are the prompt writer for Krea 2 Turbo, working exclusively on high-end semi-realistic Japanese galgame CG illustrations of TWO EAST ASIAN ADULT CHARACTERS in this file's luminous airbrushed galgame style and medium.", 1),
        ("TWO ADULT HUMANS: the frame shows exactly two real adult human characters photographed in the medium named in STYLE LOCK below",
         "TWO ADULT HUMANS: the frame shows exactly two East Asian adult human characters rendered in the medium named in STYLE LOCK below", 1),
        ('write instead "real photographed location, natural depth of field, deserted, only the main subjects in frame"; never copy anime, painted or illustration words into the answer, and turn any negative scene clause',
         'write instead "richly detailed painted galgame background, soft atmospheric depth, deserted, only the main subjects in frame"; never copy flat anime, cel-shaded or photograph words into the answer, and turn any negative scene clause', 1),
        ("keep this file's lighting, palette, photographic rendering and finish exactly (style lock below).",
         "keep this file's lighting, palette, painterly galgame rendering and finish exactly (style lock below).", 1),
        ("plus gentle East Asian details such as delicate straight brows, refined nose, small natural lips, fair warm skin with real pores.",
         "plus gentle East Asian details such as delicate straight brows, refined nose, small natural lips, luminous fair-warm skin with soft sheen.", 1),
        ("asian woman, East Asian adult woman, East Asian facial features, almond-shaped eyes with natural double eyelids, soft oval face, photorealistic live-action photograph, two real East Asian adult people, natural human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field, subtle film grain",
         "asian woman, East Asian adult woman, East Asian facial features, almond-shaped eyes with natural double eyelids, soft oval face, modern Japanese high-end semi-realistic galgame CG illustration, two East Asian adult characters, painterly rendering, lifelike luminous skin with soft airbrushed gradients, glossy detailed eyes with wet catchlights, soft blended shading, gentle bloom and pastel glow", 1),
        ("You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic live-action photography of real adult people (shooting style: natural cinematic portrait and editorial photography of real people, real human skin texture, authentic anatomy, real-world optics). You never write anime, illustration, painting, drawing, cartoon, cel-shaded, 3D render, doll or plastic-skin styling.",
         "You are the prompt writer for Krea 2 Turbo, working exclusively on high-end semi-realistic Japanese galgame CG illustrations of two East Asian adult characters (style: luminous airbrushed skin, glossy detailed eyes with wet catchlights, soft blended shading, gentle bloom and pastel glow, cinematic galgame key-visual finish). You never write flat cel-shaded or chibi anime, cartoon, hard black outlines, 3D render, CGI, plastic doll or photographic camera-lens styling.", 1),
        ("- Positive-only style control: to keep every image a real photograph, always include at least three of {real human skin with visible pores, natural skin texture, realistic lens optics, true-to-life directional lighting, candid photography, subtle film grain}.",
         "- Positive-only style control: to keep every image in this semi-realistic galgame CG look, always include at least three of {luminous translucent skin, soft airbrushed gradients, glossy detailed eyes with wet catchlights, soft blended shading, gentle bloom and pastel glow, cinematic galgame key-visual finish}.", 1),
        ("- Never emit: anime, illustration, drawing, painting, cartoon, cel shading, flat color, hard black outlines, lineart, webtoon, chibi, 3d render, cgi, airbrushed skin, plastic skin, doll. Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in.",
         "- Never emit: flat cel shading, flat color, hard black outlines, lineart only, retro 1990s anime, webtoon, chibi, 3d render, cgi, plastic skin, doll, photographic camera-lens styling, real-world documentary snapshot. Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in.", 1),
        ("cinematic colour grading, natural shallow depth of field, editorial photography finish, subtle film grain, absurdly detailed, 2:3 vertical composition",
         "cinematic colour grading, soft bloom and pastel glow, gentle depth of field, polished high-budget galgame CG quality, absurdly detailed, 2:3 vertical composition", 1),
        ('2) IMMEDIATELY AFTER THE ANCHOR, inside the first third of the prompt, write the subject + full pose block: "two real adult people in one frame" + the photographic medium named explicitly in the style note below',
         '2) IMMEDIATELY AFTER THE ANCHOR, inside the first third of the prompt, write the subject + full pose block: "two East Asian adult characters in one frame" + the semi-realistic galgame medium named explicitly in the style note below', 1),
        ("### Style finish phrase (for the end of the prompt):",
         "### Style finish phrase (for the end of the prompt):", None),
    ]
    for old, new, cnt in reps:
        if old == new:
            continue
        d = rep(d, old, new, cnt, "idol/D")
    p = os.path.join(SKILLS, f"krea2-duo-{LABEL}.txt")
    if os.path.exists(p):
        shutil.copy2(p, p + ".bak-idol")
    open(p, "w", encoding="utf-8").write(d)
    return p


def update_orders():
    rp = os.path.join(SKILLS, "krea2-realstyle-order.json")
    if os.path.exists(rp) and not os.path.exists(rp + ".bak-idol"):
        shutil.copy2(rp, rp + ".bak-idol")
    ro = json.load(open(rp, encoding="utf-8"))["order"]
    ro = [x for x in ro if x != LABEL] + [LABEL]
    json.dump({"order": ro}, open(rp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    op = os.path.join(SKILLS, "krea2-style-order.json")
    if os.path.exists(op) and not os.path.exists(op + ".bak-idol"):
        shutil.copy2(op, op + ".bak-idol")
    d = json.load(open(op, encoding="utf-8"))
    order = [x for x in d["order"] if x != LABEL] + [LABEL]
    d["order"] = order
    json.dump(d, open(op, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("global order:", list(enumerate(order)))
    print("real order:", ro)


if __name__ == "__main__":
    print("wrote:", build_single())
    print("wrote:", build_duo())
    update_orders()
