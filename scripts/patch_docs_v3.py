# -*- coding: utf-8 -*-
"""更新 comfy-workflow/README.md 与 docs/WORKFLOWS.md：真人系 6→8 种画风（+真人·国风、真人·旧版偶像感），
   并注明动漫图鉴（画风图鉴/双人动作图鉴）已含国风分支（索引 1）。"""
ROOT = r"C:/Users/MASTER/WorkBuddy/2026-12-16-09-40-00/comfy-workflow"
README = ROOT + "/README.md"
WORKFLOWS = ROOT + "/docs/WORKFLOWS.md"


def edit(path, pairs):
    s = open(path, encoding="utf-8").read()
    for old, new in pairs:
        assert s.count(old) >= 1, f"{path}: not found: {old[:60]!r}"
        s = s.replace(old, new)
    open(path, "w", encoding="utf-8").write(s)
    print("updated", path)


edit(README, [
    ("## 工作流一览（workflows/，共 28 个）", "## 工作流一览（workflows/，共 30 个：本机在用 19 个 + 11 个历史版）"),
    ("| `@画风图鉴（StyleLab 分支）.json` | 一张图 → 多画风图鉴 | StyleLab 分支（StyleLabPicker/StyleLabRoute）；真人分支前串东亚面孔 LoRA |",
     "| `@画风图鉴（StyleLab 分支）.json` | 一张图 → 多画风图鉴（动漫系 14 种，含**国风**分支索引 1：Krea2_DreamWeaveHanfu 1.0 + 国风写手） | StyleLab 分支（StyleLabPicker/StyleLabRoute）；真人分支前串东亚面孔 LoRA |"),
    ("| `@双人动作图鉴（StyleLab 双人分支）.json` | 双人动作图鉴 | DuoLabBuilder + StyleLab（真人分支前串东亚面孔 LoRA） |",
     "| `@双人动作图鉴（StyleLab 双人分支）.json` | 双人动作图鉴（动漫系 14 种，含**国风**分支索引 1；双人写手 `krea2-duo-国风.txt`） | DuoLabBuilder + StyleLab（真人分支前串东亚面孔 LoRA） |"),
    ("| `@真人图鉴（StyleLab 真人分支）.json` | 单人**真人画风图鉴**（真人系 6 种画风：真人·影视柔光 / 时尚杂志 / 复古胶片 / 暗黑电影 / 奇幻写实 / 写实油画，随机或轮换全部；人物固定东亚中日韩面孔） | `RealStylePicker` + StyleLab 分支 14–19（各挂 1 只真人写实 LoRA）+ 共用**东亚面孔 LoRA** `hina_Krea2Turbo_asianMix_v6.0-R4` 1.0（节点 9341 串在分支 14–19 之前） |",
     "| `@真人图鉴（StyleLab 真人分支）.json` | 单人**真人画风图鉴**（真人系 8 种画风：真人·影视柔光 / 时尚杂志 / 复古胶片 / 暗黑电影 / 奇幻写实 / 写实油画 / **真人·国风**（汉服古风实拍写真）/ **真人·旧版偶像感**（复刻旧版日系半写实 galgame 偶像手感），随机或轮换全部；人物固定东亚中日韩面孔） | `RealStylePicker` + StyleLab 分支 14–21（14 影视柔光 0.6；15–19 各挂 1 只真人写实 LoRA；20 国风=写手直通 `StyleLabBypass`；21 旧版偶像感=影视柔光 0.6）+ 共用**东亚面孔 LoRA** `hina_Krea2Turbo_asianMix_v6.0-R4` 1.0（节点 9341 串在分支 14–21 之前） |"),
    ("| `@真人双人图鉴（StyleLab 双人分支）.json` | 双人真人画风图鉴（同上 6 种真人画风；人物固定东亚中日韩面孔） | DuoLabBuilder + `RealStylePicker` + StyleLab 分支 14–19 + 共用东亚面孔 LoRA（节点 9341） |",
     "| `@真人双人图鉴（StyleLab 双人分支）.json` | 双人真人画风图鉴（同上 8 种真人画风；人物固定东亚中日韩面孔） | DuoLabBuilder + `RealStylePicker` + StyleLab 分支 14–21 + 共用东亚面孔 LoRA（节点 9341） |"),
])

edit(WORKFLOWS, [
    ("| `@画风图鉴（StyleLab 分支）.json` | 一张角色图 → 多画风图鉴（StyleLab 分支切换） |",
     "| `@画风图鉴（StyleLab 分支）.json` | 一张角色图 → 多画风图鉴（StyleLab 分支切换；动漫系 14 种，含国风分支索引 1：`Krea2_DreamWeaveHanfu` 1.0 + 国风写手 `krea2-guofeng-inksplash-writer.txt`） |"),
    ("| `@双人动作图鉴（StyleLab 双人分支）.json` | 双人动作图鉴（双人分支） |",
     "| `@双人动作图鉴（StyleLab 双人分支）.json` | 双人动作图鉴（双人分支；动漫系 14 种，含国风分支索引 1：`Krea2_DreamWeaveHanfu` 1.0 + 双人国风写手 `krea2-duo-国风.txt`） |"),
    ("| `@真人图鉴（StyleLab 真人分支）.json` | 单人真人画风图鉴（真人系 6 种画风，`RealStylePicker` 默认随机/轮换都在真人系内） | 6 子图；`RealStylePicker`（📷 真人画风 · StyleLab）+ StyleLab 分支 14–19：真人·影视柔光 `krea2-Cc-MJ-影视柔光` 0.6 / 真人·时尚杂志 `krea2-editorial-magazine-fashion` 0.9 / 真人·复古胶片 `krea2-lightbox-kodak-portra-400` 0.9 / 真人·暗黑电影 `krea2-dark-fantasy-film` 0.8 / 真人·奇幻写实 `krea2-fantasy-realism` 0.85 / 真人·写实油画 `krea2-grimm-realistic-painting` 0.85 + **共用东亚面孔 LoRA** `hina_Krea2Turbo_asianMix_v6.0-R4` 1.0（节点 9341 串在分支 14–19 之前）；写手 `krea2-style-真人.txt` / `krea2-style-真人·<风格>.txt`（锚点统一以 `asian woman, East Asian adult woman, East Asian facial features, almond-shaped eyes with natural double eyelids, soft oval face, ...` 开头）；输出 `图片/Krea2/真人图鉴/` |",
     "| `@真人图鉴（StyleLab 真人分支）.json` | 单人真人画风图鉴（真人系 8 种画风，`RealStylePicker` 默认随机/轮换都在真人系内） | 6 子图；`RealStylePicker`（📷 真人画风 · StyleLab）+ StyleLab 分支 14–21：真人·影视柔光 `krea2-Cc-MJ-影视柔光` 0.6 / 真人·时尚杂志 `krea2-editorial-magazine-fashion` 0.9 / 真人·复古胶片 `krea2-lightbox-kodak-portra-400` 0.9 / 真人·暗黑电影 `krea2-dark-fantasy-film` 0.8 / 真人·奇幻写实 `krea2-fantasy-realism` 0.85 / 真人·写实油画 `krea2-grimm-realistic-painting` 0.85 / **真人·国风**（分支 20，写手直通 `StyleLabBypass`，写真汉服古风摄影，无风格 LoRA）/ **真人·旧版偶像感**（分支 21，`krea2-Cc-MJ-影视柔光` 0.6，复刻旧版日系半写实 galgame 偶像手感；LabHub 自动切半写实 galgame TASK 口径）+ **共用东亚面孔 LoRA** `hina_Krea2Turbo_asianMix_v6.0-R4` 1.0（节点 9341 串在分支 14–21 之前）；写手 `krea2-style-真人.txt` / `krea2-style-真人·<风格>.txt`（锚点统一以 `asian woman, East Asian adult woman, East Asian facial features, almond-shaped eyes with natural double eyelids, soft oval face, ...` 开头）；输出 `图片/Krea2/真人图鉴/` |"),
    ("| `@真人双人图鉴（StyleLab 双人分支）.json` | 双人真人画风图鉴（真人系 6 种画风） | 5 子图；`DuoLabBuilder` + `RealStylePicker`（默认随机）+ 分支 14–19 同上 6 只真人写实 LoRA + 共用东亚面孔 LoRA（节点 9341）；写手 `krea2-duo-真人.txt` / `krea2-duo-真人·<风格>.txt`；输出 `图片/Krea2/真人双人图鉴/` |",
     "| `@真人双人图鉴（StyleLab 双人分支）.json` | 双人真人画风图鉴（真人系 8 种画风） | 5 子图；`DuoLabBuilder` + `RealStylePicker`（默认随机）+ 分支 14–21 同上 6 只真人写实 LoRA + 真人·国风（直通，分支 20）+ 真人·旧版偶像感（影视柔光 0.6，分支 21）+ 共用东亚面孔 LoRA（节点 9341）；写手 `krea2-duo-真人.txt` / `krea2-duo-真人·<风格>.txt`；输出 `图片/Krea2/真人双人图鉴/` |"),
])
