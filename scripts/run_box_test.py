# -*- coding: utf-8 -*-
"""
跑新工作流：Krea2-表情重绘（框选眼+嘴）
把手动框选的两个框以 --eyes / --mouth 传入（模拟在 ② 框选 节点上拖出的两个框）。

用法:
  python run_box_test.py --name t1 --eyes 440,430,290,110 --mouth 545,575,110,70 --denoise 0.65
  python run_box_test.py --name t2 --prompt-file prompts/xxx.txt --eyes ... --mouth ...
"""
import argparse, json, os, shutil, sys, time, urllib.request, urllib.error, uuid

COMFY = "http://127.0.0.1:8188"
HERE = os.path.dirname(os.path.abspath(__file__))
WF = os.path.join(HERE, "Krea2-表情重绘（框选眼+嘴）.json")
OUT_SUB = os.path.join(HERE, "out", "box")
SHARED_OUTPUT = r"D:/Comfy-Desktop/ComfyUI-Shared/output"

LINK_ONLY = {"IMAGE", "MASK", "LATENT", "MODEL", "CLIP", "VAE", "CONDITIONING", "STITCHER",
             "CONTROL_NET", "GUIDER", "NOISE", "SAMPLER", "SIGMAS", "UPSCALE_MODEL", "CLIP_VISION",
             "BOUNDING_BOX", "BBOX,BOUNDING_BOX", "BOUNDING_BOX,ARRAY,STRING", "BBOX", "ARRAY",
             "FACE_DETECTION_MODEL", "FACE_LANDMARKS", "LAYERS", "COMPOSITOR"}
FRONTEND_ONLY = {"control_after_generate"}
_oi = None


def object_info():
    global _oi
    if _oi is None:
        with urllib.request.urlopen(COMFY + "/object_info", timeout=180) as r:
            _oi = json.load(r)
    return _oi


def widget_names(ct):
    info = object_info()[ct]
    inp = info["input"]; order = info.get("input_order", {})
    names = []
    for sec in ("required", "optional"):
        for k in order.get(sec, list(inp.get(sec, {}).keys())):
            spec = inp.get(sec, {}).get(k)
            if spec is None:
                continue
            ty = spec[0]
            if isinstance(ty, str) and ty in LINK_ONLY:
                continue
            names.append(k)
    if ct == "KSampler":
        names.insert(names.index("seed") + 1, "control_after_generate")
    return names


def parse_box(s):
    x, y, w, h = [int(round(float(v))) for v in s.split(",")]
    return {"x": x, "y": y, "width": w, "height": h}


def build_prompt(args):
    wf = json.load(open(WF, encoding="utf-8"))
    prompt = {}
    links = {l[0]: l for l in wf["links"]}
    if args.boxes:
        boxes = [parse_box(x) for x in args.boxes.split(";") if x.strip()]
    else:
        assert args.eyes and args.mouth, "需要 --boxes 或 --eyes + --mouth"
        boxes = [parse_box(args.eyes), parse_box(args.mouth)]
    # GUI 实际提交的形态：editor_state = {__value__: [带 metadata 的框数组]}
    boxes_wrapped = [dict(b, metadata={"type": "obj", "text": "", "desc": f"box{i+1}", "palette": []})
                     for i, b in enumerate(boxes)]

    for n in wf["nodes"]:
        if n.get("mode", 0) == 4 or n["type"] == "Note":
            continue
        ct = n["type"]; nid = str(n["id"])
        inputs = {}
        wv = list(n.get("widgets_values") or [])
        names = widget_names(ct)
        for k, v in zip(names, wv):
            if k in FRONTEND_ONLY:
                continue
            inputs[k] = v
        # 连线输入覆盖
        for slot, spec in enumerate(n.get("inputs", [])):
            lid = spec.get("link")
            if lid is None:
                continue
            l = links[lid]
            assert l[3] == n["id"] and l[4] == slot, f"link/slot mismatch {lid} on node {nid}.{spec['name']}"
            inputs[spec["name"]] = [str(l[1]), l[2]]

        if ct == "LoadImage":
            inputs["image"] = args.image
        elif ct == "CreateBoundingBoxes":
            inputs["width"] = args.width or inputs.get("width", 1168)
            inputs["height"] = args.height or inputs.get("height", 1704)
            inputs.pop("last_incoming", None)
            inputs["editor_state"] = {"__value__": boxes_wrapped}   # 与 GUI 拖框后提交的格式一致
            inputs.pop("bboxes", None)
        elif ct == "KSampler":
            inputs["seed"] = args.seed
            if args.denoise is not None:
                inputs["denoise"] = args.denoise
            if args.steps is not None:
                inputs["steps"] = args.steps
            inputs.pop("control_after_generate", None)
        elif ct == "CLIPTextEncode":
            txt = args.prompt
            if args.prompt_file:
                txt = open(args.prompt_file, encoding="utf-8").read().strip()
            if txt:
                inputs["text"] = txt
        elif ct == "SaveImage":
            title = n.get("title", "")
            tag = ("成图" if "成图" in title else "裁剪区" if "裁剪区" in title else
                   "局部结果" if "局部结果" in title else "遮罩预览" if "遮罩预览" in title else
                   "框选预览" if "框选预览" in title else f"n{nid}")
            inputs["filename_prefix"] = f"boxexpr/{args.name}_{tag}"
        prompt[nid] = {"class_type": ct, "inputs": inputs}
    return prompt


def submit(prompt):
    data = json.dumps({"prompt": prompt, "client_id": str(uuid.uuid4())}).encode("utf-8")
    req = urllib.request.Request(COMFY + "/prompt", data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        raise RuntimeError(f"POST /prompt HTTP {e.code}: {body[:2500]}")


def wait_history(pid, timeout=600):
    t0 = time.time()
    while time.time() - t0 < timeout:
        with urllib.request.urlopen(f"{COMFY}/history/{pid}", timeout=30) as r:
            h = json.load(r)
        if pid in h:
            return h[pid], time.time() - t0
        time.sleep(1.5)
    raise TimeoutError(f"prompt {pid} timeout")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--image", default="_expr_src.png")
    ap.add_argument("--boxes", default=None, help="分号分隔的框列表（按画框顺序），如 \"x,y,w,h;x,y,w,h;x,y,w,h\"")
    ap.add_argument("--eyes", default=None, help="2框版: 眼睛框 像素 x,y,w,h（框1）")
    ap.add_argument("--mouth", default=None, help="2框版: 嘴巴框 像素 x,y,w,h（框2）")
    ap.add_argument("--wf", default=None, help="改用别的工作流 JSON（如三框精细版）")
    ap.add_argument("--width", type=int, default=None, help="原图宽（默认读工作流里 1168）")
    ap.add_argument("--height", type=int, default=None)
    ap.add_argument("--prompt", default=None)
    ap.add_argument("--prompt-file", default=None)
    ap.add_argument("--seed", type=int, default=20251213)
    ap.add_argument("--denoise", type=float, default=None)
    ap.add_argument("--steps", type=int, default=None)
    ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    global WF
    if args.wf:
        WF = args.wf
    p = build_prompt(args)
    if args.dry:
        print(json.dumps(p, ensure_ascii=False, indent=1)[:6000]); return
    t0 = time.time()
    res = submit(p)
    pid = res["prompt_id"]
    entry, dt = wait_history(pid)
    st = entry.get("status", {})
    errs = [m for m in st.get("messages", []) if m[0] in ("execution_error", "execution_interrupted")]
    os.makedirs(OUT_SUB, exist_ok=True)
    saved = []
    for nid, out in entry.get("outputs", {}).items():
        for im in out.get("images", []):
            fn = im["filename"]; sub = im.get("subfolder", "")
            src = os.path.join(SHARED_OUTPUT, sub, fn) if sub else os.path.join(SHARED_OUTPUT, fn)
            tag = fn.rsplit("_", 1)[0].split("_")[-1]
            # 用 filename_prefix 里的 tag
            key = next((t for t in ("成图", "裁剪区", "局部结果", "遮罩预览", "框选预览") if t in fn), tag)
            dst = os.path.join(OUT_SUB, f"{args.name}_{key}.png")
            if os.path.exists(src):
                shutil.copyfile(src, dst); saved.append(dst)
    print(json.dumps({"name": args.name, "status": st.get("status_str"), "wall_s": round(time.time() - t0, 1),
                      "saved": saved, "errors": [str(m[1])[:600] for m in errs]}, ensure_ascii=False, indent=1))
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with open(os.path.join(HERE, "out", "box", f"{args.name}_prompt.json"), "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
