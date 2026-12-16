# -*- coding: utf-8 -*-
"""给 LabHub 增加 真人·国风 / 真人·旧版偶像感 支持：
   · TASK_CLAUSE_IDOL（半写实 galgame CG 口径）+ IDOL_SCENE_RULE
   · DUO_STYLE_PHRASES 三态（动漫 / 真人写实 / 旧版偶像感）
   · applyTaskForStyle 重写（先剥掉旧 7)/8) 追加规则，再按当前画风重加）
"""
p = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/custom_nodes/LabHub/js/lab_hub.js"
s = open(p, encoding="utf-8").read()

# 1) 双人三处画风句 → 三态表
old_duo = '''// 双人 TASK 里的三处画风句（b 段 + 开头）双向切换：真人=写实摄影，其它=动漫插画
const DUO_ANIME_TO_REAL = [
    ["TWO-PERSON illustration", "TWO-PERSON photorealistic photograph"],
    ["two adult anime characters", "two real East Asian adult human characters"],
    ['drawn in the medium named in your style note (never the words "this file"; never real people or photographs)',
     'photographed in the medium named in your style note (never the words "this file"; never anime, illustration, drawing or painting)'],
];'''
new_duo = '''// 真人·旧版偶像感：复刻旧版日系半写实 galgame CG 偶像手感（写手 krea2-style/duo-真人·旧版偶像感.txt + 影视柔光 0.6）
const IDOL_STYLE = "真人·旧版偶像感";
const TASK_CLAUSE_IDOL = "The whole image must be a single high-end semi-realistic Japanese galgame CG illustration of one East Asian adult woman (East Asian facial features, almond-shaped eyes, soft oval face): lifelike luminous airbrushed skin, glossy detailed eyes with wet catchlights, soft blended painterly shading and gentle pastel bloom, never flat cel-shaded cartoon, 3D render or plain camera snapshot, and the main character is the only person in the frame";
// 双人 TASK 里的三处画风句：三态切换 —— [0] 动漫插画 / [1] 真人写实摄影 / [2] 真人·旧版偶像感（半写实 galgame CG）
const DUO_STYLE_PHRASES = [
    ["TWO-PERSON illustration", "TWO-PERSON photorealistic photograph", "TWO-PERSON semi-realistic galgame CG illustration"],
    ["two adult anime characters", "two real East Asian adult human characters", "two East Asian adult characters drawn in semi-realistic galgame CG style"],
    ['drawn in the medium named in your style note (never the words "this file"; never real people or photographs)',
     'photographed in the medium named in your style note (never the words "this file"; never anime, illustration, drawing or painting)',
     'drawn in the medium named in your style note (never the words "this file"; never flat cel-shaded cartoon or camera photograph)'],
];'''
assert s.count(old_duo) == 1, "old_duo"
s = s.replace(old_duo, new_duo)

# 2) 旧版偶像感的场景覆盖规则
old_realrule = "// 真人系画风：人物固定为东亚（中日韩）面孔，给 8B 的提交级补充规则（只在真人系画风时追加到 TASK 末尾）"
new_realrule = '''// 旧版偶像感：半写实 galgame 背景口径（和 REAL_SCENE_RULE 同一位置、同样以 7) 开头，切画风时整段剥掉）
const IDOL_SCENE_RULE = "\\n7) SEMI-REALISTIC SCENE RULE (overrides the background wording above): keep every location fact from 【背景】 but render it as a richly painted galgame background in this file's semi-realistic style (soft atmospheric depth and gentle glow). DROP the legacy sentence \\"Painted 2D anime background in the same style, deserted, only the main character in frame.\\" and replace it with \\"detailed painted background in the same style, soft depth, deserted, only the main subjects in frame\\". Rewrite every negative clause in 【背景】 (\\"no moon\\", \\"no sky glow\\", \\"no light from camera side\\", \\"no text\\", \\"no logo\\") as positive wording (\\"clear moonless sky\\", \\"dark open sky\\", \\"side lighting\\", \\"clean frame\\").";
// 真人系画风：人物固定为东亚（中日韩）面孔，给 8B 的提交级补充规则（只在真人系画风时追加到 TASK 末尾）'''
assert s.count(old_realrule) == 1, "old_realrule"
s = s.replace(old_realrule, new_realrule)

# 3) applyTaskForStyle 重写
start = s.index("/** 提交级：按画风把 TASK 画风要求调到对应口径（只改 prompt 副本，不动画布） */")
end = s.index("/**\n * 按「画风模式 + 第几张」决定这次用哪个画风。")
new_fn = '''/** 提交级：按画风把 TASK 画风要求调到对应口径（只改 prompt 副本，不动画布） */
function applyTaskForStyle(prompt, label) {
    if (!prompt) return 0;
    const isIdol = label === IDOL_STYLE;
    const isReal = isRealStyle(label);
    const want = isIdol ? TASK_CLAUSE_IDOL : (isReal ? TASK_CLAUSE_REAL : (label === "国风" ? TASK_CLAUSE_GUOFENG : TASK_CLAUSE_ANIME));
    const target = isIdol ? 2 : (isReal ? 1 : 0);
    let n = 0;
    for (const nd of Object.values(prompt)) {
        const v = nd?.inputs?.value;
        if (typeof v !== "string" || !v.startsWith("TASK:")) continue;
        let next = v;
        // 先剥掉上次追加的 7) 场景规则 / 8) 东亚规则，再按当前画风重加（换画风不残留旧口径）
        next = next.replace(/\\n+7\\) (?:REAL-PHOTO|SEMI-REALISTIC) SCENE RULE[\\s\\S]*$/, "");
        if (!next.includes(want)) next = next.replace(TASK_CLAUSE_RE, want + ".");
        for (const trio of DUO_STYLE_PHRASES) {
            for (let k = 0; k < trio.length; k++) {
                if (k !== target && next.includes(trio[k])) next = next.split(trio[k]).join(trio[target]);
            }
        }
        if (isReal) {
            next = next.trimEnd() + (isIdol ? IDOL_SCENE_RULE : REAL_SCENE_RULE);
            next = next.trimEnd() + REAL_EAST_ASIAN_RULE;
        }
        if (next === v) continue;
        nd.inputs.value = next;
        n++;
    }
    return n;
}

'''
s = s[:start] + new_fn + s[end:]

# 4) 注释更新
a = "/** 真人系画风：真人（影视柔光）+ 真人·xx 真人画风变体（时尚杂志 / 复古胶片 / 暗黑电影 / 奇幻写实 / 写实油画） */"
b = "/** 真人系画风：真人（影视柔光）+ 真人·xx 真人画风变体（时尚杂志 / 复古胶片 / 暗黑电影 / 奇幻写实 / 写实油画 / 国风 / 旧版偶像感） */"
assert s.count(a) == 1, "isRealStyle comment"
s = s.replace(a, b)
a = "// 改写指令第 6 条的收尾：二次元强调动漫脸，国风换成国风手绘，真人换成写实摄影（其余画风都按动漫）"
b = "// 改写指令第 6 条的收尾：二次元强调动漫脸，国风换成国风手绘，真人系换成写实摄影（旧版偶像感单独用 TASK_CLAUSE_IDOL），其余画风都按动漫"
assert s.count(a) == 1, "task comment"
s = s.replace(a, b)

open(p, "w", encoding="utf-8").write(s)
print("patched lab_hub.js OK")
