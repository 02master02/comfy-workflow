# -*- coding: utf-8 -*-
"""更新 comfy-workflow 文档：动漫系新增第 15 种画风「日漫手绘」（全局索引 23，手绘钢笔+网点半调+排线）。"""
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
    ("一张图 → 多画风图鉴（动漫系 14 种，含**国风**分支索引 1：Krea2_DreamWeaveHanfu 1.0 + 国风写手）",
     "一张图 → 多画风图鉴（动漫系 15 种，含**国风**分支索引 1：Krea2_DreamWeaveHanfu 1.0 + 国风写手；**日漫手绘**分支索引 23：krea2-detailed-monochrome-manga 1.0，传统日本手绘钢笔排线 + 网点半调）"),
    ("双人动作图鉴（动漫系 14 种，含**国风**分支索引 1；双人写手 `krea2-duo-国风.txt`）",
     "双人动作图鉴（动漫系 15 种，含**国风**分支索引 1；双人写手 `krea2-duo-国风.txt`；**日漫手绘**分支索引 23：krea2-detailed-monochrome-manga 1.0）"),
])

edit(WORKFLOWS, [
    ("动漫系 14 种，含国风分支索引 1：`Krea2_DreamWeaveHanfu` 1.0 + 国风写手 `krea2-guofeng-inksplash-writer.txt`）",
     "动漫系 15 种，含国风分支索引 1：`Krea2_DreamWeaveHanfu` 1.0 + 国风写手 `krea2-guofeng-inksplash-writer.txt`；**日漫手绘**（分支索引 23，`krea2-detailed-monochrome-manga` 1.0，传统日本手绘钢笔排线 + 网点半调，区别于“黑白漫画”的干净线稿））"),
    ("动漫系 14 种，含国风分支索引 1：`Krea2_DreamWeaveHanfu` 1.0 + 双人国风写手 `krea2-duo-国风.txt`）",
     "动漫系 15 种，含国风分支索引 1：`Krea2_DreamWeaveHanfu` 1.0 + 双人国风写手 `krea2-duo-国风.txt`；**日漫手绘**（分支索引 23，`krea2-detailed-monochrome-manga` 1.0，双人写手 `krea2-duo-日漫手绘.txt`））"),
])
