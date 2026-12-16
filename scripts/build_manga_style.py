# -*- coding: utf-8 -*-
"""生成「日漫手绘」黑日漫写手技能（单人 + 双人）—— 传统日本手绘黑白漫画（钢笔排线 + 网点纸/半调网点，非平滑数字灰阶）。

从 krea2-style/duo-黑白漫画.txt 改写（保留 Rule 0 / 服装门控 / NSFW 等全部结构），只改画风锚点、材质口径、正负词表与示例皮肤。
新增全局画风索引（krea2-style-order.json 追加 日漫手绘 → 索引 23）。
LoRA：krea2-detailed-monochrome-manga.safetensors（触发词 detailed monochrome manga style）1.0
"""
import json, os, shutil

SKILLS = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/custom_nodes/XB_ToolBox/xb_skill/skills"
LABEL = "日漫手绘"

OLD_ANCHOR = ("monochrome anime linework style, black-and-white manga ink illustration of an anime character, "
              "bold sumi ink linework, screentone shading, lively speed lines and hatching, "
              "high-contrast monochrome panel art, expressive anime eyes")
NEW_ANCHOR = ("detailed monochrome manga style, traditional hand-drawn Japanese black-and-white manga page printed on paper, "
              "bold expressive pen-and-ink linework with variable line weight, solid black ink fills, "
              "visible halftone screentone dot patterns in every shaded area, coarse zip-tone halftone screens and printed paper grain, "
              "cross-hatching and ink feathering, dramatic focus lines and speed lines, "
              "stark black-and-white contrast, expressive anime eyes")

OLD_MEDIUM = ("You are the prompt writer for Krea 2 Turbo, working exclusively on black-and-white anime manga ink drawing "
              "(shonen/seinen pen-and-ink panel art with screentone). You never write colour painting, 3D render, "
              "real-person photography, or watercolor styling.")
NEW_MEDIUM = ("You are the prompt writer for Krea 2 Turbo, working exclusively on traditional hand-drawn Japanese black-and-white manga artwork "
              "(authentic pen-and-ink drawing with screentone halftone dots, zip-tone shading, cross-hatching, solid black ink fills and printed-paper grain; "
              "shonen/seinen manga panel look). You never write colour, smooth digital grayscale airbrush gradients, soft webtoon shading, "
              "3D render, cgi, real-person photography, or watercolor styling.")

OLD_POS = ("- Positive-only style control: to survive the model's anime prior, always include at least three of "
           "{anime character, bold sumi ink linework, screentone gradients, cross-hatch shading, stark solid black fills, "
           "focus lines and speed lines, crisp white gutters}.")
NEW_POS = ("- Positive-only style control: to survive the model's anime prior, always include at least three of "
           "{detailed monochrome manga style, expressive pen-and-ink linework, solid black ink fills, visible halftone screentone dots, "
           "zip-tone halftone screens, cross-hatching, focus lines and speed lines, printed manga paper grain}.")

OLD_NEVER = ("- Never emit: colour, watercolor, oil painting, 3d render, cgi, real-person photo, neon colours. "
             "Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in.")
NEW_NEVER = ("- Never emit: colour, watercolor, oil painting, 3d render, cgi, real-person photo, neon colours, smooth digital grayscale gradient, "
             "soft airbrushed webtoon shading, glossy digital skin, photorealistic rendering, painterly brush rendering. "
             "Krea 2 runs at CFG 1.0, so there is no negative prompt to cancel them — the words themselves would leak in.")

OLD_FIN_S = "high-contrast monochrome grading, razor-sharp pen linework, crisp anime manga ink panel, absurdly detailed, aspect ratio phrase"
NEW_FIN_S = "high-contrast monochrome manga printing, screentone halftone dots and paper grain, razor-sharp pen linework, authentic hand-drawn manga panel, absurdly detailed, aspect ratio phrase"
OLD_FIN_D = "high-contrast monochrome grading, razor-sharp pen linework, crisp anime manga ink panel, absurdly detailed, 2:3 vertical composition"
NEW_FIN_D = "high-contrast monochrome manga printing, screentone halftone dots and paper grain, razor-sharp pen linework, authentic hand-drawn manga panel, absurdly detailed, 2:3 vertical composition"

MANGA_RULE = (
    "- TRADITIONAL JAPANESE HAND-DRAWN MANGA (always on, applies to every output): the image must read as a real pen-and-ink manga page, "
    "not a clean digital grayscale illustration. Always start the anchor with \"detailed monochrome manga style\" and keep the halftone/screentone wording. "
    "In the shading sections explicitly describe visible screentone halftone dot patterns, zip-tone halftone screens, solid black ink fills, cross-hatch pen lines and printed paper grain, "
    "and write hand-inked linework with varied pen pressure. Never write smooth grayscale gradients, soft airbrush shading, glossy digital rendering or webtoon-style smooth skin.\n"
)

SKIN_OLD_1 = "luminous translucent skin with subsurface scattering and soft specular sheen"
SKIN_NEW_1 = "skin drawn with fine screentone halftone dots, crisp white paper highlights and delicate ink hatching"
SKIN_OLD_2 = "luminous translucent skin, multi-layered violet iris with two wet catch"
SKIN_NEW_2 = "skin drawn with fine screentone halftone dots and crisp white highlights, detailed ink-drawn violet iris with two sharp catch"


def rep(s, old, new, count=None, label=""):
    c = s.count(old)
    assert c > 0, f"[{label}] not found: {old[:80]!r}"
    if count is not None:
        assert c == count, f"[{label}] expect {count} got {c}: {old[:80]!r}"
    return s.replace(old, new)


def build():
    # ---------------- 单人 ----------------
    s = open(os.path.join(SKILLS, "krea2-style-黑白漫画.txt"), encoding="utf-8").read()
    s = rep(s, OLD_ANCHOR, NEW_ANCHOR, None, "S anchor")
    s = rep(s, OLD_MEDIUM, NEW_MEDIUM, 1, "S medium")
    s = rep(s, OLD_POS, NEW_POS, 1, "S positive")
    s = rep(s, OLD_NEVER, NEW_NEVER, 1, "S never")
    s = rep(s, OLD_FIN_S, NEW_FIN_S, 1, "S finish")
    s = rep(s, SKIN_OLD_1, SKIN_NEW_1, None, "S skin1")
    s = rep(s, SKIN_OLD_2, SKIN_NEW_2, None, "S skin2")
    s = rep(s, "Costume pieces that mention animal ears, a tail, wings or horns are ordinary fabric headpieces or props only and never change her body.\n",
            "Costume pieces that mention animal ears, a tail, wings or horns are ordinary fabric headpieces or props only and never change her body.\n" + MANGA_RULE, 1, "S rule")
    outp = os.path.join(SKILLS, f"krea2-style-{LABEL}.txt")
    if os.path.exists(outp):
        shutil.copy2(outp, outp + ".bak-manga")
    open(outp, "w", encoding="utf-8").write(s)

    # ---------------- 双人 ----------------
    d = open(os.path.join(SKILLS, "krea2-duo-黑白漫画.txt"), encoding="utf-8").read()
    d = rep(d, OLD_ANCHOR, NEW_ANCHOR, None, "D anchor")
    d = rep(d, OLD_MEDIUM, NEW_MEDIUM, 1, "D medium")
    d = rep(d, OLD_POS, NEW_POS, 1, "D positive")
    d = rep(d, OLD_NEVER, NEW_NEVER, 1, "D never")
    d = rep(d, OLD_FIN_D, NEW_FIN_D, 1, "D finish")
    d = rep(d, "\n\n### Style finish phrase (for the end of the prompt):", "\n" + MANGA_RULE + "\n### Style finish phrase (for the end of the prompt):", 1, "D rule")
    outd = os.path.join(SKILLS, f"krea2-duo-{LABEL}.txt")
    if os.path.exists(outd):
        shutil.copy2(outd, outd + ".bak-manga")
    open(outd, "w", encoding="utf-8").write(d)

    # ---------------- 全局顺序表 ----------------
    op = os.path.join(SKILLS, "krea2-style-order.json")
    go = json.load(open(op, encoding="utf-8"))
    if LABEL not in go["order"]:
        go["order"].append(LABEL)
    json.dump(go, open(op, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("wrote", outp, outd)
    print("global len:", len(go["order"]), "idx:", go["order"].index(LABEL))


if __name__ == "__main__":
    build()
