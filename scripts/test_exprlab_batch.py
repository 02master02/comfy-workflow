# -*- coding: utf-8 -*-
"""整队测试：把「Qwen2.1-表情多选（4或8张·ExprLab）.json」转成 API prompt 并提交。

验证两件事：
  1) 4 张模式：4 个槽位只有 3 个填了表情 → 只出 3 张（未选槽位所在分支整条跳过，ExecutionBlocker）
  2) 8 张模式：8 个槽位（7 个指定 + 1 个 🎲 随机）→ 出 8 张

用法: python test_exprlab_batch.py [--only partial4|full8] [--dry]
"""
import argparse, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qwen_test as qt

HERE = os.path.dirname(os.path.abspath(__file__))
WF_JSON = os.path.join(HERE, "Qwen2.1-表情多选（4或8张·ExprLab）.json")
OUT = os.path.join(HERE, "out", "qwbatch")
EMPTY = "（未选）"
RANDOM = "🎲 随机"

WIDGET_VALUES = {
    "UNETLoader": ["unet_name", "weight_dtype"],
    "CLIPLoader": ["clip_name", "type", "device"],
    "VAELoader": ["vae_name"],
    "QwenImage21Cache": ["device", "dtype"],
    "LoraLoaderModelOnly": ["lora_name", "strength_model"],
    "LoadImage": ["image"],
    "ExprLabBatch": ["张数"] + [f"表情{i}" for i in range(1, 9)] + ["随机种子", "保留句", "前缀"],
    "TextEncodeQwenImage21": ["prompt", "negative_prompt", "resolution"],
    "VAEDecode": [],
    "KSampler": ["seed", "control_after_generate", "steps", "cfg", "sampler_name", "scheduler", "denoise"],
    "SaveImage": ["filename_prefix"],
}


def to_api(wf, overrides=None):
    overrides = overrides or {}
    nodes = {n["id"]: n for n in wf["nodes"]}
    links = {l[0]: l for l in wf["links"]}
    api = {}
    for nid, n in nodes.items():
        t = n["type"]
        if t == "MarkdownNote":
            continue
        if t not in WIDGET_VALUES:
            raise RuntimeError(f"未支持节点类型 {t}")
        if n.get("mode", 0) == 4:
            raise RuntimeError(f"节点 {nid} ({t}) 是旁路模式，测试脚本暂不处理")
        ins = {}
        for inp in n.get("inputs", []):
            lid = inp.get("link")
            if lid is None:
                continue
            _, oid, osl, _, _, _ = links[lid]
            ins[inp["name"]] = [str(oid), osl]
        vals = n.get("widgets_values") or []
        for name, v in zip(WIDGET_VALUES[t], vals):
            if name == "control_after_generate":
                continue
            if name not in ins:                      # widget 未连线 → 用 widget 值
                ins[name] = v
        for k, v in (overrides.get(str(nid)) or overrides.get(t) or {}).items():
            ins[k] = v
        api[str(nid)] = {"class_type": t, "inputs": ins}
    return api


def slot_val(cn_id):
    return cn_id


def case_partial4():
    ov = {"ExprLabBatch": {
        "张数": "4 张", "表情1": "惊讶张嘴 · surprised", "表情2": "害羞脸红 · shy",
        "表情3": "生气鼓腮 · angry", "表情4": EMPTY, "表情5": "单眼眨眼 · wink",
        "表情6": EMPTY, "表情7": EMPTY, "表情8": EMPTY, "随机种子": 7}}
    return 3, ov


def case_full8():
    ov = {"ExprLabBatch": {
        "张数": "8 张",
        "表情1": "单眼眨眼 · wink", "表情2": "眨眼吐舌 · wink_tongue",
        "表情3": "鼓脸嘟嘴 · pout", "表情4": "猫嘴笑 · cat_mouth",
        "表情5": "星星眼 · sparkle", "表情6": "打哈欠 · yawn",
        "表情7": "狡黠坏笑 · sly", "表情8": RANDOM, "随机种子": 42}}
    return 8, ov


CASES = {"partial4": case_partial4, "full8": case_full8}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    wf = json.load(open(WF_JSON, encoding="utf-8"))
    names = [a.only] if a.only else list(CASES)
    for name in names:
        expect, ov = CASES[name]()
        api = to_api(wf, ov)
        if a.dry:
            print(f"== {name}: api nodes={len(api)}, expect {expect} images")
            print(json.dumps(api["8"], ensure_ascii=False)[:400])
            continue
        print(f"== {name}: 张数={ov['ExprLabBatch']['张数']} 期望 {expect} 张 …", flush=True)
        t0 = time.time()
        res = qt.submit(api)
        entry, dt = qt.wait(res["prompt_id"])
        st = entry.get("status", {})
        print(f"   status={st.get('status_str')} wall={time.time() - t0:.1f}s", flush=True)
        imgs = []
        for nid, out in entry.get("outputs", {}).items():
            for im in out.get("images", []):
                fp = os.path.join(qt.SHARED_OUTPUT, im.get("subfolder", ""), im["filename"])
                imgs.append((im["filename"], fp))
        imgs.sort()
        for i, (fn, fp) in enumerate(imgs):
            if os.path.exists(fp):
                dst = os.path.join(OUT, f"{name}__{i + 1:02d}__{fn}")
                shutil.copy2(fp, dst)
        print(f"   产出 {len(imgs)} 张 / 期望 {expect}：" + (", ".join(f for f, _ in imgs) or "无"), flush=True)
        if st.get("status_str") != "success":
            print("   ERR:", json.dumps(st, ensure_ascii=False)[:800])


if __name__ == "__main__":
    main()
