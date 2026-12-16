# -*- coding: utf-8 -*-
"""更新 comfy-workflow 文档：真人系 8→9 种画风（+真人·仙侠，架空仙侠幻想服装，分支 22）。"""
ROOT = r"C:/Users/MASTER/WorkBuddy/2026-12-16-09-40-00/comfy-workflow"
README = ROOT + "/README.md"
WORKFLOWS = ROOT + "/docs/WORKFLOWS.md"


def edit(path, pairs):
    s = open(path, encoding="utf-8", newline="").read()
    for old, new in pairs:
        assert s.count(old) >= 1, f"{path}: not found: {old[:70]!r}"
        s = s.replace(old, new)
    open(path, "w", encoding="utf-8", newline="").write(s)
    print("updated", path)


edit(README, [
    ("（真人系 8 种画风：真人·影视柔光 / 时尚杂志 / 复古胶片 / 暗黑电影 / 奇幻写实 / 写实油画 / **真人·国风**（汉服古风实拍写真）/ **真人·旧版偶像感**（复刻旧版日系半写实 galgame 偶像手感），随机或轮换全部",
     "（真人系 9 种画风：真人·影视柔光 / 时尚杂志 / 复古胶片 / 暗黑电影 / 奇幻写实 / 写实油画 / **真人·国风**（写实汉服古风写真）/ **真人·旧版偶像感**（复刻旧版日系半写实 galgame 偶像手感）/ **真人·仙侠**（架空仙侠幻想服装：半透流光薄纱、金线刺绣、飘浮纱带、银饰珠链，云海仙宫），随机或轮换全部"),
    ("15–19 各挂 1 只真人写实 LoRA；20 国风=写手直通 `StyleLabBypass`；21 旧版偶像感=影视柔光 0.6）+ 共用**东亚面孔 LoRA** `hina_Krea2Turbo_asianMix_v6.0-R4` 1.0（节点 9341 串在分支 14–21 之前）",
     "15–19 各挂 1 只真人写实 LoRA；20 国风=写手直通 `StyleLabBypass`；21 旧版偶像感=影视柔光 0.6；22 仙侠=奇幻写实 0.6）+ 共用**东亚面孔 LoRA** `hina_Krea2Turbo_asianMix_v6.0-R4` 1.0（节点 9341 串在分支 14–22 之前）"),
    ("双人真人画风图鉴（同上 8 种真人画风；人物固定东亚中日韩面孔）", "双人真人画风图鉴（同上 9 种真人画风；人物固定东亚中日韩面孔）"),
    ("DuoLabBuilder + `RealStylePicker` + StyleLab 分支 14–21 + 共用东亚面孔 LoRA（节点 9341）", "DuoLabBuilder + `RealStylePicker` + StyleLab 分支 14–22 + 共用东亚面孔 LoRA（节点 9341）"),
])

edit(WORKFLOWS, [
    ("单人真人画风图鉴（真人系 8 种画风", "单人真人画风图鉴（真人系 9 种画风"),
    ("+ StyleLab 分支 14–21：真人·影视柔光", "+ StyleLab 分支 14–22：真人·影视柔光"),
    ("/ **真人·旧版偶像感**（分支 21，`krea2-Cc-MJ-影视柔光` 0.6，复刻旧版日系半写实 galgame 偶像手感；LabHub 自动切半写实 galgame TASK 口径）+ **共用东亚面孔 LoRA** `hina_Krea2Turbo_asianMix_v6.0-R4` 1.0（节点 9341 串在分支 14–21 之前）",
     "/ **真人·旧版偶像感**（分支 21，`krea2-Cc-MJ-影视柔光` 0.6，复刻旧版日系半写实 galgame 偶像手感；LabHub 自动切半写实 galgame TASK 口径）/ **真人·仙侠**（分支 22，奇幻写实 LoRA 0.6，架空仙侠幻想服装——层叠半透流光欧根纱/雪纺、金线刺绣、飘浮长纱带、银质花冠珠链流苏，云海仙宫；不是历史汉服复原）+ **共用东亚面孔 LoRA** `hina_Krea2Turbo_asianMix_v6.0-R4` 1.0（节点 9341 串在分支 14–22 之前）"),
    ("双人真人画风图鉴（真人系 8 种画风）", "双人真人画风图鉴（真人系 9 种画风）"),
    ("+ 分支 14–21 同上 6 只真人写实 LoRA + 真人·国风（直通，分支 20）+ 真人·旧版偶像感（影视柔光 0.6，分支 21）+ 共用东亚面孔 LoRA（节点 9341）",
     "+ 分支 14–22 同上 6 只真人写实 LoRA + 真人·国风（直通，分支 20）+ 真人·旧版偶像感（影视柔光 0.6，分支 21）+ 真人·仙侠（奇幻写实 0.6，分支 22）+ 共用东亚面孔 LoRA（节点 9341）"),
])
