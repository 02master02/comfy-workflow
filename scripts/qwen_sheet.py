# -*- coding: utf-8 -*-
"""Qwen-Image 2.1 实测拼图：生成带中文标签的对比图鉴（基于官方 25 步 KSampler 成图）。"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "qwtest")
SRC = r"D:/Comfy-Desktop/ComfyUI-Shared/input/_expr_src.png"
FONT_B = r"C:/Windows/Fonts/msyhbd.ttc"
FONT_R = r"C:/Windows/Fonts/msyh.ttc"
BG = (18, 18, 22)
FG = (240, 240, 240)
SUB = (170, 170, 180)


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def make_sheet(items, out, cell_w=430, cell_h=640, cols=3, title=None, title_size=34, label_h=58, sub=None):
    """items: [(image_path, label, sublabel or None)]"""
    f_t = font(FONT_B, title_size)
    f_l = font(FONT_B, 24)
    f_s = font(FONT_R, 19)
    pad = 14
    top = 0
    if title:
        top = title_size + 34
    rows = (len(items) + cols - 1) // cols
    W = pad + cols * (cell_w + pad)
    H = top + pad + rows * (cell_h + label_h + pad)
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    if title:
        d.text((pad, 14), title, font=f_t, fill=FG)
        if sub:
            d.text((pad + d.textlength(title, font=f_t) + 18, 14 + 12), sub, font=f_s, fill=SUB)
    for i, it in enumerate(items):
        path, label = it[0], it[1]
        sl = it[2] if len(it) > 2 else None
        r, c = divmod(i, cols)
        x0 = pad + c * (cell_w + pad)
        y0 = top + pad + r * (cell_h + label_h + pad)
        # 背景板
        d.rectangle([x0, y0, x0 + cell_w, y0 + cell_h + label_h], fill=(30, 30, 36))
        if path and os.path.exists(path):
            im = Image.open(path).convert("RGB")
            im.thumbnail((cell_w - 8, cell_h - 8), Image.LANCZOS)
            sheet.paste(im, (x0 + (cell_w - im.width) // 2, y0 + (cell_h - im.height) // 2))
        d.text((x0 + 10, y0 + cell_h + 7), label, font=f_l, fill=FG)
        if sl:
            tw = d.textlength(sl, font=f_s)
            if tw < cell_w - 20:
                d.text((x0 + 10, y0 + cell_h + 34), sl, font=f_s, fill=SUB)
            else:
                # 副标题过长时放到标签右侧前先截断
                s = sl
                while d.textlength(s, font=f_s) > cell_w - 18 and len(s) > 4:
                    s = s[:-2]
                d.text((x0 + 10, y0 + cell_h + 34), s, font=f_s, fill=SUB)
    sheet.save(out)
    print("saved", out, sheet.size)


def p(name):
    return os.path.join(OUT, name + ".png")


def main():
    # 1) 文生图
    make_sheet([
        (p("t2i_poster"), "中文海报 · 1024×1376", "大字标题+副标+日期，全部准确"),
        (p("t2i_anime"), "动漫风景 · 站牌文字", "海風駅 三字清晰"),
        (p("t2i_menu"), "黑板菜单 · 粉笔字 ×3 行", "前3行准确，第4行糊字"),
        (p("t2i_menu2"), "价目表 · 4 行列表", "第4行崩字，小号数字走形"),
    ], os.path.join(OUT, "sheet_t2i.png"), cell_w=400, cell_h=540, cols=4,
        title="Qwen-Image 2.1 文生图（无参考图 · 官方 25 步 euler simple CFG1）",
        sub="int8 · seed 20251213")

    # 2) 单图编辑（含原图对照）
    make_sheet([
        (SRC, "原图（对照）", "1168×1704 半身像"),
        (p("e_expr_surprise"), "改表情：惊讶张嘴", "MAE 3.98 · 仅 7.7% 像素改动"),
        (p("e_expr_wink2"), "改表情：单眼眨眼+吐舌", "右眼闭/左眼开，虹膜青色稳定 Δ0.5°"),
        (p("e_clothes"), "换装：白色水手服", "脸 MAE 8.0 · 构图/手势/樱花全保留"),
        (p("e_bg"), "换背景：都市霓虹", "无 LoRA · 脸 MAE 19.7 有轻微重绘"),
        (p("l_consist"), "换背景 + 一致性 LoRA", "脸 MAE 8.2 · 保脸明显更好"),
        (p("e_accessory"), "加配饰：贝雷帽+眼镜+项链", "MAE 5.08 · 脸几乎不变"),
        (p("l_remove"), "移除 LoRA：去掉黑色项圈", "MAE 2.47 · 局部改动 0.2%"),
    ], os.path.join(OUT, "sheet_edit.png"), cell_w=330, cell_h=495, cols=4,
        title="Qwen-Image 2.1 单图编辑（参考图 _expr_src.png · 输出 832×1248 · 官方 25 步）",
        sub="seed 20251213")

    # 3) 多图 / LoRA / ControlNet / 写实
    make_sheet([
        (p("m_pose"), "多图：姿势迁移", "图1角色 + 图2人偶姿势 → 全身站姿"),
        (p("m_outfit"), "多图：服装迁移", "图1角色 + 图2汉服，脸 MAE 11.6"),
        (p("l_pose2") if os.path.exists(p("l_pose2")) else p("q25_l_pose2"), "多图+姿势 LoRA：全身汉服", "A_PASS1 汉服 + 人偶 + PoseStudio×1.0"),
        (p("q25_e_style_real"), "写实化：动漫→真人（英文）", "质感到位，但手部崩指"),
        (p("q25_e_style_real_cn"), "写实化：动漫→真人（中文提示）", "构图改为近景，手部半崩"),
        (p("cn_canny"), "ControlNet：Canny 线稿控制", "构图自由发挥，手臂有伪影"),
        (p("cn_pose"), "ControlNet：直喂人偶图", "失败：只复刻人偶本身"),
        (p("q25_cn_pose_canny"), "ControlNet：人偶图→Canny", "失败：仍然只输出人偶"),
    ], os.path.join(OUT, "sheet_adv.png"), cell_w=330, cell_h=495, cols=4,
        title="Qwen-Image 2.1 进阶：多图参考 / PoseStudio / 写实化 / ControlNet（官方 25 步）",
        sub="seed 20251213")

    # 4) 扩图（输入画布 + 输出）
    make_sheet([
        (r"D:/Comfy-Desktop/ComfyUI-Shared/input/qw_outpaint_canvas.png", "输入：1376×1024 灰底画布", "原图居中 702×1024，两侧 337px 灰边"),
        (p("l_outpaint"), "输出：左右无痕延展 · 1376×1024", "残灰 0.78% · 中央 vs 画布 MAE 2.91"),
    ], os.path.join(OUT, "sheet_outpaint.png"), cell_w=660, cell_h=491, cols=2,
        title="Qwen-Image 2.1 无痕扩图（GH 填充模式 + 扩图 LoRA）", sub="prompt：移除两侧灰色区域并延展樱花背景")


if __name__ == "__main__":
    main()
