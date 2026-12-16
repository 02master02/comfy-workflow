# -*- coding: utf-8 -*-
"""
运行 Krea2 版「一键 表情/动作/多视图」工作流（生成物 JSON → /prompt API）。

单张:
  python run_krea2_pack.py --mode 1 --name expr_anime
  python run_krea2_pack.py --mode 3 --action 1 --width 1344 --height 896 --name act_01
  python run_krea2_pack.py --mode 4 --angle 5 --name ang_05
  python run_krea2_pack.py --mode 5 --text "..." --name custom_test
批跑全部（2 表情 + 三视图 + 12 动作 + 12 视角 = 27 张）:
  python run_krea2_pack.py --all
"""
import argparse, json, os, shutil, sys, time, urllib.request, urllib.error, uuid

COMFY = "http://127.0.0.1:8188"
HERE = os.path.dirname(os.path.abspath(__file__))
WF = os.path.join(HERE, "Krea2-一键+表情_动作_多视图+生成.json")
SHARED_OUTPUT = r"D:/Comfy-Desktop/ComfyUI-Shared/output"
OUT = os.path.join(HERE, "out", "k2pack")

LINK_ONLY = {"IMAGE", "MASK", "LATENT", "MODEL", "CLIP", "VAE", "CONDITIONING", "STITCHER", "CONTROL_NET",
             "GUIDER", "NOISE", "SAMPLER", "SIGMAS", "*", "LIST", "BBOX", "BOUNDING_BOX", "ARRAY"}
_oi = None


def object_info():
    global _oi
    if _oi is None:
        with urllib.request.urlopen(COMFY + "/object_info", timeout=180) as r:
            _oi = json.load(r)
    return _oi


def widget_names(ct):
    info = object_info()[ct]
    order = info.get("input_order", {})
    inp = info.get("input", {})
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


def build_prompt(wf, mode=1, action=1, angle=1, width=None, height=None, seed=None, text=None,
                 prompt_override=None, negative=None):
    links = {l[0]: l for l in wf["links"]}
    p = {}
    for n in wf["nodes"]:
        ct = n["type"]
        if ct in ("Note", "MarkdownNote") or n.get("mode", 0) == 4:
            continue  # 旁路节点：解析连线时自动穿透
        nid = str(n["id"])
        if ct == "PrimitiveStringMultiline":
            continue
        # 纯文本/开关节点由后端图里其它节点驱动，正常提交
        inputs = {}
        wv = list(n.get("widgets_values") or [])
        names = widget_names(ct)
        for k, v in zip(names, wv):
            if k == "control_after_generate":
                continue
            inputs[k] = v
        for spec in n.get("inputs", []):
            lid = spec.get("link")
            if lid is None:
                continue
            l = links[lid]
            assert l[3] == n["id"], f"link mismatch {l}"
            src_n = next(x for x in wf["nodes"] if x["id"] == l[1])
            so = l[2]
            # 穿透旁路(mode=4)节点：找其对应类型的输入继续向上
            while src_n.get("mode", 0) == 4:
                out_type = (src_n.get("outputs") or [{}])[so].get("type", "*")
                nxt = None
                for s2 in src_n.get("inputs", []):
                    if s2.get("type") == out_type and s2.get("link") is not None:
                        l2 = links[s2["link"]]
                        nxt = (l2[1], l2[2]); break
                if nxt is None:
                    raise RuntimeError(f"cannot pass through bypassed node {src_n['id']} {src_n['type']}")
                src_n = next(x for x in wf["nodes"] if x["id"] == nxt[0]); so = nxt[1]
            inputs[spec["name"]] = [str(src_n["id"]), so]
        # 覆盖项
        if ct == "easy int":
            title = n.get("title", "")
            if "总编号" in title:
                inputs["value"] = mode
            elif "动作编号" in title:
                inputs["value"] = action
            elif "视角编号" in title:
                inputs["value"] = angle
            elif "宽度" in title and width:
                inputs["value"] = width
            elif "高度" in title and height:
                inputs["value"] = height
        elif ct == "PrimitiveStringMultiline":
            pass
        elif ct == "KSampler" and seed is not None:
            inputs["seed"] = seed
        p[nid] = {"class_type": ct, "inputs": inputs}
    # 文本节点：PrimitiveStringMultiline 在 workflow 里是源节点，需保留；但本工作流里它们全是编辑器，真正用到时用自定义 text 覆盖
    # 处理：把"字符串源"节点（画风头、角色设定、任务、自定义）当作真实节点提交
    for n in wf["nodes"]:
        ct = n["type"]
        if ct == "PrimitiveStringMultiline":
            nid = str(n["id"])
            title = n.get("title", "")
            val = (n.get("widgets_values") or [""])[0]
            if text is not None and "自定义提示词" in title:
                val = text
            p[nid] = {"class_type": ct, "inputs": {"value": val}}
    return p


def submit(p):
    data = json.dumps({"prompt": p, "client_id": str(uuid.uuid4())}).encode("utf-8")
    req = urllib.request.Request(COMFY + "/prompt", data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"POST /prompt HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:4000]}")


def wait_history(pid, timeout=900):
    t0 = time.time()
    while time.time() - t0 < timeout:
        with urllib.request.urlopen(f"{COMFY}/history/{pid}", timeout=30) as r:
            h = json.load(r)
        if pid in h:
            return h[pid], time.time() - t0
        time.sleep(1.2)
    raise TimeoutError(pid)


def run_one(wf, name, **kw):
    p = build_prompt(wf, **kw)
    t0 = time.time()
    res = submit(p)
    entry, dt = wait_history(res["prompt_id"])
    st = entry.get("status", {})
    errs = [str(m[1])[:800] for m in st.get("messages", []) if m[0] in ("execution_error", "execution_interrupted")]
    os.makedirs(OUT, exist_ok=True)
    saved = []
    for nid, out in entry.get("outputs", {}).items():
        for im in out.get("images", []):
            fn = im["filename"]; sub = im.get("subfolder", "")
            src = os.path.join(SHARED_OUTPUT, sub, fn) if sub else os.path.join(SHARED_OUTPUT, fn)
            dst = os.path.join(OUT, f"{name}.png")
            if os.path.exists(src):
                shutil.copyfile(src, dst); saved.append(dst)
    print(json.dumps({"name": name, "status": st.get("status_str"), "wall_s": round(time.time() - t0, 1),
                      "saved": saved, "errors": errs}, ensure_ascii=False))
    if errs:
        raise SystemExit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", type=int, default=1)
    ap.add_argument("--action", type=int, default=1)
    ap.add_argument("--angle", type=int, default=1)
    ap.add_argument("--width", type=int, default=None)
    ap.add_argument("--height", type=int, default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--text", default=None)
    ap.add_argument("--name", default=None)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--only", default=None, help="--all 时只跑某一类: expr|three|act|ang")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    wf = json.load(open(WF, encoding="utf-8"))
    if a.dry:
        print(json.dumps(build_prompt(wf, mode=a.mode, action=a.action, angle=a.angle, width=a.width, height=a.height,
                                      seed=a.seed, text=a.text), ensure_ascii=False, indent=1)[:5000]); return
    if a.all:
        jobs = []
        if a.only in (None, "expr"):
            jobs += [("expr_anime", dict(mode=1)), ("expr_real", dict(mode=2))]
        if a.only in (None, "three"):
            jobs += [("three_view", dict(mode=6))]
        if a.only in (None, "act"):
            jobs += [(f"act_{i:02d}", dict(mode=3, action=i, width=1216, height=832)) for i in range(1, 13)]
        if a.only in (None, "ang"):
            jobs += [(f"ang_{i:02d}", dict(mode=4, angle=i, width=832, height=1216)) for i in range(1, 13)]
        for name, kw in jobs:
            run_one(wf, name, **kw)
        return
    name = a.name or f"mode{a.mode}"
    run_one(wf, name, mode=a.mode, action=a.action, angle=a.angle, width=a.width, height=a.height, seed=a.seed, text=a.text)


if __name__ == "__main__":
    main()
