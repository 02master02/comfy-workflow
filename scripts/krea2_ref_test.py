# -*- coding: utf-8 -*-
"""测试 Krea2 是否能吃参考图（ref_latents）。
用法: python krea2_ref_test.py --name t_noref --mode noref --prompt "..."
      python krea2_ref_test.py --name t_ref --mode ref --method index_timestep_zero --prompt "..." --ref _expr_src.png
"""
import argparse, json, os, shutil, time, urllib.request, urllib.error, uuid

COMFY = "http://127.0.0.1:8188"
HERE = os.path.dirname(os.path.abspath(__file__))
SHARED_OUTPUT = r"D:/Comfy-Desktop/ComfyUI-Shared/output"
OUT = os.path.join(HERE, "out", "krtest")


def build(a):
    p = {}
    p["1"] = {"class_type": "UNETLoader", "inputs": {"unet_name": "krea2_turbo_nvfp4.safetensors", "weight_dtype": "default"}}
    p["2"] = {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl-4b-abliterated_fp8_e4m3fn.safetensors", "type": "krea2", "device": "default"}}
    p["3"] = {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}}
    p["6"] = {"class_type": "CLIPTextEncode", "inputs": {"text": a.prompt, "clip": ["2", 0]}}
    p["7"] = {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["6", 0]}}
    pos = ["6", 0]
    if a.mode == "ref":
        p["4"] = {"class_type": "LoadImage", "inputs": {"image": a.ref}}
        p["5"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["4", 0], "vae": ["3", 0]}}
        p["8"] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": pos, "latent": ["5", 0]}}
        pos = ["8", 0]
        if a.method and a.method != "none":
            p["9"] = {"class_type": "FluxKontextMultiReferenceLatentMethod", "inputs": {"conditioning": pos, "reference_latents_method": a.method}}
            pos = ["9", 0]
    p["10"] = {"class_type": "EmptyLatentImage", "inputs": {"width": a.width, "height": a.height, "batch_size": 1}}
    p["11"] = {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": pos, "negative": ["7", 0],
                                                  "latent_image": ["10", 0], "seed": a.seed, "steps": a.steps, "cfg": 1.0,
                                                  "sampler_name": "euler", "scheduler": "simple", "denoise": a.denoise}}
    p["12"] = {"class_type": "VAEDecode", "inputs": {"samples": ["11", 0], "vae": ["3", 0]}}
    p["13"] = {"class_type": "SaveImage", "inputs": {"images": ["12", 0], "filename_prefix": f"krtest/{a.name}"}}
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--mode", choices=["noref", "ref"], default="noref")
    ap.add_argument("--method", default="index_timestep_zero")
    ap.add_argument("--ref", default="_expr_src.png")
    ap.add_argument("--prompt", default="")
    ap.add_argument("--prompt-file", default=None)
    ap.add_argument("--width", type=int, default=832)
    ap.add_argument("--height", type=int, default=1216)
    ap.add_argument("--seed", type=int, default=20251213)
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--denoise", type=float, default=1.0)
    a = ap.parse_args()
    if a.prompt_file:
        a.prompt = open(a.prompt_file, encoding="utf-8").read().strip()
    p = build(a)
    data = json.dumps({"prompt": p, "client_id": str(uuid.uuid4())}).encode("utf-8")
    req = urllib.request.Request(COMFY + "/prompt", data=data, headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            pid = json.load(r)["prompt_id"]
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:3000]}")
    h = None
    while time.time() - t0 < 600:
        with urllib.request.urlopen(f"{COMFY}/history/{pid}", timeout=30) as r:
            h = json.load(r)
        if pid in h:
            break
        time.sleep(1.5)
    e = h[pid]
    st = e.get("status", {})
    errs = [str(m[1])[:800] for m in st.get("messages", []) if m[0] in ("execution_error", "execution_interrupted")]
    os.makedirs(OUT, exist_ok=True)
    saved = []
    for nid, out in e.get("outputs", {}).items():
        for im in out.get("images", []):
            fn = im["filename"]; sub = im.get("subfolder", "")
            src = os.path.join(SHARED_OUTPUT, sub, fn)
            dst = os.path.join(OUT, f"{a.name}.png")
            if os.path.exists(src):
                shutil.copyfile(src, dst); saved.append(dst)
    print(json.dumps({"name": a.name, "status": st.get("status_str"), "wall_s": round(time.time() - t0, 1), "saved": saved, "errors": errs}, ensure_ascii=False))


if __name__ == "__main__":
    main()
