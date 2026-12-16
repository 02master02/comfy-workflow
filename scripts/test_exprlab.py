# -*- coding: utf-8 -*-
"""ExprLab 节点 + 两份工作流 的整队实测（走 /prompt API）。

用法: python test_exprlab.py [--only single|grid|sheet|sheet_custom]
"""
import argparse, json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qwen_test as qt

OUT = qt.OUT
LOCK = "她的脸型、脸部朝向、发型、姿势与手势、服装、背景和画风都完全保持不变。"


def base(p):
    p["1"] = {"class_type": "UNETLoader", "inputs": {"unet_name": qt.UNET, "weight_dtype": "default"}}
    p["2"] = {"class_type": "CLIPLoader", "inputs": {"clip_name": qt.CLIP, "type": "qwen_image", "device": "default"}}
    p["3"] = {"class_type": "VAELoader", "inputs": {"vae_name": qt.VAE}}
    p["4"] = {"class_type": "QwenImage21Cache", "inputs": {"model": ["1", 0], "device": "auto", "dtype": "default"}}
    p["L1"] = {"class_type": "LoadImage", "inputs": {"image": "_expr_src.png"}}
    return p


def expr_node(mode, ids, seed=20251213):
    return {"class_type": "ExprLabPicker", "inputs": {
        "随机种子": seed, "每次重随机": False, "模式": mode, "表情": ids, "保留句": LOCK, "前缀": ""}}


def tie_encode(p, enc_extra, res):
    p["20"] = {"class_type": "TextEncodeQwenImage21", "inputs": {
        "clip": ["2", 0], "prompt": ["E", 0], "negative_prompt": "", "resolution": res,
        "images.image_1": ["L1", 0], "vae": ["3", 0]}}
    return ["20", 2], ["20", 0], ["20", 1]


def tie_sampler(p, model, pos, neg, latent, seed, prefix, res_note=""):
    p["40"] = {"class_type": "KSampler", "inputs": {
        "model": model, "positive": pos, "negative": neg, "latent_image": latent, "seed": seed,
        "steps": 25, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}}
    p["35"] = {"class_type": "VAEDecode", "inputs": {"samples": ["40", 0], "vae": ["3", 0]}}
    p["36"] = {"class_type": "SaveImage", "inputs": {"images": ["35", 0], "filename_prefix": prefix}}


def case_single(ids="wink_tongue", seed=20251213, name="exprlab_single"):
    p = base({})
    p["5"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
        "model": ["4", 0], "lora_name": qt.LORA_ANIME, "strength_model": 0.7}}
    p["E"] = expr_node("单张编辑", ids, seed)
    lat, pos, neg = tie_encode(p, None, 1024)
    tie_sampler(p, ["5", 0], pos, neg, lat, seed, f"qwtest/{name}")
    return p


def case_grid(ids="smile_soft,shy,wink,pout", seed=20251213, name="exprlab_grid"):
    p = base({})
    p["5"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
        "model": ["4", 0], "lora_name": qt.LORA_ANIME, "strength_model": 0.7}}
    p["E"] = expr_node("四宫格 2×2", ids, seed)
    lat, pos, neg = tie_encode(p, None, 1024)
    tie_sampler(p, ["5", 0], pos, neg, lat, seed, f"qwtest/{name}")
    return p


def case_sheet(ids="neutral,smile_soft,laugh,angry,surprised,wink_tongue", seed=42, name="exprlab_sheet"):
    p = base({})
    p["5"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
        "model": ["4", 0], "lora_name": qt.LORA_SHEET, "strength_model": 1.0}}
    p["6"] = {"class_type": "ResizeAndPadImage", "inputs": {
        "image": ["L1", 0], "target_width": 1344, "target_height": 768, "padding_color": "black", "interpolation": "lanczos"}}
    p["7"] = {"class_type": "ResizeAndPadImage", "inputs": {
        "image": ["L1", 0], "target_width": 1344, "target_height": 768, "padding_color": "white", "interpolation": "lanczos"}}
    p["8"] = {"class_type": "ImageBlend", "inputs": {
        "image1": ["6", 0], "image2": ["7", 0], "blend_factor": 0.5019607843137255, "blend_mode": "normal"}}
    p["E"] = expr_node("图鉴 3×2", ids, seed)
    p["20"] = {"class_type": "TextEncodeQwenImage21", "inputs": {
        "clip": ["2", 0], "prompt": ["E", 0], "negative_prompt": "", "resolution": 0,
        "images.image_1": ["8", 0], "vae": ["3", 0]}}
    tie_sampler(p, ["5", 0], ["20", 0], ["20", 1], ["20", 2], seed, f"qwtest/{name}")
    return p


CASES = {
    "single": lambda: case_single(),
    "grid": lambda: case_grid(),
    "sheet": lambda: case_sheet(),
    "sheet_custom": lambda: case_sheet("furious,fear,disgust,awkward,pleading,smug", 777, "exprlab_sheet_custom"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    a = ap.parse_args()
    names = [a.only] if a.only else list(CASES)
    # 先看后端拼出来的提示词（/exprlab/build），与节点内逻辑一致
    import urllib.parse, urllib.request
    for n in names:
        p = CASES[n]()
        inp = p["E"]["inputs"]
        q = urllib.parse.urlencode({"mode": inp["模式"], "ids": inp["表情"], "lock": inp["保留句"], "seed": inp["随机种子"]})
        prev = json.loads(urllib.request.urlopen("http://127.0.0.1:8188/exprlab/build?" + q, timeout=10).read())
        print(f"== {n}: {inp['模式']} [{inp['表情'][:40]}]")
        print("   prompt:", prev["text"][:110], "...")
        t0 = time.time()
        res = qt.submit(p)
        entry, dt = qt.wait(res["prompt_id"])
        st = entry.get("status", {}).get("status_str")
        ok = []
        for nid, out in entry.get("outputs", {}).items():
            for im in out.get("images", []):
                fp = os.path.join(qt.SHARED_OUTPUT, im.get("subfolder", ""), im["filename"])
                dst = os.path.join(OUT, f"{n}.png")
                if os.path.exists(fp):
                    shutil.copy2(fp, dst)
                    ok.append(dst)
        print(f"   status={st} wall={time.time()-t0:.1f}s saved={ok}")
        if st != "success":
            print("   ERR:", json.dumps(entry.get("status", {}), ensure_ascii=False)[:600])


if __name__ == "__main__":
    main()
