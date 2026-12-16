# -*- coding: utf-8 -*-
"""
Krea2 表情重绘工作流 —— 表情 LoRA A/B 测试脚本
读取本地工作流 JSON，转成 ComfyUI API 格式，依次跑 baseline / +各表情 LoRA，
把成图和裁剪预览拷回 out/ 目录。

用法:
  python run_expr_test.py --list
  python run_expr_test.py --variant baseline --name baseline_s1
"""
import argparse, json, os, shutil, sys, time, urllib.request, uuid

COMFY = "http://127.0.0.1:8188"
WF = r"D:/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI/user/default/workflows/Krea2-表情重绘（局部眼睛）.json"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_SUB = os.path.join(OUT_DIR, "out")
SHARED_OUTPUT = r"D:/Comfy-Desktop/ComfyUI-Shared/output"

LINK_TYPES = {"MODEL", "CLIP", "VAE", "IMAGE", "MASK", "LATENT", "CONDITIONING", "STITCHER",
              "SAMPLER", "SIGMAS", "CONTROL_NET", "GUIDER", "NOISE", "UPSCALE_MODEL", "CLIP_VISION"}
FRONTEND_ONLY = {"control_after_generate"}

_object_info = None


def object_info(force=False):
    global _object_info
    if _object_info is None or force:
        with urllib.request.urlopen(COMFY + "/object_info", timeout=120) as r:
            _object_info = json.load(r)
    return _object_info


def widget_names(class_type):
    info = object_info()[class_type]
    inp = info["input"]
    order = info.get("input_order", {})
    names = []
    for sec in ("required", "optional"):
        for k in order.get(sec, list(inp.get(sec, {}).keys())):
            spec = inp.get(sec, {}).get(k)
            if spec is None:
                continue
            ty = spec[0]
            if isinstance(ty, str) and ty in LINK_TYPES:
                continue
            names.append(k)
    if class_type == "KSampler":
        # 前端在 seed 后多一个 control_after_generate 控件
        names.insert(names.index("seed") + 1, "control_after_generate")
    return names


def build_prompt(extra_lora=None, strength=0.7, strength_clip=None, prompt_text=None,
                 seed=20251213, denoise=None, image="_expr_src_alpha.png",
                 name="test", steps=None, load_image_mask_chain=True):
    wf = json.load(open(WF, encoding="utf-8"))
    oi = object_info()
    prompt = {}
    nodes = {n["id"]: n for n in wf["nodes"]}

    for nid, n in nodes.items():
        if n.get("mode", 0) == 4:      # bypassed
            continue
        ct = n["type"]
        if ct == "Note":
            continue
        inputs = {}
        # 连线输入
        for i in n.get("inputs", []):
            if i.get("link") is not None:
                inputs[i["name"]] = None  # 占位，稍后按 links 填
        # 控件值
        wv = list(n.get("widgets_values", []) or [])
        names = widget_names(ct)
        if ct == "LoadImage":
            inputs["image"] = image
        elif ct == "KSampler":
            w = dict(zip(names, wv))
            inputs.update(seed=seed, steps=int(steps if steps is not None else w["steps"]),
                          cfg=w["cfg"], sampler_name=w["sampler_name"], scheduler=w["scheduler"],
                          denoise=float(denoise if denoise is not None else w["denoise"]))
        else:
            for k, v in zip(names, wv):
                if k in FRONTEND_ONLY:
                    continue
                inputs[k] = v
        if nid == 12 and prompt_text is not None:
            inputs["text"] = prompt_text
        if nid == 20:
            inputs["filename_prefix"] = f"exprtest/{name}_成图"
        if nid == 21:
            inputs["filename_prefix"] = f"exprtest/{name}_裁剪"
        prompt[str(nid)] = {"class_type": ct, "inputs": inputs}

    # 按 links 填连线
    by_node_slot = {}
    for l in wf["links"]:
        _id, src, src_slot, dst, dst_slot, typ = l
        by_node_slot[(dst, dst_slot)] = l
    for nid, n in nodes.items():
        if str(nid) not in prompt:
            continue
        for slot, i in enumerate(n.get("inputs", [])):
            l = by_node_slot.get((nid, slot))
            if l is None:
                continue
            _, src, src_slot, _, _, _ = l
            prompt[str(nid)]["inputs"][i["name"]] = [str(src), src_slot]

    # 额外表情 LoRA：插在 6 个风格 LoRA 链末尾 (#11) 与 KSampler/CLIPTextEncode 之间
    if extra_lora:
        sid = "200"
        src_model = prompt["11"]["inputs"]
        prompt[sid] = {"class_type": "LoraLoader", "inputs": {
            "model": ["11", 0], "clip": ["11", 1],
            "lora_name": extra_lora,
            "strength_model": float(strength),
            "strength_clip": float(strength_clip if strength_clip is not None else strength),
        }}
        prompt["17"]["inputs"]["model"] = [sid, 0]
        prompt["12"]["inputs"]["clip"] = [sid, 1]

    return prompt


def submit(prompt, client_id):
    data = json.dumps({"prompt": prompt, "client_id": client_id}).encode("utf-8")
    req = urllib.request.Request(COMFY + "/prompt", data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        raise RuntimeError(f"POST /prompt HTTP {e.code}: {body[:1500]}")


def wait_history(pid, timeout=600):
    t0 = time.time()
    while time.time() - t0 < timeout:
        with urllib.request.urlopen(f"{COMFY}/history/{pid}", timeout=30) as r:
            h = json.load(r)
        if pid in h:
            return h[pid], time.time() - t0
        time.sleep(1.5)
    raise TimeoutError(f"prompt {pid} 超时 ({timeout}s)")


def save_outputs(entry, name):
    os.makedirs(OUT_SUB, exist_ok=True)
    saved = []
    for nid in ("20", "21"):
        for im in entry.get("outputs", {}).get(nid, {}).get("images", []):
            fn = im["filename"]
            sub = im.get("subfolder", "")
            src = os.path.join(SHARED_OUTPUT, sub, fn) if sub else os.path.join(SHARED_OUTPUT, fn)
            tag = "result" if nid == "20" else "crop"
            dst = os.path.join(OUT_SUB, f"{name}_{tag}.png")
            shutil.copyfile(src, dst)
            saved.append(dst)
    return saved


VARIANTS = {
    # name: (lora 文件名或 None, 权重, prompt 前缀/替换函数关键字)
    "baseline": (None, 0.0, ""),
    "detailed": ("krea2_detailed_emotions_v1.safetensors", 0.7, "Detailed Emotions and Expressions, "),
    "helper": ("krea2_expression_helper_v1.safetensors", 0.7, ""),
    "natural": ("krea2_natural_expressions_V2.safetensors", 0.8, ""),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="baseline", choices=list(VARIANTS.keys()))
    ap.add_argument("--name", default=None, help="输出文件名前缀（默认 变体名_seed）")
    ap.add_argument("--seed", type=int, default=20251213)
    ap.add_argument("--denoise", type=float, default=None)
    ap.add_argument("--steps", type=int, default=None)
    ap.add_argument("--strength", type=float, default=None)
    ap.add_argument("--prompt-file", default=None, help="自定义提示词文件")
    ap.add_argument("--image", default="_expr_src_alpha.png")
    ap.add_argument("--dry", action="store_true", help="只打印 API prompt，不提交")
    ap.add_argument("--wf", default=None, help="改用别的工作流 JSON（如 +可选表情LoRA 副本）")
    args = ap.parse_args()
    global WF
    if args.wf:
        WF = args.wf

    wf = json.load(open(WF, encoding="utf-8"))
    orig_prompt = next(n for n in wf["nodes"] if n["id"] == 12)["widgets_values"][0]
    lora, strength, prefix = VARIANTS[args.variant]
    strength = args.strength if args.strength is not None else strength
    if args.prompt_file:
        ptext = open(args.prompt_file, encoding="utf-8").read().strip()
        # 仍按变体加 LoRA 触发词前缀（如 Detailed Emotions and Expressions, ）
        ptext = prefix + ptext
    else:
        ptext = prefix + orig_prompt
    name = args.name or f"{args.variant}_s{args.seed}"

    prompt = build_prompt(extra_lora=lora, strength=strength, prompt_text=ptext,
                          seed=args.seed, denoise=args.denoise, image=args.image,
                          name=name, steps=args.steps)
    if args.dry:
        print(json.dumps(prompt, ensure_ascii=False, indent=1)[:4000])
        return
    cid = str(uuid.uuid4())
    t0 = time.time()
    res = submit(prompt, cid)
    pid = res["prompt_id"]
    entry, dt = wait_history(pid)
    status = entry.get("status", {})
    saved = save_outputs(entry, name)
    print(json.dumps({"name": name, "variant": args.variant, "lora": lora, "strength": strength,
                      "seed": args.seed, "status": status.get("status_str"),
                      "wall_s": round(time.time() - t0, 1), "saved": saved,
                      "messages": [m for m in status.get("messages", []) if m[0] == "execution_error"]},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
