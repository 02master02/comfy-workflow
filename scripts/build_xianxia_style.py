# -*- coding: utf-8 -*-
"""生成「真人·仙侠」写手技能（单人 + 双人）—— 架空仙侠/仙侠剧幻想风服装（不是写实汉服）。

口径：真人摄影 + 仙侠幻想服装：层叠半透明流光薄纱（欧根纱/雪纺）、金线刺绣、
      飘浮长纱带、银质花冠/珠链流苏发饰、云海仙宫/浮空山景，皮肤与镜头质感仍是真实摄影。
      写手从 krea2-style/duo-真人·国风.txt 改写而来（保留东亚五官前缀与硬规则）。
产出：krea2-style-真人·仙侠.txt / krea2-duo-真人·仙侠.txt
      krea2-realstyle-order.json（追加 真人·仙侠）
      krea2-style-order.json（全局分支索引追加 22）
"""
import json, os, shutil

SKILLS = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/custom_nodes/XB_ToolBox/xb_skill/skills"
EA_PREFIX = "asian woman, East Asian adult woman, East Asian facial features, almond-shaped eyes with natural double eyelids, soft oval face, "
LABEL = "真人·仙侠"

S_ANCHOR_X = EA_PREFIX + (
    "photorealistic live-action xianxia fantasy photograph, raw unretouched photographic file shot on a full-frame camera with an 85mm lens, real adult woman as a celestial immortal goddess in elaborate fantasy xianxia robes "
    "(layered translucent iridescent organza and sheer chiffon in flowing peach-gold, ivory and pale celadon, sparkling gold-thread embroidery, "
    "long translucent ribbons and gauze sleeves drifting in the wind, ornate silver filigree hairpins with pearl tassels and crystal drops, "
    "delicate bead-trimmed bodice), ethereal sky-realm setting with drifting clouds, distant floating mountain peaks and shafts of golden sunlight, "
    "luminous translucent fabric glowing at the edges, real human skin with visible pores and fine texture, authentic body proportions, "
    "full-frame camera photography, realistic lens optics and natural depth of field, subtle film grain"
)
D_ANCHOR_X = EA_PREFIX + (
    "photorealistic live-action xianxia fantasy photograph, raw unretouched photographic file shot on a full-frame camera with an 85mm lens, two real adult East Asian people as celestial immortals in elaborate fantasy xianxia robes "
    "(layered translucent iridescent organza and sheer chiffon in flowing peach-gold, ivory and pale celadon, sparkling gold-thread embroidery, "
    "long translucent ribbons and gauze sleeves drifting in the wind, ornate silver filigree hairpins and crowns with pearl tassels and crystal drops, "
    "delicate bead-trimmed bodices), ethereal sky-realm setting with drifting clouds, distant floating mountain peaks and shafts of golden sunlight, "
    "luminous translucent fabric glowing at the edges, real human skin with visible pores and fine texture, authentic body proportions, "
    "full-frame camera photography, realistic lens optics and natural depth of field, subtle film grain"
)
S_MEDIUM_X = (
    "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic live-action xianxia fantasy photography of real adult women "
    "as celestial immortals, wearing ethereal fantasy xianxia robes of translucent iridescent organza, sheer chiffon and floating silk ribbons, "
    "gold-thread embroidery and silver filigree hair ornaments with pearl tassels, set in misty cloud realms, floating mountain peaks and moonlit celestial palaces, "
    "kept looking like a real photograph of real actresses on a real film set: real location haze, practical lighting, visible skin pores and fine vellus hair, natural lens optics. You never write anime, illustration, drawing, painting, cartoon, cel-shaded, 3D render, game CG, concept art, doll or plastic-skin styling."
)
D_MEDIUM_X = S_MEDIUM_X.replace("real adult women", "real adult people")
D_HEAD_X = (
    "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic live-action xianxia fantasy photographs of TWO REAL ADULT PEOPLE "
    "in this file's ethereal immortal-robe style and medium."
)
POSITIVE_X = (
    "- Positive-only style control: to keep every image a real xianxia fantasy photograph, always include at least three of "
    "{photorealistic xianxia fantasy photography, ethereal immortal-robe styling, translucent iridescent organza and floating ribbons, "
    "ornate silver and pearl hair ornaments, cloud-realm or celestial palace setting, luminous backlit fabric, real human skin with visible pores, "
    "realistic lens optics, subtle film grain}."
)
NEVER_X = (
    "- Never emit: anime, illustration, drawing, painting, cartoon, cel shading, flat color, hard black outlines, lineart, webtoon, chibi, 3d render, cgi, "
    "airbrushed plastic skin, doll, 3d game CG, game splash art, concept art, plain historical hanfu costume, museum hanfu reconstruction, cheap cosplay snapshot, plain studio catalogue backdrop. "
    "Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in."
)
FINISH_TAIL_X = "ethereal misty depth, glowing translucent fabric against soft cloud light, warm gold against cool pearl-blue ambience, xianxia fantasy colour harmony, subtle film grain"
FINISH_D_X = "photorealistic xianxia fantasy photography finish, luminous cloud-realm ambience, drifting gauze ribbons, xianxia fantasy colour harmony, subtle film grain, absurdly detailed, 2:3 vertical composition"

XIANXIA_RULE = (
    "- XIANXIA COSTUME (always on, outranks any plain-hanfu wording): the outfit is fantasy xianxia immortal dress, never historical hanfu reconstruction. "
    "Always write at least three of {layered translucent iridescent organza, sheer chiffon overskirt, long translucent ribbons drifting in the wind, "
    "gold-thread embroidery, silver filigree hairpins with pearl tassels, crystal and jade drops, luminous fabric glowing at the edges, cloud-pattern metallic trim}. "
    "Section 8 MUST literally contain \"xianxia fantasy immortal robe\" and translucent fabric details. Keep the silhouette dreamlike and floating: "
    "trailing gauze sleeves, shimmering metallic organza, ribbons catching the light; no plain cotton, no plain crossed-collar historical robe.\n"
)


def rep(s, old, new, count=None, label=""):
    c = s.count(old)
    assert c > 0, f"[{label}] not found: {old[:80]!r}"
    if count is not None:
        assert c == count, f"[{label}] expect {count} got {c}: {old[:80]!r}"
    return s.replace(old, new)


def build():
    # ---------------- 单人 ----------------
    src_s = os.path.join(SKILLS, "krea2-style-真人·国风.txt")
    s = open(src_s, encoding="utf-8").read()
    s_old_anchor = EA_PREFIX + "photorealistic live-action guofeng photograph, real adult woman in exquisite traditional Chinese hanfu styling (crossed-collar robe, wide embroidered sash, layered silk and gauze, elaborate classical hairpins, jade and pearl ornaments), classical Chinese garden or palace setting with painted pavilions, carved wooden corridors, misty water and warm paper lanterns, soft diffused silk-light atmosphere, real human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field, subtle film grain"
    s = rep(s, s_old_anchor, S_ANCHOR_X, None, "S anchor")
    s = rep(s, "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic live-action guofeng (Chinese classical style) portrait photography of real adult women in exquisite traditional Chinese hanfu, classical Chinese gardens and painted pavilions, classical Chinese hair and makeup styling, real human skin texture, authentic anatomy, real-world optics. You never write anime, illustration, drawing, painting, cartoon, cel-shaded, 3D render, doll or plastic-skin styling.",
            S_MEDIUM_X, 1, "S medium")
    s = rep(s, "- Positive-only style control: to keep every image a real guofeng photograph, always include at least three of {photorealistic guofeng photography, traditional Chinese hanfu styling, classical Chinese garden or palace setting, silk and jade hair ornaments, classical Chinese ink-wash atmosphere, real human skin with visible pores, realistic lens optics, subtle film grain}.",
            POSITIVE_X, 1, "S positive")
    s = rep(s, "- Never emit: anime, illustration, drawing, painting, cartoon, cel shading, flat color, hard black outlines, lineart, webtoon, chibi, 3d render, cgi, airbrushed plastic skin, doll, cheap cosplay snapshot, plain studio catalogue backdrop. Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in.",
            NEVER_X, 1, "S never")
    s = rep(s, "soft misty background depth, warm lantern glow against cool ink-wash ambience, classical Chinese colour harmony, subtle film grain",
            FINISH_TAIL_X, None, "S finish tail")
    # 硬规则：在东亚规则之后插入仙侠服装硬规则
    ea_end = "Never write Western, Caucasian or European.\n"
    assert s.count(ea_end) == 1, s.count(ea_end)
    s = rep(s, ea_end, ea_end + XIANXIA_RULE, 1, "S xianxia rule")
    # 示例服装改成仙侠
    s = rep(s, "pale ivory silk dress with soft opaque folds and pale gold filigree collar",
            "layered translucent peach-gold chiffon immortal robe with gold-thread embroidery and long floating silk ribbons, silver filigree hairpins with pearl tassels", 1, "S ex1 outfit")
    s = rep(s, "hooded novice in a white coif and dark robe",
            "celestial immortal in layered translucent ivory and moonlight-blue chiffon robes with long floating ribbons and an ornate silver crown with pearl chains", 1, "S ex3 outfit")
    outp = os.path.join(SKILLS, f"krea2-style-{LABEL}.txt")
    if os.path.exists(outp):
        shutil.copy2(outp, outp + ".bak-xianxia")
    open(outp, "w", encoding="utf-8").write(s)

    # ---------------- 双人 ----------------
    src_d = os.path.join(SKILLS, "krea2-duo-真人·国风.txt")
    d = open(src_d, encoding="utf-8").read()
    d_old_anchor = EA_PREFIX + "photorealistic live-action guofeng photograph, two real adult East Asian people in exquisite traditional Chinese hanfu styling (crossed-collar robes, wide embroidered sashes, layered silk and gauze, elaborate classical hairpins, jade and pearl ornaments), classical Chinese garden or palace setting with painted pavilions, carved wooden corridors, misty water and warm paper lanterns, soft diffused silk-light atmosphere, real human skin with visible pores and fine texture, authentic body proportions, full-frame camera photography, realistic lens optics and natural depth of field, subtle film grain"
    d = rep(d, d_old_anchor, D_ANCHOR_X, None, "D anchor")
    d = rep(d, "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic live-action guofeng (Chinese classical style) portrait photography of real adult people in exquisite traditional Chinese hanfu, classical Chinese gardens and painted pavilions, classical Chinese hair and makeup styling, real human skin texture, authentic anatomy, real-world optics. You never write anime, illustration, drawing, painting, cartoon, cel-shaded, 3D render, doll or plastic-skin styling.",
            D_MEDIUM_X, 1, "D medium")
    d = rep(d, "You are the prompt writer for Krea 2 Turbo, working exclusively on photorealistic live-action guofeng (Chinese classical style) photographs of TWO REAL ADULT PEOPLE in this file's classical Chinese hanfu style and medium.",
            D_HEAD_X, 1, "D head")
    d = rep(d, "- Positive-only style control: to keep every image a real guofeng photograph, always include at least three of {photorealistic guofeng photography, traditional Chinese hanfu styling, classical Chinese garden or palace setting, silk and jade hair ornaments, classical Chinese ink-wash atmosphere, real human skin with visible pores, realistic lens optics, subtle film grain}.",
            POSITIVE_X, 1, "D positive")
    d = rep(d, "- Never emit: anime, illustration, drawing, painting, cartoon, cel shading, flat color, hard black outlines, lineart, webtoon, chibi, 3d render, cgi, airbrushed plastic skin, doll, cheap cosplay snapshot, plain studio catalogue backdrop. Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in.",
            NEVER_X, 1, "D never")
    d = rep(d, "photorealistic guofeng photography finish, classical Chinese garden ambience, warm lantern glow against soft mist, classical Chinese colour harmony, subtle film grain, absurdly detailed, 2:3 vertical composition",
            FINISH_D_X, None, "D finish")
    assert d.count(ea_end) >= 1, d.count(ea_end)
    d = rep(d, ea_end, ea_end + XIANXIA_RULE, 1, "D xianxia rule")
    # 双人里可能还有 "photographic rendering and finish" 等句子无需改
    outd = os.path.join(SKILLS, f"krea2-duo-{LABEL}.txt")
    if os.path.exists(outd):
        shutil.copy2(outd, outd + ".bak-xianxia")
    open(outd, "w", encoding="utf-8").write(d)

    # ---------------- 顺序表 ----------------
    rp = os.path.join(SKILLS, "krea2-realstyle-order.json")
    ro = json.load(open(rp, encoding="utf-8"))
    if LABEL not in ro["order"]:
        ro["order"].append(LABEL)
    json.dump(ro, open(rp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    op = os.path.join(SKILLS, "krea2-style-order.json")
    go = json.load(open(op, encoding="utf-8"))
    if LABEL not in go["order"]:
        go["order"].append(LABEL)
    json.dump(go, open(op, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    print("wrote", outp, outd)
    print("real order:", ro["order"])
    print("global len:", len(go["order"]), "idx:", go["order"].index(LABEL))


if __name__ == "__main__":
    build()
