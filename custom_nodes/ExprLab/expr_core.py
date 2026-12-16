# -*- coding: utf-8 -*-
"""ExprLab 纯逻辑（不依赖 ComfyUI）：读表情库、拼 单张编辑 / 四宫格 2×2 / 3×2 图鉴 提示词。

库文件：presets/expr_library.json（改文件即生效，带 mtime 缓存）。
"""
from __future__ import annotations
import json, os, random

HERE = os.path.dirname(os.path.abspath(__file__))
LIB_PATH = os.path.join(HERE, "presets", "expr_library.json")

DEFAULT_LOCK = "她的脸型、脸部朝向、发型、姿势与手势、服装、背景和画风都完全保持不变。"
MODES = ["单张编辑", "四宫格 2×2", "图鉴 3×2"]

# 四宫格 2×2（不用 LoRA 也能出）：每格塞该表情的细节描述
GRID_TMPL = (
    "把这张图重新绘制成一张 2×2 的四格角色表情设定图：同一个人物、同样的发型与服装，每格都是头肩胸像特写，"
    "背景为干净的浅灰白色。四格从左到右、从上到下依次是：左上{0}、右上{1}、左下{2}、右下{3}。"
    "格子之间用细白线分隔，四格里角色的脸型、发型、服装与画风完全一致；画面里不要出现任何文字。"
)
# 3×2 表情图鉴（Expressions Sheet LoRA 用的中文版，已实测满幅干净）：每格塞简短标签
SHEET_TMPL = (
    "把这张照片变成一张 3×2 的表情设定图：浅灰纯色背景上排列着同一个女孩的六个头肩特写，"
    "从左到右、从上到下依次是：{0}、{1}、{2}、{3}、{4}、{5}。"
    "格子之间用细白线分隔，六格里的角色脸型、发型和服装完全一致；不要出现任何文字。"
)

DEFAULT_SINGLE = ["smile_soft"]
DEFAULT_GRID = ["smile_soft", "surprised", "angry", "shy"]
DEFAULT_SHEET = ["neutral", "smile_soft", "laugh", "angry", "surprised", "wink_tongue"]

# ---- 批量多选（4/8 连发）：一个节点选 8 个槽位，每条分支按槽位取提示词 ----
BATCH_COUNTS = ["4 张", "8 张"]
BATCH_SLOTS = 8
SLOT_EMPTY = "（未选）"
SLOT_RANDOM = "🎲 随机"
DEFAULT_BATCH4 = ["smile_soft", "laugh", "surprised", "shy"]
DEFAULT_BATCH8 = ["smile_soft", "laugh", "surprised", "shy", "angry", "sulk", "wink", "yawn"]

HINTS = {
    "单张编辑": "建议配合参考图编辑；叠 Qwen2.1_Anime_consistency×0.7 更保脸（可选），25 步 / euler / simple / CFG 1",
    "四宫格 2×2": "直接参考图编辑即可（可叠 Qwen2.1_Anime_consistency×0.7），25 步 / euler / simple / CFG 1",
    "图鉴 3×2": "需叠 expressions_qwen_edit.safetensors×1.0 + 1344×768 灰底画布（Expressions Sheet 工作流），25 步 / euler / simple / CFG 1",
}

_cache = {"mtime": None, "lib": None}


def load_lib():
    try:
        m = os.path.getmtime(LIB_PATH)
    except OSError:
        m = None
    if _cache["lib"] is None or m != _cache["mtime"]:
        with open(LIB_PATH, "r", encoding="utf-8") as f:
            _cache["lib"] = json.load(f)
        _cache["mtime"] = m
    return _cache["lib"]


def items():
    return load_lib().get("items", [])


def by_id():
    return {it["id"]: it for it in items()}


def _parse_ids(ids):
    if ids is None:
        return []
    if isinstance(ids, str):
        ids = ids.replace("，", ",").replace("、", ",").split(",")
    out, seen = [], set()
    for x in ids:
        x = str(x).strip()
        if x and x not in seen:
            seen.add(x)
            out.append(x)
    return out


def _pick(ids, n, default, seed, pool):
    """选出 n 个合法 id：空 → 按种子随机；不足 → 先补默认再补库内其它；超了 → 截断。"""
    order = list(pool.keys())
    sel = [x for x in _parse_ids(ids) if x in pool]
    if not sel:
        rnd = random.Random(int(seed) if seed not in (None, "") else 0)
        return [rnd.choice(order)] if n == 1 else rnd.sample(order, min(n, len(order)))
    for d in list(default) + order:
        if len(sel) >= n:
            break
        if d in pool and d not in sel:
            sel.append(d)
    return sel[:n]


def batch_choice(it):
    """槽位下拉里的显示串：『温柔微笑 · smile_soft』（解析时兼容 id / cn 裸写）。"""
    return f"{it['cn']} · {it['id']}"


def slot_choices():
    return [SLOT_EMPTY, SLOT_RANDOM] + [batch_choice(it) for it in items()]


def parse_count(v):
    return BATCH_SLOTS if "8" in str(v) else 4


def parse_slot(v):
    """槽位值 → None(未选/不生成) | 'RANDOM' | id。"""
    s = str(v or "").strip()
    if not s or s == SLOT_EMPTY or s.lower() in ("none", "空"):
        return None
    if s == SLOT_RANDOM or s.lower() in ("random", "随机"):
        return "RANDOM"
    pool = by_id()
    if s in pool:
        return s
    for it in pool.values():
        if s == batch_choice(it) or s == it["cn"]:
            return it["id"]
        if s.endswith("· " + it["id"]) or s.endswith("-" + it["id"]):
            return it["id"]
    return None


def build_batch(count="4 张", slots=None, lock=DEFAULT_LOCK, prefix="", seed=0):
    """批量多选：返回 (prompts[8], report, meta_json)。

    槽位 i(0..7)：
      · i >= 张数  → ""（不生成，节点输出 ExecutionBlocker 挡住该分支）
      · 未选       → ""（不生成）
      · 🎲 随机    → 按 seed 从库里抽（尽量不与前面槽位重复）
      · 表情名     → 单张编辑指令
    """
    pool = by_id()
    if not pool:
        raise RuntimeError("表情库为空：presets/expr_library.json 缺失或损坏")
    n_total = parse_count(count)
    slots = list(slots or [])
    pre = (prefix or "").strip()
    lock = (lock if lock is not None else DEFAULT_LOCK).strip()

    prompts, rows, used = [], [], set()
    order = list(pool.keys())
    for i in range(BATCH_SLOTS):
        raw = slots[i] if i < len(slots) else None
        v = parse_slot(raw)
        if i >= n_total or v is None:
            prompts.append("")
            rows.append({"slot": i + 1, "on": False, "id": "", "cn": "", "text": "",
                         "why": "超出张数" if i >= n_total else ("未选" if not raw or v is None else "")})
            continue
        if v == "RANDOM":
            rnd = random.Random(int(seed or 0) * 131 + i + 1)
            cand = [x for x in order if x not in used] or order
            v = rnd.choice(cand)
        used.add(v)
        it = pool[v]
        text = pre + (" " if pre else "") + "只修改图中女孩的表情：" + it["detail"] + (lock if lock else "")
        prompts.append(text)
        rows.append({"slot": i + 1, "on": True, "id": v, "cn": it["cn"], "text": text})

    active = [r for r in rows if r["on"]]
    marks = "①②③④⑤⑥⑦⑧"
    parts = []
    for r in rows[:n_total]:
        parts.append(f"{marks[r['slot'] - 1]}{r['cn'] if r['on'] else '（跳过）'}")
    report = (
        f"[ExprLab] 批量 {n_total} 张 · 实际生成 {len(active)} 张：{' '.join(parts)}\n"
        "每条分支独立 KSampler → 存图；未选/超出张数的分支自动跳过（不占时间）。"
        "官方 25 步 / euler / simple / CFG 1；可叠 Qwen2.1_Anime_consistency×0.7 保脸。"
    )
    meta = json.dumps({
        "mode": f"批量 {n_total} 张", "count": n_total,
        "ids": [r["id"] for r in active], "cn": [r["cn"] for r in active],
        "slots": rows,
    }, ensure_ascii=False)
    return prompts, report, meta


def build(mode="单张编辑", ids=None, lock=DEFAULT_LOCK, prefix="", seed=0):
    """返回 (提示词 text, 自检报告 report, 元数据 meta_json)。"""
    pool = by_id()
    if not pool:
        raise RuntimeError("表情库为空：presets/expr_library.json 缺失或损坏")
    if mode not in MODES:
        mode = MODES[0]
    pre = (prefix or "").strip()
    lock = (lock if lock is not None else DEFAULT_LOCK).strip()

    if mode == "单张编辑":
        sel = _pick(ids, 1, DEFAULT_SINGLE, seed, pool)
        it = pool[sel[0]]
        text = "只修改图中女孩的表情：" + it["detail"] + (lock if lock else "")
        label = f"{it['cn']}({it['id']})"
    elif mode == "四宫格 2×2":
        sel = _pick(ids, 4, DEFAULT_GRID, seed, pool)
        det = [pool[x]["detail"] for x in sel]
        text = GRID_TMPL.format(*det)
        label = " / ".join(pool[x]["cn"] for x in sel)
    else:  # 图鉴 3×2
        sel = _pick(ids, 6, DEFAULT_SHEET, seed, pool)
        phr = [pool[x].get("sheet") or pool[x]["cn"] for x in sel]
        text = SHEET_TMPL.format(*phr)
        label = " / ".join(pool[x]["cn"] for x in sel)

    if pre:
        text = pre + " " + text

    report = (
        f"[ExprLab] 模式={mode} · {label} · {len(text)} 字\n"
        f"{HINTS[mode]}"
    )
    meta = json.dumps({
        "mode": mode, "ids": sel, "cn": [pool[x]["cn"] for x in sel],
        "chars": len(text), "has_prefix": bool(pre),
        "auto_random": not _parse_ids(ids),
    }, ensure_ascii=False)
    return text, report, meta
