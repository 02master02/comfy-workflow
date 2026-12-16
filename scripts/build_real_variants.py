# -*- coding: utf-8 -*-
"""生成 5 个「真人画风」变体的写手技能（单人 + 双人），并维护真人画风顺序表。

基础：krea2-style-真人.txt（单人）/ krea2-duo-真人.txt（双人）
产出：krea2-style-真人·<风格>.txt / krea2-duo-真人·<风格>.txt
      krea2-realstyle-order.json（真人画风图鉴下拉/分支顺序）
      krea2-style-order.json（全局分支索引表，真人系追加在末尾 15..19）
"""
import json, os, shutil, sys

SKILLS = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/custom_nodes/XB_ToolBox/xb_skill/skills"
SRC_S = os.path.join(SKILLS, "krea2-style-真人.txt")
SRC_D = os.path.join(SKILLS, "krea2-duo-真人.txt")

EA_PREFIX = "asian woman, East Asian adult woman, East Asian facial features, almond-shaped eyes with natural double eyelids, soft oval face, "
S_ANCHOR = EA_PREFIX + "photorealistic live-action photograph, real adult woman, natural human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field, subtle film grain"
D_ANCHOR = EA_PREFIX + "photorealistic live-action photograph, two real East Asian adult people, natural human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field, subtle film grain"
S_MEDIUM = "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic live-action photography of real adult women (shooting style: natural cinematic portrait and editorial photography of real people, real human skin texture, authentic anatomy, real-world optics). You never write anime, illustration, painting, drawing, cartoon, cel-shaded, 3D render, doll or plastic-skin styling."
D_HEAD = "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic live-action photographs of TWO REAL ADULT PEOPLE in this file's photographic style and medium."
D_MEDIUM = "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic live-action photography of real adult people (shooting style: natural cinematic portrait and editorial photography of real people, real human skin texture, authentic anatomy, real-world optics). You never write anime, illustration, painting, drawing, cartoon, cel-shaded, 3D render, doll or plastic-skin styling."
POSITIVE = "- Positive-only style control: to keep every image a real photograph, always include at least three of {real human skin with visible pores, natural skin texture, realistic lens optics, true-to-life directional lighting, candid photography, subtle film grain}."
NEVER = "- Never emit: anime, illustration, drawing, painting, cartoon, cel shading, flat color, hard black outlines, lineart, webtoon, chibi, 3d render, cgi, airbrushed skin, plastic skin, doll. Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in."
D_FINISH = "cinematic colour grading, natural shallow depth of field, editorial photography finish, subtle film grain, absurdly detailed, 2:3 vertical composition"

STYLES = [
    {
        "label": "真人·时尚杂志",
        "short": "时尚杂志",
        "lora": "krea2-editorial-magazine-fashion.safetensors",
        "strength": 0.9,
        "anchor_s": "editorialfashion, photorealistic editorial fashion photograph for a high-end magazine cover, real adult woman, couture wardrobe styling, beauty-dish studio lighting, seamless colour-block studio backdrop, crisp magazine-grade focus, real human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field, subtle film grain",
        "anchor_d": "editorialfashion, photorealistic editorial fashion photograph for a high-end magazine cover, two real adult people, couture wardrobe styling, beauty-dish studio lighting, seamless colour-block studio backdrop, crisp magazine-grade focus, real human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field, subtle film grain",
        "medium_s": "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic editorial fashion photography for high-end magazine covers (real adult women, couture styling, studio fashion sets, beauty-dish lighting, real human skin texture, authentic anatomy, magazine-grade optics). You never write anime, illustration, drawing, painting, cartoon, cel-shaded, 3D render, doll or plastic-skin styling.",
        "head_d": "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic editorial fashion photographs of TWO REAL ADULT PEOPLE in this file's magazine-cover style and medium.",
        "positive": "- Positive-only style control: to keep every image a real editorial fashion photograph, always include at least three of {editorialfashion, magazine cover styling, couture wardrobe, beauty-dish studio lighting, colour-block studio backdrop, real human skin with visible pores, realistic lens optics, subtle film grain}.",
        "never": "- Never emit: anime, illustration, drawing, painting, cartoon, cel shading, flat color, hard black outlines, lineart, webtoon, chibi, 3d render, cgi, airbrushed plastic skin, doll, candid snapshot, blurry casual selfie, cluttered messy room. Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in.",
        "finish_tail": "soft magazine-gloss lighting, clean colour-block backdrop, crisp editorial finish, subtle film grain",
        "finish_d": "editorialfashion, crisp magazine colour grading, clean colour-block studio backdrop, beauty-dish studio lighting, subtle film grain, absurdly detailed, 2:3 vertical composition",
    },
    {
        "label": "真人·复古胶片",
        "short": "复古胶片",
        "lora": "krea2-lightbox-kodak-portra-400.safetensors",
        "strength": 0.9,
        "anchor_s": "dispcam style, photorealistic 35mm film photograph on Kodak Portra 400, real adult woman, warm natural daylight, soft film halation, fine organic film grain, gentle pastel colour palette, real human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field",
        "anchor_d": "dispcam style, photorealistic 35mm film photograph on Kodak Portra 400, two real adult people, warm natural daylight, soft film halation, fine organic film grain, gentle pastel colour palette, real human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field",
        "medium_s": "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic 35mm film photography in the Kodak Portra 400 look (real adult women, warm natural daylight, soft film halation, fine organic film grain, gentle pastel palette, real human skin texture, authentic anatomy, analog optics). You never write anime, illustration, drawing, painting, cartoon, cel-shaded, 3D render, doll or plastic-skin styling.",
        "head_d": "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic Kodak Portra 400 film photographs of TWO REAL ADULT PEOPLE in this file's analog film style and medium.",
        "positive": "- Positive-only style control: to keep every image a real analog film photograph, always include at least three of {dispcam style, Kodak Portra 400 colour palette, warm natural daylight, soft film halation, fine organic film grain, real human skin with visible pores, realistic lens optics, candid snapshot mood}.",
        "never": "- Never emit: anime, illustration, drawing, painting, cartoon, cel shading, flat color, hard black outlines, lineart, webtoon, chibi, 3d render, cgi, airbrushed plastic skin, doll, clinical digital HDR, oversharpened studio strobe. Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in.",
        "finish_tail": "natural shallow depth of field, warm Kodak Portra 400 colour, soft film halation, fine organic film grain",
        "finish_d": "dispcam style, Kodak Portra 400 colour grading, warm pastel tones, soft film halation, fine organic film grain, absurdly detailed, 2:3 vertical composition",
    },
    {
        "label": "真人·暗黑电影",
        "short": "暗黑电影",
        "lora": "krea2-dark-fantasy-film.safetensors",
        "strength": 0.8,
        "anchor_s": "photorealistic cinematic still from a dark fantasy film, real adult woman, moody chiaroscuro lighting, deep obsidian shadows, drifting embers and smoke haze, desaturated palette with antique gold and blood-red accents, anamorphic film look, fine film grain, real human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field",
        "anchor_d": "photorealistic cinematic still from a dark fantasy film, two real adult people, moody chiaroscuro lighting, deep obsidian shadows, drifting embers and smoke haze, desaturated palette with antique gold and blood-red accents, anamorphic film look, fine film grain, real human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field",
        "medium_s": "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic cinematic film stills for a dark fantasy movie (real adult women, moody chiaroscuro lighting, deep obsidian shadows, drifting embers and smoke haze, antique gold and blood-red accents, anamorphic optics, fine film grain). You never write anime, illustration, drawing, painting, cartoon, cel-shaded, 3D render, doll or plastic-skin styling.",
        "head_d": "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic dark fantasy film stills of TWO REAL ADULT PEOPLE in this file's cinematic film style and medium.",
        "positive": "- Positive-only style control: to keep every image a real cinematic dark-fantasy film still, always include at least three of {cinematic dark fantasy film still, moody chiaroscuro lighting, deep obsidian shadows, drifting embers and smoke haze, antique gold and blood-red accents, real human skin with visible pores, anamorphic film optics, fine film grain}.",
        "never": "- Never emit: anime, illustration, drawing, painting, cartoon, cel shading, flat color, hard black outlines, lineart, webtoon, chibi, 3d render, cgi, airbrushed plastic skin, doll, bright pastel palette, flat sitcom studio lighting, cheap cosplay snapshot. Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in.",
        "finish_tail": "natural shallow depth of field, deep obsidian shadows, ember glow against cool smoke haze, fine film grain",
        "finish_d": "dark fantasy film colour grading, deep obsidian shadows, ember glow against cool smoke haze, anamorphic cinema finish, fine film grain, absurdly detailed, 2:3 vertical composition",
    },
    {
        "label": "真人·奇幻写实",
        "short": "奇幻写实",
        "lora": "krea2-fantasy-realism.safetensors",
        "strength": 0.85,
        "anchor_s": "FantasyRealism, photorealistic fantasy realism photograph, real adult woman, mythic cinematic atmosphere, intricate ornate jewellery and embroidered details, ethereal volumetric light, rich jewel-toned palette, real human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field, subtle film grain",
        "anchor_d": "FantasyRealism, photorealistic fantasy realism photograph, two real adult people, mythic cinematic atmosphere, intricate ornate jewellery and embroidered details, ethereal volumetric light, rich jewel-toned palette, real human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field, subtle film grain",
        "medium_s": "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic fantasy-realism photography (real adult women, mythic cinematic atmosphere, ornate embroidered and jewelled details, ethereal volumetric light, rich jewel-toned palette, real human skin texture, authentic anatomy, cinematic optics). You never write anime, illustration, drawing, painting, cartoon, cel-shaded, 3D render, doll or plastic-skin styling.",
        "head_d": "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic fantasy-realism photographs of TWO REAL ADULT PEOPLE in this file's mythic film style and medium.",
        "positive": "- Positive-only style control: to keep every image a real fantasy-realism photograph, always include at least three of {FantasyRealism, mythic cinematic atmosphere, ethereal volumetric light, intricate ornate jewellery, embroidered details, rich jewel-toned palette, real human skin with visible pores, subtle film grain}.",
        "never": "- Never emit: anime, illustration, drawing, painting, cartoon, cel shading, flat color, hard black outlines, lineart, webtoon, chibi, 3d render, cgi, airbrushed plastic skin, doll, flat vector game icon, cheap fantasy costume snapshot. Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in.",
        "finish_tail": "natural shallow depth of field, ethereal volumetric light, rich jewel-toned palette, subtle film grain",
        "finish_d": "FantasyRealism, cinematic fantasy-realism colour grading, rich jewel-toned palette, ethereal volumetric light, subtle film grain, absurdly detailed, 2:3 vertical composition",
    },
    {
        "label": "真人·写实油画",
        "short": "写实油画",
        "lora": "krea2-grimm-realistic-painting.safetensors",
        "strength": 0.85,
        "anchor_s": "GrimmsPaint, realistic classical oil painting portrait of a real adult woman, fine-art oil on canvas, lifelike human proportions, visible expressive brushwork, canvas weave texture, warm glazed flesh tones, chiaroscuro modelling, rich muted earth palette, ornate classical details, museum-quality finish",
        "anchor_d": "GrimmsPaint, realistic classical oil painting of two real adult people, fine-art oil on canvas, lifelike human proportions, visible expressive brushwork, canvas weave texture, warm glazed flesh tones, chiaroscuro modelling, rich muted earth palette, ornate classical details, museum-quality finish",
        "medium_s": "You are the prompt writer for Krea 2 Turbo, working exclusively on realistic classical oil paintings of real adult women (fine-art portrait on canvas, lifelike human proportions, visible brushwork and canvas weave, glazed warm flesh tones, masterful classical draughtsmanship, chiaroscuro light). You never write anime, illustration, cartoon, cel-shaded, 3D render, glossy digital airbrush, plastic skin, photograph or camera-lens styling.",
        "head_d": "You are the prompt writer for Krea 2 Turbo, working exclusively on realistic classical oil paintings of TWO REAL ADULT PEOPLE in this file's painterly style and medium.",
        "positive": "- Positive-only style control: to keep every image a classical realistic oil painting, always include at least three of {GrimmsPaint, realistic oil on canvas portrait, visible brushwork, canvas weave texture, warm glazed flesh tones, chiaroscuro modelling, lifelike human anatomy, museum-quality classical finish}.",
        "never": "- Never emit: anime, manga, cartoon, cel shading, flat color, digital vector, 3d render, cgi, airbrushed plastic skin, doll, photograph, camera lens flare, photographic bokeh. Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in.",
        "finish_tail": "soft atmospheric depth, visible canvas weave, warm glazed flesh tones, timeless museum-portrait finish",
        "finish_d": "GrimmsPaint, rich classical oil colour harmony, visible canvas weave, warm glazed flesh tones, timeless museum-portrait finish, absurdly detailed, 2:3 vertical composition",
        "extra_s": [
            ('choose positive words that already imply the real-photo look (photographic, real skin texture, true-to-life lighting, natural lens rendering, candid real-person photography)',
             'choose positive words that already imply the classical oil-painting look (oil on canvas, realistic flesh tones, chiaroscuro modelling, visible brushwork, museum portrait finish)'),
            ('rim light, bloom, lens flare, bokeh', 'warm rim light, soft bloom, atmospheric glow'),
            ('describe the same location as a real photographed environment (real surfaces, natural depth of field, real light)',
             'describe the same location as a painted environment (realistically depicted surfaces, atmospheric depth, natural light)'),
            ('PHOTO OVERRIDE FOR SCENE / STYLE BOILERPLATE', 'MEDIUM OVERRIDE FOR SCENE / STYLE BOILERPLATE'),
            ('keep the photographic style anchor at the front', 'keep the painterly style anchor at the front'),
            ('anamorphic lens flare and rainbow light streaks across the frame', 'soft luminous glow and warm colour reflections across the frame'),
            ('high-key sunlit background with bokeh', 'bright sunlit background with soft painterly depth'),
            ('realistic photographic detail with soft shadows', 'realistic painted detail with soft shadows'),
            ('cinematic colour grading', 'rich classical oil colour harmony'),
        ],
        "extra_d": [
            ('## DUO MODE - TWO-PERSON PHOTOGRAPH', '## DUO MODE - TWO-PERSON REALISTIC OIL PAINTING'),
            ('photographed in the medium named in STYLE LOCK below', 'painted in the medium named in STYLE LOCK below'),
            ('photographic rendering and finish', 'painterly rendering and finish'),
            ('the photographic medium named explicitly in the style note below', 'the painted medium named explicitly in the style note below'),
        ],
    },
    {
        "label": "真人·国风",
        "short": "国风",
        "lora": None,          # 纯写手口径的真人国风写真（汉服/古风妆造 + 园林宫阙实景），不挂风格 LoRA
        "strength": 0.0,
        "anchor_s": "photorealistic live-action guofeng photograph, real adult woman in exquisite traditional Chinese hanfu styling (crossed-collar robe, wide embroidered sash, layered silk and gauze, elaborate classical hairpins, jade and pearl ornaments), classical Chinese garden or palace setting with painted pavilions, carved wooden corridors, misty water and warm paper lanterns, soft diffused silk-light atmosphere, real human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field, subtle film grain",
        "anchor_d": "photorealistic live-action guofeng photograph, two real adult East Asian people in exquisite traditional Chinese hanfu styling (crossed-collar robes, wide embroidered sashes, layered silk and gauze, elaborate classical hairpins, jade and pearl ornaments), classical Chinese garden or palace setting with painted pavilions, carved wooden corridors, misty water and warm paper lanterns, soft diffused silk-light atmosphere, real human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field, subtle film grain",
        "medium_s": "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic live-action guofeng (Chinese classical style) portrait photography of real adult women in exquisite traditional Chinese hanfu, classical Chinese gardens and painted pavilions, classical Chinese hair and makeup styling, real human skin texture, authentic anatomy, real-world optics. You never write anime, illustration, drawing, painting, cartoon, cel-shaded, 3D render, doll or plastic-skin styling.",
        "head_d": "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic live-action guofeng (Chinese classical style) photographs of TWO REAL ADULT PEOPLE in this file's classical Chinese hanfu style and medium.",
        "positive": "- Positive-only style control: to keep every image a real guofeng photograph, always include at least three of {photorealistic guofeng photography, traditional Chinese hanfu styling, classical Chinese garden or palace setting, silk and jade hair ornaments, classical Chinese ink-wash atmosphere, real human skin with visible pores, realistic lens optics, subtle film grain}.",
        "never": "- Never emit: anime, illustration, drawing, painting, cartoon, cel shading, flat color, hard black outlines, lineart, webtoon, chibi, 3d render, cgi, airbrushed plastic skin, doll, cheap cosplay snapshot, plain studio catalogue backdrop. Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in.",
        "finish_tail": "soft misty background depth, warm lantern glow against cool ink-wash ambience, classical Chinese colour harmony, subtle film grain",
        "finish_d": "photorealistic guofeng photography finish, classical Chinese garden ambience, warm lantern glow against soft mist, classical Chinese colour harmony, subtle film grain, absurdly detailed, 2:3 vertical composition",
    },
]

# duo 中「风格 medium 段」与单人不同的人称：把 real adult women → real adult people
def duo_medium(st):
    return st["medium_s"].replace("real adult women", "real adult people")


def rep(s, old, new, count=None, label=""):
    c = s.count(old)
    assert c > 0, f"[{label}] not found: {old[:70]!r}"
    if count is not None:
        assert c == count, f"[{label}] expect {count} got {c}: {old[:70]!r}"
    return s.replace(old, new)


def build():
    s0 = open(SRC_S, encoding="utf-8").read()
    d0 = open(SRC_D, encoding="utf-8").read()
    wrote = []
    for st in STYLES:
        lbl = st["label"]
        # ---------------- 单人 ----------------
        s = s0
        s = rep(s, S_MEDIUM, st["medium_s"], 1, lbl + "/S medium")
        s = rep(s, S_ANCHOR, EA_PREFIX + st["anchor_s"], 4, lbl + "/S anchor")
        s = rep(s, POSITIVE, st["positive"], 1 if "写实油画" not in lbl else 1, lbl + "/S positive")
        s = rep(s, NEVER, st["never"], 1, lbl + "/S never")
        s = rep(s, "natural shallow depth of field, editorial photography finish, subtle film grain", st["finish_tail"], None, lbl + "/S finish1")
        s = rep(s, "editorial photography finish, subtle film grain", st["finish_tail"], None, lbl + "/S finish2")
        s = rep(s, "shallow depth of field, subtle film grain", st["finish_tail"], None, lbl + "/S finish3")
        for old, new in st.get("extra_s", []):
            s = rep(s, old, new, None, lbl + "/S extra")
        fn = f"krea2-style-{lbl}.txt"
        p = os.path.join(SKILLS, fn)
        if os.path.exists(p):
            shutil.copy2(p, p + ".bak-realstyle2")
        open(p, "w", encoding="utf-8").write(s)
        wrote.append(fn)

        # ---------------- 双人 ----------------
        d = d0
        d = rep(d, D_HEAD, st["head_d"], 1, lbl + "/D head")
        d = rep(d, D_ANCHOR, EA_PREFIX + st["anchor_d"], 1, lbl + "/D anchor")
        d = rep(d, D_MEDIUM, duo_medium(st), 1, lbl + "/D medium")
        d = rep(d, POSITIVE, st["positive"], 1, lbl + "/D positive")
        d = rep(d, NEVER, st["never"], 1, lbl + "/D never")
        d = rep(d, D_FINISH, st["finish_d"], 1, lbl + "/D finish")
        for old, new in st.get("extra_d", []):
            d = rep(d, old, new, None, lbl + "/D extra")
        fnd = f"krea2-duo-{lbl}.txt"
        pd = os.path.join(SKILLS, fnd)
        if os.path.exists(pd):
            shutil.copy2(pd, pd + ".bak-realstyle2")
        open(pd, "w", encoding="utf-8").write(d)
        wrote.append(fnd)

    # 真人画风顺序表（图鉴下拉 = 真人在前 + 5 变体）
    real_order = ["真人"] + [st["label"] for st in STYLES]
    rp = os.path.join(SKILLS, "krea2-realstyle-order.json")
    if os.path.exists(rp):
        shutil.copy2(rp, rp + ".bak")
    json.dump({"order": real_order}, open(rp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    # 全局分支顺序表：原 0..14 不动，新真人画风追加为 15..19
    op = os.path.join(SKILLS, "krea2-style-order.json")
    if os.path.exists(op) and not os.path.exists(op + ".bak-realstyle2"):
        shutil.copy2(op, op + ".bak-realstyle2")
    d = json.load(open(op, encoding="utf-8"))
    order = [x for x in d["order"] if not x.startswith("真人·")]
    for st in STYLES:
        if st["label"] not in order:
            order.append(st["label"])
    d["order"] = order
    json.dump(d, open(op, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print("wrote:", wrote)
    print("global order:", list(enumerate(order)))
    print("real order:", real_order)


if __name__ == "__main__":
    build()
