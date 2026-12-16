# -*- coding: utf-8 -*-
"""
本机 Qwen-Image 2.1 能力实测脚本（走 /prompt API）。
模型：chatrlabs_qwen21_s90000_int8convrot + qwen3vl_8b_int8_convrot + qwen_image_2.1_vae_bf16

用法：
  python qwen_test.py --list
  python qwen_test.py --only t2i_poster
  python qwen_test.py --all
  python qwen_test.py --only e_bg --seed 7 --name e_bg_s7
"""
import argparse, json, os, shutil, sys, time, urllib.request, urllib.error, uuid

COMFY = "http://127.0.0.1:8188"
HERE = os.path.dirname(os.path.abspath(__file__))
SHARED_INPUT = r"D:/Comfy-Desktop/ComfyUI-Shared/input"
SHARED_OUTPUT = r"D:/Comfy-Desktop/ComfyUI-Shared/output"
OUT = os.path.join(HERE, "out", "qwtest")

UNET = "chatrlabs_qwen21_s90000_int8convrot.safetensors"
CLIP = "qwen3vl_8b_int8_convrot.safetensors"
VAE = "qwen_image_2.1_vae_bf16.safetensors"
SIGMAS = "1.0, 0.978453, 0.95418, 0.926626, 0.89508, 0.845148, 0.704534, 0.414568, 0"
RES = 1024  # 参考图缩放后的目标面积边长（约 1024² 像素）

LORA_REMOVE = "Qwen2.1_万物移除Remove_GH.safetensors"
LORA_CONSIST = "Qwen2.1 一致性无偏移_GH_V1.0.safetensors"
LORA_OUTPAINT = "Qwen2.1_扩图_GH_3750.safetensors"
LORA_ANYANGLE = "QI2.1_AnyAngle.safetensors"
LORA_POSE = "VNCCS_QI2_PoseStudioV1.1.safetensors"
LORA_SHEET = "expressions_qwen_edit.safetensors"
LORA_ANIME = "Qwen2.1_Anime_consistency.safetensors"
LORA_CHAR = "character-sheet-qwen-image-2.1-edit-lora-e9.safetensors"
CN_PATCH = "Qwen-Image-2.1-Fun-Controlnet-Union.safetensors"

# ---------------------------------------------------------------- 测试用例
# kind: t2i / edit / outpaint / control
DEFS = [
    # ===== A. 纯文生图（无参考图）=====
    dict(name="t2i_poster", cn="中文海报文字", kind="t2i", w=1024, h=1360,
         prompt="一张日系清爽风格的夏日饮品海报，竖构图。画面上方用粗体中文大字写着「夏日限定 柠檬汽水」，"
                "字体为圆润的深棕色手写体；标题下方一行小字写着「7月1日 — 8月31日 · 冰镇上市」。"
                "画面下半部分是一杯装满冰块和气泡的柠檬汽水，杯壁挂满水珠，旁边放着两颗切开的新鲜柠檬和几片薄荷叶。"
                "背景是柔和的奶油黄色与浅蓝色渐变，点缀着气泡与柠檬切片图案。整体干净、明亮、有印刷品质感，"
                "所有中文字都清晰准确、没有错别字。"),
    dict(name="t2i_menu", cn="中文黑板菜单多行文字", kind="t2i", w=1024, h=1024,
         prompt="一张咖啡店的黑板菜单照片，深色黑板配木质边框，用白色和彩色粉笔手写着中文菜单，一共四行，"
                "从上到下依次写着：「美式 18元」「拿铁 22元」「生椰拿铁 26元」「焦糖玛奇朵 28元」，"
                "每行左边画着一小个手绘咖啡杯涂鸦。黑板挂在暖色调的砖墙上，旁边垂下一小盆绿植，光线温暖自然。"
                "所有中文字必须清晰可读、笔画正确。"),
    dict(name="t2i_anime", cn="动漫风景+路牌文字", kind="t2i", w=1024, h=1360,
         prompt="现代日本动漫插画，唯美清新：傍晚时分的海边车站，一个穿着白色连衣裙的少女站在月台上回头微笑，"
                "海风吹起她的长发，远处是粉橙色晚霞与波光粼粼的海面，站牌上写着「海風駅」，旁边是电线杆与自动贩卖机。"
                "细腻的笔触，柔和的光影，通透的色彩，高质量。"),

    # ===== B. 单图编辑（参考图 _expr_src.png）=====
    dict(name="e_expr_surprise", cn="改表情：惊讶张嘴", kind="edit", refs=["_expr_src.png"],
         prompt="把图中女孩的表情改成惊讶：双眼睁大、眉毛高高抬起、嘴巴张开成“O”形。"
                "只修改表情，她的脸型与脸部朝向、发型、姿势、双手比耶的手势、服装、樱花背景和画风都完全保持不变。"),
    dict(name="e_expr_wink_tongue", cn="改表情：眨眼吐舌", kind="edit", refs=["_expr_src.png"],
         prompt="只修改图中女孩的表情：闭上画面右侧的眼睛并露出顽皮的笑容，同时把粉色的舌头伸出来做鬼脸；"
                "她的脸型、脸部朝向、发型、姿势、双手比耶的手势、服装、樱花背景和画风都保持完全不变。"),
    dict(name="e_clothes", cn="换装：白色水手服", kind="edit", refs=["_expr_src.png"],
         prompt="把图中女孩身上的黑色挂脖上衣换成白色水手服：带深蓝色水手领和红色蝴蝶结领结的短袖上衣，"
                "袖口有蓝色条纹。保持她的脸、表情、发型、姿势、双手比耶的手势、樱花背景和画风完全不变。"),
    dict(name="e_bg", cn="换背景：都市霓虹街头", kind="edit", refs=["_expr_src.png"],
         prompt="把背景从樱花换成傍晚的都市霓虹街道：背后是湿润的柏油路和闪烁的日文霓虹招牌，暖粉色与青蓝色灯光倒映在地面。"
                "人物本身完全保持不变：同样的脸、发型、姿势、双比耶手势、服装、黑色项圈和画风，环境光要自然地打在她身上。"),
    dict(name="e_accessory", cn="加配饰：贝雷帽+眼镜", kind="edit", refs=["_expr_src.png"],
         prompt="给图中女孩添加配饰：头上戴一顶米白色的贝雷帽，脸上戴一副细金丝圆框眼镜，脖子上加一条银色细项链。"
                "保持她的脸、表情、发型、姿势、双手、服装、樱花背景和画风完全不变。"),
    dict(name="e_style_real", cn="画风转换：动漫→真人写实", kind="edit", refs=["_expr_src.png"],
         prompt="把这张动漫插画转换成真实的真人摄影照片：真实的人类皮肤质感、真实的发丝与光影，"
                "保留画面中少女的相貌特征、灰色长发、双比耶手势、黑色服装、樱花树背景与构图，电影感写实摄影，85mm 镜头。"),

    # ===== C. 多图参考 =====
    dict(name="m_pose", cn="多图：姿势迁移（人偶参考）", kind="edit", refs=["_expr_src.png", "pose_diag_test.png"],
         prompt="让图1中的女孩摆出图2人偶的姿势：一只手叉腰，另一只手抬起放在脑后，双膝微屈。"
                "她的脸、表情、发型、黑色服装、樱花树背景和画风保持与图1完全一致，全身入镜。"),
    dict(name="m_outfit", cn="多图：服装迁移（汉服参考）", kind="edit", refs=["_expr_src.png", "A_PASS1_dressed.png"],
         prompt="让图1中的女孩穿上图2的服装：白色带精致花纹的汉服长裙，腰间系着浅色腰带与玉佩。"
                "保持图1女孩的脸、发型、双手比耶手势、樱花树背景和动漫画风完全不变。"),

    # ===== D. LoRA / ControlNet =====
    dict(name="l_remove", cn="LoRA 万物移除：去掉黑色项圈", kind="edit", refs=["_expr_src.png"],
         loras=[(LORA_REMOVE, 1.0)],
         prompt="移除女孩脖子上的黑色项圈，露出自然的颈部皮肤，其他所有内容保持不变。"),
    dict(name="l_consist", cn="LoRA 一致性无偏移：换背景（对照 e_bg）", kind="edit", refs=["_expr_src.png"],
         loras=[(LORA_CONSIST, 1.0)],
         prompt="把背景从樱花换成傍晚的都市霓虹街道：背后是湿润的柏油路和闪烁的日文霓虹招牌，暖粉色与青蓝色灯光倒映在地面。"
                "人物本身完全保持不变：同样的脸、发型、姿势、双比耶手势、服装、黑色项圈和画风，环境光要自然地打在她身上。"),
    dict(name="l_anyangle", cn="LoRA AnyAngle：高机位俯拍全身", kind="edit", refs=["_expr_src.png"],
         loras=[(LORA_ANYANGLE, 1.0)],
         prompt="改变镜头的拍摄角度：从人物左上方高处向下俯拍她的全身，少女抬头看向镜头，全身入镜；"
                "背景是樱花树与浅色地面，保持她的脸、发型、黑色服装与画风不变。"),
    dict(name="l_outpaint", cn="LoRA 扩图：左右无痕延展", kind="outpaint", refs=["qw_outpaint_canvas.png"], w=1376, h=1024,
         loras=[(LORA_OUTPAINT, 0.7)],
         prompt="移除图像两侧的灰色区域，向左右两侧无缝延展成一张完整的画面：樱花树的枝干与飘落的花瓣自然延续，"
                "浅粉色的柔和背景延伸到画面边缘，中央的女孩完全保持原样不变。"),
    # ===== F. 官方标准采样对照（25 步 KSampler simple，cfg 1，euler）=====
    dict(name="q25_t2i_poster", cn="官方25步：中文海报", kind="t2i", w=1024, h=1360, steps=25,
         prompt="一张日系清爽风格的夏日饮品海报，竖构图。画面上方用粗体中文大字写着「夏日限定 柠檬汽水」，"
                "字体为圆润的深棕色手写体；标题下方一行小字写着「7月1日 — 8月31日 · 冰镇上市」。"
                "画面下半部分是一杯装满冰块和气泡的柠檬汽水，杯壁挂满水珠，旁边放着两颗切开的新鲜柠檬和几片薄荷叶。"
                "背景是柔和的奶油黄色与浅蓝色渐变，点缀着气泡与柠檬切片图案。整体干净、明亮、有印刷品质感，"
                "所有中文字都清晰准确、没有错别字。"),
    dict(name="q25_t2i_anime", cn="官方25步：动漫风景", kind="t2i", w=1024, h=1360, steps=25,
         prompt="现代日本动漫插画，唯美清新：傍晚时分的海边车站，一个穿着白色连衣裙的少女站在月台上回头微笑，"
                "海风吹起她的长发，远处是粉橙色晚霞与波光粼粼的海面，站牌上写着「海風駅」，旁边是电线杆与自动贩卖机。"
                "细腻的笔触，柔和的光影，通透的色彩，高质量。"),
    dict(name="q25_e_style_real", cn="官方25步：动漫→真人（英文复测）", kind="edit", refs=["_expr_src.png"], steps=25,
         prompt="Convert this anime illustration into a real-life photograph: RAW photo, photorealistic, a real young East Asian woman "
                "with long silver-grey hair, bright teal-green eyes, making double peace signs beside her face, wearing a black halter top, "
                "standing under blooming cherry blossom trees, natural skin texture with pores, real hair strands, soft backlight sunset, "
                "shallow depth of field, shot on 85mm lens, f/1.8, high detail, keep the same pose, composition and background."),
    dict(name="q25_e_style_real_cn", cn="官方25步：动漫→真人（中文提示）", kind="edit", refs=["_expr_src.png"], steps=25,
         prompt="把这张动漫插画转换成真实的真人摄影照片：真实的人类皮肤质感、真实的发丝与光影，"
                "保留画面中少女的相貌特征、灰色长发、双比耶手势、黑色服装、樱花树背景与构图，电影感写实摄影，85mm 镜头。"),
    dict(name="q25_l_pose", cn="官方25步：姿势迁移+PoseStudio LoRA×1.0", kind="edit", refs=["_expr_src.png", "pose_diag_test.png"], steps=25,
         loras=[(LORA_POSE, 1.0)],
         prompt="让图1中的女孩摆出图2人偶的姿势：一只手叉腰，另一只手抬起放在脑后，双膝微屈。"
                "保持图1女孩同样的脸、表情、发型、服装、樱花树背景和动漫画风完全不变，全身入镜。"),
    dict(name="q25_cn_pose_canny", cn="官方25步：人偶图→Canny→ControlNet", kind="control", w=1024, h=1360, cn_pre="canny", cn_strength=0.8, steps=25,
         refs=["pose_diag_test.png"],
         prompt="现代日本动漫插画，一位橙红色长发、扎着高马尾的少女，穿着白色衬衫和浅蓝色百褶裙，"
                "姿势与参考姿态一致；背景是明亮的教室窗边，柔和的光线，高质量细节。"),
    dict(name="q25_cn_pose", cn="官方25步：人偶图直喂 ControlNet×0.8", kind="control", w=1024, h=1360, cn_strength=0.8, steps=25,
         refs=["pose_diag_test.png"],
         prompt="现代日本动漫插画，一位橙红色长发、扎着高马尾的少女，穿着白色衬衫和浅蓝色百褶裙，"
                "姿势与参考姿态一致；背景是明亮的教室窗边，柔和的光线，高质量细节。"),
    # ===== G. 全身角色姿势迁移复测 =====
    dict(name="q25_l_pose2", cn="官方25步：全身角色+人偶姿势+PoseStudio×1.0", kind="edit",
         refs=["A_PASS1_dressed.png", "pose_diag_test.png"], steps=25, loras=[(LORA_POSE, 1.0)], res=1024,
         prompt="让图1中的女子摆出图2人偶的姿势：一只手叉腰，另一只手抬起放在脑后，双膝微屈；"
                "保持她完全相同的脸、五官、发型、白色汉服长裙、背景与画风，全身入镜。"),
    # ===== E. 第二轮：薄弱项复测 =====
    dict(name="e_expr_wink2", cn="改表情：单眼眨眼+吐舌（复测）", kind="edit", refs=["_expr_src.png"],
         prompt="只修改图中女孩的眼睛和嘴巴：只闭上画面右侧的那只眼睛做一个俏皮的眨眼（wink），画面左侧的眼睛保持睁开并看向镜头，"
                "嘴巴张开笑着吐出粉色的舌头做鬼脸；她的脸型、脸部朝向、发型、双手比耶的手势、服装、樱花背景和画风都完全不变。"),
    dict(name="t2i_menu2", cn="中文价目表（印刷体 4 行，复测）", kind="t2i", w=1024, h=1024,
         prompt="一张简约干净的咖啡店价目表海报，米白色背景，顶部是深棕色的标题「MENU」，下面四行用清晰的深棕色印刷体中文"
                "左对齐写着：「美式 18元」「拿铁 22元」「生椰拿铁 26元」「焦糖玛奇朵 28元」，右侧对应每个价格旁边放一小个简约咖啡杯图标。"
                "版式整洁，留白充足，所有中文字和数字都清晰准确、没有错别字。"),
    dict(name="e_style_real2", cn="画风转换：动漫→真人（英文提示复测）", kind="edit", refs=["_expr_src.png"],
         prompt="Convert this anime illustration into a real-life photograph: RAW photo, photorealistic, a real young East Asian woman "
                "with long silver-grey hair, bright teal-green eyes, making double peace signs beside her face, wearing a black halter top, "
                "standing under blooming cherry blossom trees, natural skin texture with pores, real hair strands, soft backlight sunset, "
                "shallow depth of field, shot on 85mm lens, f/1.8, high detail, keep the same pose, composition and background."),
    dict(name="l_pose", cn="LoRA PoseStudio + 多图姿势迁移（复测）", kind="edit", refs=["_expr_src.png", "pose_diag_test.png"],
         loras=[(LORA_POSE, 0.9)],
         prompt="让图1中的女孩摆出图2人偶的姿势：一只手叉腰，另一只手抬起放在脑后，双膝微屈。"
                "她的脸、表情、发型、黑色服装、樱花树背景和动漫画风保持与图1完全一致，全身入镜。"),
    dict(name="l_anyangle06", cn="LoRA AnyAngle ×0.6（降强度复测）", kind="edit", refs=["_expr_src.png"],
         loras=[(LORA_ANYANGLE, 0.6)],
         prompt="改变镜头的拍摄角度：从人物左上方高处向下俯拍她的全身，少女抬头看向镜头，全身入镜；"
                "背景是樱花树与浅色地面，保持她的脸、发型、黑色服装与画风不变。"),
    dict(name="cn_canny", cn="ControlNet Union：Canny 边缘控制", kind="control", w=832, h=1248, cn_pre="canny", cn_strength=0.8,
         refs=["_expr_src.png"],
         prompt="现代日本动漫插画，一位银灰色长发、青绿色眼睛的少女，穿着黑色挂脖无袖上衣，双手在脸旁比出双剪刀手，"
                "背景是盛开的樱花树与柔和的逆光，线条清晰，高质量。"),
    dict(name="cn_pose_s06_20s", cn="ControlNet Union：姿态 ×0.6 / 20步", kind="control", w=1024, h=1360, cn_strength=0.6, steps=20,
         refs=["pose_diag_test.png"],
         prompt="现代日本动漫插画，一位橙红色长发、扎着高马尾的少女，穿着白色衬衫和浅蓝色百褶裙，"
                "姿势与参考图完全一致；背景是明亮的教室窗边，柔和的光线，高质量细节。"),
    dict(name="cn_pose", cn="ControlNet Union：人偶姿态控制", kind="control", w=1024, h=1360,

         refs=["pose_diag_test.png"],
         prompt="现代日本动漫插画，一位橙红色长发、扎着高马尾的少女，穿着白色衬衫和浅蓝色百褶裙，"
                "姿势与参考图完全一致：一只手叉腰，另一只手抬起放在脑后，双膝微屈；背景是明亮的教室窗边，柔和的光线，高质量细节。"),

    # ===== H. 角色表情专项（单张编辑 + 四宫格表情图鉴）=====
    dict(name="x_expr_grid", cn="表情四宫格：微笑/惊讶/生气/害羞", kind="edit", refs=["_expr_src.png"], res=1024,
         prompt="把这张图重新绘制成一张 2×2 的四格角色表情设定图：同一个女孩、同样的灰色短发和黑色挂脖上衣，"
                "每格都是头肩胸像特写，背景为干净的浅灰白色。四格从左到右、从上到下依次是："
                "左上温柔微笑、右上惊讶张嘴、左下生气鼓腮、右下害羞脸红。格子之间用细白线分隔，"
                "四格里角色的脸型、发型、服装与画风完全一致；不要出现文字。"),
    dict(name="x_expr_angry", cn="改表情：生气鼓腮", kind="edit", refs=["_expr_src.png"],
         prompt="只修改图中女孩的表情：生气——眉头紧锁向下压，眼睛瞪视镜头，脸颊微微鼓起，嘴唇抿紧成不满的弧度。"
                "她的脸型、脸部朝向、发型、双手比耶的手势、服装、樱花背景和画风都完全保持不变。"),
    dict(name="x_expr_cry", cn="改表情：委屈大哭", kind="edit", refs=["_expr_src.png"],
         prompt="只修改图中女孩的表情：委屈大哭——八字眉，双眼含泪、眼角挂着泪珠，嘴巴张开呈哭喊状，脸颊有泪痕。"
                "她的脸型、脸部朝向、发型、双手比耶的手势、服装、樱花背景和画风都完全保持不变。"),
    dict(name="x_expr_shy", cn="改表情：害羞脸红", kind="edit", refs=["_expr_src.png"],
         prompt="只修改图中女孩的表情：害羞——脸颊和鼻尖泛起明显红晕，眉毛微蹙，眼神躲闪，嘴唇抿成小小的波浪形。"
                "她的脸型、脸部朝向、发型、双手比耶的手势、服装、樱花背景和画风都完全保持不变。"),
    dict(name="x_expr_yawn", cn="改表情：困倦打哈欠", kind="edit", refs=["_expr_src.png"],
         prompt="只修改图中女孩的表情：困倦打哈欠——双眼眯成半闭的睡眼，眼角带一点泪光，嘴巴张大成一个哈欠的椭圆，头微微后仰。"
                "她的脸型、发型、双手比耶的手势、服装、樱花背景和画风都完全保持不变。"),
    dict(name="x_expr_pout", cn="改表情：鼓脸嘟嘴卖萌", kind="edit", refs=["_expr_src.png"],
         prompt="只修改图中女孩的表情：鼓脸嘟嘴卖萌——两颊鼓起像含着东西，嘴唇嘟成小圆形，眉毛轻轻上挑，眼睛睁大看向镜头。"
                "她的脸型、脸部朝向、发型、双手比耶的手势、服装、樱花背景和画风都完全保持不变。"),

    # ===== I. 表情专用 LoRA（CivitAI: Expressions Sheet / Character Sheet；HF: Anime_consistency）=====
    dict(name="xl_expr_sheet", cn="表情LoRA：Expressions Sheet×1.0（3×2 表情图鉴）", kind="edit",
         refs=["qw_exprsheet_src.png"], res=0, loras=[("expressions_qwen_edit.safetensors", 1.0)],
         prompt="turn this photo into a facial expression sheet: a 3x2 grid of head-and-shoulders close-ups of her on a plain grey background, "
                "showing a neutral face, a soft smile, a big open-mouth laugh, an angry frown, a surprised open mouth, and a wink with her tongue out"),
    dict(name="xl_expr_sheet07", cn="表情LoRA：Expressions Sheet×0.7（降强度对照）", kind="edit",
         refs=["qw_exprsheet_src.png"], res=0, loras=[("expressions_qwen_edit.safetensors", 0.7)],
         prompt="turn this photo into a facial expression sheet: a 3x2 grid of head-and-shoulders close-ups of her on a plain grey background, "
                "showing a neutral face, a soft smile, a big open-mouth laugh, an angry frown, a surprised open mouth, and a wink with her tongue out"),
    dict(name="xl_expr_sheet_cn", cn="表情LoRA：Expressions Sheet×1.0（改中文自定义 6 表情）", kind="edit",
         refs=["qw_exprsheet_src.png"], res=0, loras=[("expressions_qwen_edit.safetensors", 1.0)],
         prompt="把这张照片变成一张 3×2 的表情设定图：浅灰纯色背景上排列着同一个女孩的六个头肩特写，"
                "从左到右、从上到下依次是：平静自然、温柔微笑、张嘴大笑、生气皱眉、惊讶张嘴、单眼眨眼吐舌头。"),
    dict(name="xl_char_sheet", cn="角色图鉴LoRA：Character Sheet×1.0（3×2 姿态设定）", kind="edit",
         refs=["qw_charsheet_src.png"], res=0, loras=[("character-sheet-qwen-image-2.1-edit-lora-e9.safetensors", 1.0)],
         prompt="turn this photo into a character pose sheet: a 3x2 grid on a plain grey background with a close-up portrait of her face, "
                "then her posing standing side-on with her back arched, sitting on a grey cube, with one foot up on the cube, "
                "looking back over her shoulder, and sitting on the floor leaning back, cropped at the neck"),
    dict(name="xl_anime_cry", cn="一致性LoRA(Qwen2.1_Anime_consistency×0.7)+委屈大哭", kind="edit",
         refs=["_expr_src.png"], loras=[("Qwen2.1_Anime_consistency.safetensors", 0.7)],
         prompt="只修改图中女孩的表情：委屈大哭——八字眉，双眼含泪、眼角挂着泪珠，嘴巴张开呈哭喊状，脸颊有泪痕。"
                "她的脸型、脸部朝向、发型、双手比耶的手势、服装、樱花背景和画风都完全保持不变。"),
    dict(name="xl_expr_sheet_e1024", cn="表情LoRA：Expressions Sheet×1.0（英文原提示 res=1024）", kind="edit",
         refs=["qw_exprsheet_src.png"], res=1024, loras=[("expressions_qwen_edit.safetensors", 1.0)],
         prompt="turn this photo into a facial expression sheet: a 3x2 grid of head-and-shoulders close-ups of her on a plain grey background, "
                "showing a neutral face, a soft smile, a big open-mouth laugh, an angry frown, a surprised open mouth, and a wink with her tongue out"),
]


def build(job, seed, name):
    p = {}
    p["1"] = {"class_type": "UNETLoader", "inputs": {"unet_name": UNET, "weight_dtype": "default"}}
    p["2"] = {"class_type": "CLIPLoader", "inputs": {"clip_name": CLIP, "type": "qwen_image", "device": "default"}}
    p["3"] = {"class_type": "VAELoader", "inputs": {"vae_name": VAE}}
    p["4"] = {"class_type": "QwenImage21Cache", "inputs": {"model": ["1", 0], "device": "auto", "dtype": "default"}}
    cur = ["4", 0]
    nxt = 10
    for lname, strength in job.get("loras", []):
        p[str(nxt)] = {"class_type": "LoraLoaderModelOnly",
                       "inputs": {"model": cur, "lora_name": lname, "strength_model": strength}}
        cur = [str(nxt), 0]
        nxt += 1

    kind = job["kind"]
    refs = job.get("refs", [])
    neg = job.get("negative", "")

    if kind == "edit":
        enc_inputs = {"clip": ["2", 0], "prompt": job["prompt"], "negative_prompt": neg,
                      "resolution": job.get("res", RES), "vae": ["3", 0]}
        for i, rf in enumerate(refs, 1):
            lid = f"L{i}"
            p[lid] = {"class_type": "LoadImage", "inputs": {"image": rf}}
            enc_inputs[f"images.image_{i}"] = [lid, 0]
        p["20"] = {"class_type": "TextEncodeQwenImage21", "inputs": enc_inputs}
        latent = ["20", 2]
        pos = ["20", 0]
        negc = ["20", 1]
        cn_image = None
    elif kind == "t2i":
        p["20"] = {"class_type": "TextEncodeQwenImage21GH", "inputs": {
            "clip": ["2", 0], "prompt": job["prompt"], "negative_prompt": neg,
            "latent_width": job["w"], "latent_height": job["h"], "mode": "裁剪", "ref_image_size": "自动", "vae": ["3", 0]}}
        latent = ["20", 2]
        pos = ["20", 0]
        negc = ["20", 1]
        cn_image = None
    elif kind == "outpaint":
        enc = {"clip": ["2", 0], "prompt": job["prompt"], "negative_prompt": neg,
               "latent_width": job["w"], "latent_height": job["h"], "mode": "填充", "ref_image_size": "自动", "vae": ["3", 0]}
        for i, rf in enumerate(refs, 1):
            lid = f"L{i}"
            p[lid] = {"class_type": "LoadImage", "inputs": {"image": rf}}
            enc[f"image_{i:02d}"] = [lid, 0]
        p["20"] = {"class_type": "TextEncodeQwenImage21GH", "inputs": enc}
        latent = ["20", 2]
        pos = ["20", 0]
        negc = ["20", 1]
        cn_image = None
    elif kind == "control":
        p["20"] = {"class_type": "TextEncodeQwenImage21GH", "inputs": {
            "clip": ["2", 0], "prompt": job["prompt"], "negative_prompt": neg,
            "latent_width": job["w"], "latent_height": job["h"], "mode": "裁剪", "ref_image_size": "自动", "vae": ["3", 0]}}
        latent = ["20", 2]
        pos = ["20", 0]
        negc = ["20", 1]
        cn_image = refs[0]
    else:
        raise ValueError(kind)

    if kind == "control":
        p["L5"] = {"class_type": "LoadImage", "inputs": {"image": cn_image}}
        ctrl = ["L5", 0]
        if job.get("cn_pre") == "canny":
            p["L6"] = {"class_type": "Canny", "inputs": {"image": ["L5", 0], "low_threshold": 0.4, "high_threshold": 0.8}}
            ctrl = ["L6", 0]
        p["6"] = {"class_type": "ModelPatchLoader", "inputs": {"name": CN_PATCH}}
        p["7"] = {"class_type": "QwenImageDiffsynthControlnet", "inputs": {
            "model": cur, "model_patch": ["6", 0], "vae": ["3", 0], "image": ctrl,
            "strength": job.get("cn_strength", 1.0), "start_percent": 0.0, "end_percent": 1.0}}
        cur = ["7", 0]

    # 官方 Qwen-Image 2.1 标准采样：KSampler / euler / simple / 25 步 / CFG 1（8 步 ManualSigmas 是 Turbo 档，
    # 实测 25 步在画风、手部、文字和写实转换上明显更好）
    p["40"] = {"class_type": "KSampler", "inputs": {
        "model": cur, "positive": pos, "negative": negc, "latent_image": latent, "seed": seed,
        "steps": job.get("steps", 25), "cfg": job.get("cfg", 1.0), "sampler_name": job.get("sampler", "euler"),
        "scheduler": job.get("scheduler", "simple"), "denoise": 1.0}}
    p["35"] = {"class_type": "VAEDecode", "inputs": {"samples": ["40", 0], "vae": ["3", 0]}}
    p["36"] = {"class_type": "SaveImage", "inputs": {"images": ["35", 0], "filename_prefix": f"qwtest/{name}"}}
    return p


def make_outpaint_canvas():
    """把 _expr_src.png 放进 1376x1024 的灰底画布（左右留灰边），供 GH 节点填充模式扩图。"""
    from PIL import Image
    src = Image.open(os.path.join(SHARED_INPUT, "_expr_src.png")).convert("RGB")
    W, H = 1376, 1024
    scale = min(W / src.width, H / src.height)
    cw, ch = round(src.width * scale), round(src.height * scale)
    res = src.resize((cw, ch), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), (128, 128, 128))
    canvas.paste(res, ((W - cw) // 2, (H - ch) // 2))
    dst = os.path.join(SHARED_INPUT, "qw_outpaint_canvas.png")
    canvas.save(dst)
    return dst


def submit(p):
    data = json.dumps({"prompt": p, "client_id": str(uuid.uuid4())}).encode("utf-8")
    req = urllib.request.Request(COMFY + "/prompt", data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:2500]}")


def wait(pid, timeout=1200):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(f"{COMFY}/history/{pid}", timeout=30) as r:
                h = json.load(r)
        except Exception:
            time.sleep(1.5); continue
        if pid in h:
            return h[pid], time.time() - t0
        time.sleep(1.2)
    raise TimeoutError(pid)


def run_one(job, seed, name, dry=False):
    p = build(job, seed, name)
    if dry:
        print(json.dumps(p, ensure_ascii=False, indent=1)); return
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    res = submit(p)
    entry, dt = wait(res["prompt_id"])
    st = entry.get("status", {})
    errs = [str(m[1])[:800] for m in st.get("messages", []) if m[0] in ("execution_error", "execution_interrupted")]
    saved = []
    for nid, out in entry.get("outputs", {}).items():
        for im in out.get("images", []):
            fn = im["filename"]; sub = im.get("subfolder", "")
            src = os.path.join(SHARED_OUTPUT, sub, fn)
            dst = os.path.join(OUT, f"{name}.png")
            if os.path.exists(src):
                shutil.copyfile(src, dst); saved.append(dst)
    rec = {"name": name, "cn": job.get("cn", ""), "status": st.get("status_str"), "wall_s": round(time.time() - t0, 1),
           "seed": seed, "saved": saved, "errors": errs}
    print(json.dumps(rec, ensure_ascii=False), flush=True)
    if not dry:
        with open(os.path.join(OUT, "run.log"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    if errs:
        raise SystemExit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--name", default=None)
    ap.add_argument("--seed", type=int, default=20251213)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if a.list:
        for d in DEFS:
            print(f"{d['name']:20s} {d['kind']:9s} {d.get('cn','')}")
        return
    jobs = [d for d in DEFS if a.all or (a.only and (a.only == d["name"] or a.only == d["cn"]))]
    if not jobs:
        raise SystemExit("no job matched")
    if any(d["kind"] == "outpaint" for d in jobs):
        print("canvas:", make_outpaint_canvas())
    for d in jobs:
        run_one(d, a.seed, a.name or d["name"], dry=a.dry)


if __name__ == "__main__":
    main()
