/*
 * ExprLab 面板 —— 表情手选（照 OutfitLab 的交互）。
 * 点节点上的按钮开面板：模式 chips（单张编辑 / 四宫格 2×2 / 图鉴 3×2）+ 分组 chips
 * + 表情卡片（带实测缩略图）→ 右侧实时预览生成的 Qwen 编辑指令。
 * 「表情」「模式」两个 widget 由面板写入；空表情 = 节点按种子随机。
 */
import { app } from "../../scripts/app.js";

const NODE_NAME = "ExprLabPicker";
const BTN_LABEL = "⚙ 打开表情面板";
const HIDDEN = ["模式", "表情"];
const API = "/exprlab";
const ACCENT = "#d9789f";

const MODE_MAX = { "单张编辑": 1, "四宫格 2×2": 4, "图鉴 3×2": 6 };
const MODE_DESC = {
    "单张编辑": "只改表情，锁脸型/发型/姿势/服装/背景（参考图编辑，可叠一致性 LoRA 0.7）",
    "四宫格 2×2": "把参考图重画成 2×2 四格表情设定图（白线分隔、浅灰底、无文字）",
    "图鉴 3×2": "3×2 六格表情图鉴（需 Expressions Sheet LoRA×1.0 + 1344×768 灰底画布，走图鉴工作流）",
};

let LIB = null;
let LOADING = null;

const el = (tag, cls, text) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
};
const getW = (node, name) => node.widgets?.find((w) => w.name === name);
const getV = (node, name, dflt = "") => getW(node, name)?.value ?? dflt;

function setW(node, name, val) {
    const w = getW(node, name);
    if (!w) return;
    w.value = val;
    if (w.callback) { try { w.callback(val); } catch (e) { /* ignore */ } }
    app.graph.setDirtyCanvas(true, false);
}

async function lib() {
    if (LIB) return LIB;
    if (!LOADING) {
        LOADING = fetch(`${API}/library`).then((r) => r.json()).then((d) => {
            LIB = d;
            return d;
        }).catch((e) => {
            console.error("[ExprLab] 取库失败", e);
            LOADING = null;
            return null;
        });
    }
    return LOADING;
}

function parseIds(s) {
    return String(s || "").split(/[,，、]/).map((x) => x.trim()).filter(Boolean);
}
const itemOf = (id) => (LIB?.items || []).find((x) => x.id === id);

// ---------------- 样式 ----------------

function injectCSS() {
    if (document.getElementById("el-css")) return;
    const s = document.createElement("style");
    s.id = "el-css";
    s.textContent = `
#el-mask{position:fixed;inset:0;background:rgba(0,0,0,.62);z-index:10050;display:flex;align-items:center;justify-content:center;font:13px/1.5 system-ui,"Segoe UI",sans-serif}
#el-panel{width:88vw;height:86vh;max-width:1600px;background:#171b22;color:#d6dae2;border:1px solid #2b3240;border-radius:12px;display:flex;flex-direction:column;overflow:hidden;box-shadow:0 18px 60px rgba(0,0,0,.6)}
.el-head{display:flex;align-items:center;gap:10px;padding:10px 14px;border-bottom:1px solid #262c38;flex:none}
.el-title{font-weight:600;color:#eaf0ff;margin-right:6px}
.el-sub{color:#7c8698;font-size:12px}
.el-x{margin-left:auto;background:#232a36;border:1px solid #313a4a;color:#c9d2e2;border-radius:6px;padding:4px 10px;cursor:pointer}
.el-x:hover{background:#2c3543}
.el-body{flex:1;display:flex;min-height:0}
.el-left{flex:1;display:flex;flex-direction:column;min-width:0;padding:10px 8px 10px 14px}
.el-right{width:400px;flex:none;border-left:1px solid #262c38;padding:12px 14px;overflow:auto;display:flex;flex-direction:column;gap:10px}
.el-row{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:6px}
.el-lab{color:#7c8698;font-size:12px;margin-right:2px}
.el-chip{background:#202734;border:1px solid #2d3646;color:#b9c3d4;border-radius:14px;padding:3px 11px;cursor:pointer;font-size:12px;white-space:nowrap}
.el-chip:hover{border-color:${ACCENT};color:#e6eeff}
.el-chip.on{background:${ACCENT};border-color:${ACCENT};color:#fff}
.el-grid{flex:1;overflow:auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(132px,1fr));gap:10px;padding:4px 6px 20px 0;align-content:start}
.el-card{background:#1d232e;border:1px solid #2b3341;border-radius:9px;overflow:hidden;cursor:pointer;position:relative;transition:.12s}
.el-card:hover{border-color:#5b7ab0;background:#222a37}
.el-card.on{border-color:${ACCENT};box-shadow:0 0 0 2px ${ACCENT} inset;background:#2a2030}
.el-card img{display:block;width:100%;aspect-ratio:2/3;object-fit:cover;background:#10141a}
.el-card .cap{padding:5px 7px 6px}
.el-card .t{color:#e6ecf7;font-size:12px;line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.el-card .g{color:#7b8698;font-size:10px;margin-top:2px}
.el-num{position:absolute;top:5px;left:5px;min-width:18px;height:18px;line-height:18px;text-align:center;border-radius:9px;background:${ACCENT};color:#fff;font-size:11px;font-weight:600;padding:0 4px;display:none}
.el-card.on .el-num{display:block}
.el-sec{color:#8b96a9;font-size:11px;letter-spacing:.06em;text-transform:uppercase;margin:2px 0 4px}
.el-box{background:#12161d;border:1px solid #262d39;border-radius:8px;padding:9px 10px;font-size:12px;line-height:1.65;color:#cfd7e4;white-space:pre-wrap;word-break:break-word;max-height:260px;overflow:auto}
.el-btn{background:${ACCENT};border:0;color:#fff;border-radius:7px;padding:7px 12px;cursor:pointer;font-size:12px}
.el-btn.ghost{background:#232a36;border:1px solid #313a4a;color:#c9d2e2}
.el-btn:hover{filter:brightness(1.1)}
.el-empty{color:#69737f;font-size:12px;padding:14px}
.el-note{color:#ffb454;font-size:11px}
.el-sel{display:flex;flex-wrap:wrap;gap:6px}
.el-schip{display:flex;align-items:center;gap:5px;background:#202734;border:1px solid #2d3646;border-radius:14px;padding:2px 4px 2px 8px;font-size:12px;color:#d6dae2}
.el-schip b{color:${ACCENT};font-weight:600}
.el-schip span.rm{cursor:pointer;color:#8a94a6;padding:0 3px}
.el-schip span.rm:hover{color:#fff}
input.el-inp{background:#202734;border:1px solid #2d3646;color:#c9d2e2;border-radius:6px;padding:4px 9px;font-size:12px;min-width:170px}
`;
    document.head.appendChild(s);
}

// ---------------- 面板 ----------------

let PANEL = null;

function closePanel() {
    if (PANEL?.mask) PANEL.mask.remove();
    PANEL = null;
}

function curMode(node) {
    const m = getV(node, "模式", "单张编辑");
    return MODE_MAX[m] ? m : "单张编辑";
}
function curIds(node) {
    return parseIds(getV(node, "表情", ""));
}

function defaultIds(mode) {
    const d = LIB?.defaults || {};
    if (mode === "单张编辑") return d.single || ["smile_soft"];
    if (mode === "四宫格 2×2") return d.grid || ["smile_soft", "surprised", "angry", "shy"];
    return d.sheet || ["neutral", "smile_soft", "laugh", "angry", "surprised", "wink_tongue"];
}

function writeIds(node, ids) {
    const max = MODE_MAX[curMode(node)] || 1;
    const out = ids.slice(0, max);
    setW(node, "表情", out.join(","));
    return out;
}

function ensurePanel(node) {
    if (PANEL) { PANEL.node = node; renderAll(node); return PANEL; }
    injectCSS();
    const mask = el("div"); mask.id = "el-mask";
    const panel = el("div"); panel.id = "el-panel";
    mask.appendChild(panel);
    document.body.appendChild(mask);

    const head = el("div", "el-head");
    head.appendChild(el("div", "el-title", "表情手选 · ExprLab"));
    const sub = el("div", "el-sub", "点卡片选表情 → 右侧实时出编辑指令");
    head.appendChild(sub);
    const reload = el("button", "el-btn ghost", "↻ 重读库");
    reload.onclick = async () => {
        await fetch(`${API}/reload`);
        LIB = null; LOADING = null;
        await lib();
        renderAll(node);
        sub.textContent = `库已重读 · ${LIB?.meta?.count ?? 0} 条`;
    };
    head.appendChild(reload);
    const x = el("button", "el-x", "关闭 ✕");
    x.onclick = closePanel;
    head.appendChild(x);
    panel.appendChild(head);

    const body = el("div", "el-body");
    const left = el("div", "el-left");
    const right = el("div", "el-right");
    body.appendChild(left); body.appendChild(right);
    panel.appendChild(body);

    mask.addEventListener("mousedown", (e) => { if (e.target === mask) closePanel(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") closePanel(); });

    PANEL = { mask, panel, left, right, node, sub };
    renderAll(node);
    return PANEL;
}

function renderAll(node) {
    if (!PANEL || !node) return;
    renderLeft(node);
    renderRight(node);
}

function renderLeft(node) {
    const L = PANEL.left;
    L.innerHTML = "";
    const mode = curMode(node);
    const ids = curIds(node);
    const max = MODE_MAX[mode] || 1;
    if (!LIB) { L.appendChild(el("div", "el-empty", "正在加载表情库…")); return; }

    // 模式 chips（写回节点「模式」）
    const r0 = el("div", "el-row");
    r0.appendChild(el("span", "el-lab", "模式"));
    for (const m of (LIB.modes || Object.keys(MODE_MAX))) {
        const c = el("div", "el-chip" + (mode === m ? " on" : ""), `${m}（${MODE_MAX[m] || 1}）`);
        c.title = MODE_DESC[m] || "";
        c.onclick = () => {
            if (curMode(node) === m) return;
            setW(node, "模式", m);
            // 换模式：旧选择保留前 N 个；若为空就装默认组合
            let next = parseIds(getV(node, "表情", ""));
            if (!next.length) next = defaultIds(m);
            writeIds(node, next);
            renderAll(node);
        };
        r0.appendChild(c);
    }
    L.appendChild(r0);

    const desc = el("div", "el-lab", MODE_DESC[mode] || "");
    desc.style.marginBottom = "8px";
    L.appendChild(desc);

    // 分组 chips + 搜索 + 按钮
    const selIds = new Set(ids);
    const r1 = el("div", "el-row");
    r1.appendChild(el("span", "el-lab", "分组"));
    const groups = ["全部", ...(LIB.groups || [])];
    const counts = {};
    for (const it of LIB.items) counts[it.group] = (counts[it.group] || 0) + 1;
    for (const g of groups) {
        const c = el("div", "el-chip" + (STATE.group === g ? " on" : ""), g === "全部" ? `全部 ${LIB.items.length}` : `${g} ${counts[g] || 0}`);
        c.onclick = () => { STATE.group = g; renderLeft(node); };
        r1.appendChild(c);
    }
    const inp = el("input", "el-inp");
    inp.placeholder = "搜表情名 / 描述词";
    inp.value = STATE.keyword;
    inp.oninput = () => { STATE.keyword = inp.value; renderCards(node); };
    r1.appendChild(inp);

    const rand = el("button", "el-btn ghost", "🎲 随机");
    rand.title = mode === "单张编辑" ? "随机挑一个表情" : `随机挑 ${max} 个不同表情`;
    rand.onclick = () => {
        const pool = filtered().map((x) => x.id);
        if (!pool.length) return;
        const out = [];
        const copy = pool.slice();
        while (out.length < Math.min(max, copy.length)) {
            out.push(copy.splice(Math.floor(Math.random() * copy.length), 1)[0]);
        }
        writeIds(node, out);
        renderAll(node);
    };
    r1.appendChild(rand);

    const dflt = el("button", "el-btn ghost", "用默认组合");
    dflt.onclick = () => { writeIds(node, defaultIds(mode)); renderAll(node); };
    r1.appendChild(dflt);

    const clr = el("button", "el-btn ghost", "✕ 清空（按种子随机）");
    clr.title = "清空后节点按「随机种子」自己抽（适合批量连发时让每支自动换表情）";
    clr.onclick = () => { setW(node, "表情", ""); renderAll(node); };
    r1.appendChild(clr);
    L.appendChild(r1);

    const tip = el("div", "el-lab", `已选 ${ids.filter((i) => itemOf(i)).length}/${max}` +
        (ids.length ? "" : " · 未选 → 运行时按种子随机"));
    tip.style.marginBottom = "6px";
    L.appendChild(tip);

    const grid = el("div", "el-grid");
    grid.id = "el-grid";
    L.appendChild(grid);
    renderCards(node);
}

const STATE = { group: "全部", keyword: "" };

function filtered() {
    const kw = STATE.keyword.trim().toLowerCase();
    return (LIB?.items || []).filter((it) => {
        if (STATE.group !== "全部" && it.group !== STATE.group) return false;
        if (kw) {
            const hay = (it.id + " " + it.cn + " " + (it.sheet || "") + " " + (it.detail || "")).toLowerCase();
            if (!hay.includes(kw)) return false;
        }
        return true;
    });
}

function toggle(node, id) {
    const mode = curMode(node);
    const max = MODE_MAX[mode] || 1;
    let ids = curIds(node);
    if (mode === "单张编辑") {
        ids = [id];
    } else if (ids.includes(id)) {
        ids = ids.filter((x) => x !== id);
    } else {
        ids.push(id);
        while (ids.length > max) ids.shift();
    }
    writeIds(node, ids);
    renderAll(node);
}

function renderCards(node) {
    const grid = PANEL.left.querySelector("#el-grid");
    if (!grid) return;
    grid.innerHTML = "";
    const list = filtered();
    if (!list.length) { grid.appendChild(el("div", "el-empty", "没有符合条件的表情")); return; }
    const mode = curMode(node);
    const ids = curIds(node);
    for (const it of list) {
        const idx = ids.indexOf(it.id);
        const c = el("div", "el-card" + (idx >= 0 ? " on" : ""));
        const im = document.createElement("img");
        im.loading = "lazy";
        im.src = `${API}/thumb/${it.id}.jpg`;
        im.alt = it.cn;
        im.onerror = () => { im.style.display = "none"; };
        c.appendChild(im);
        const cap = el("div", "cap");
        cap.appendChild(el("div", "t", it.cn));
        cap.appendChild(el("div", "g", `${it.group} · ${it.id}`));
        c.appendChild(cap);
        if (mode !== "单张编辑") {
            const num = el("div", "el-num", String(idx + 1));
            c.appendChild(num);
        }
        c.title = `${it.cn}（${it.id}）\n${it.detail || ""}`;
        c.onclick = () => toggle(node, it.id);
        grid.appendChild(c);
    }
}

async function renderRight(node) {
    const R = PANEL.right;
    R.innerHTML = "";
    const mode = curMode(node);
    const ids = curIds(node);
    const max = MODE_MAX[mode] || 1;

    R.appendChild(el("div", "el-sec", "已选表情"));
    if (!ids.length) {
        R.appendChild(el("div", "el-empty", "未选 → 节点按「随机种子」自动抽" + (max > 1 ? ` ${max} 个` : "")));
    } else {
        const wrap = el("div", "el-sel");
        ids.forEach((id, i) => {
            const it = itemOf(id);
            const chip = el("div", "el-schip");
            chip.appendChild(el("b", null, max > 1 ? String(i + 1) : ""));
            chip.appendChild(el("span", null, it ? it.cn : id));
            const rm = el("span", "rm", "✕");
            rm.onclick = () => {
                writeIds(node, curIds(node).filter((x) => x !== id));
                renderAll(node);
            };
            chip.appendChild(rm);
            wrap.appendChild(chip);
        });
        R.appendChild(wrap);
    }

    R.appendChild(el("div", "el-sec", "生成的编辑指令"));
    const out = el("div", "el-box", "拼装中…");
    out.id = "el-out";
    R.appendChild(out);
    const note = el("div", "el-note");
    R.appendChild(note);

    const bar = el("div", "el-row");
    const copy = el("button", "el-btn", "复制指令");
    copy.onclick = async () => {
        const txt = out.textContent || "";
        try { await navigator.clipboard.writeText(txt); copy.textContent = "已复制 ✓"; }
        catch { copy.textContent = "复制失败，手动选"; }
        setTimeout(() => (copy.textContent = "复制指令"), 1400);
    };
    bar.appendChild(copy);
    const wake = el("button", "el-btn ghost", "写回节点并刷新");
    wake.onclick = () => { writeIds(node, curIds(node)); renderAll(node); };
    bar.appendChild(wake);
    R.appendChild(bar);

    // 实时预览
    const q = new URLSearchParams({
        mode,
        ids: ids.join(","),
        lock: getV(node, "保留句", ""),
        prefix: getV(node, "前缀", ""),
        seed: String(getV(node, "随机种子", 0)),
    });
    try {
        const d = await (await fetch(`${API}/build?${q}`)).json();
        out.textContent = d.text || d.error || "（空）";
        const meta = d.meta || {};
        note.textContent = `${meta.chars || 0} 字` + (meta.auto_random ? " · 未选：按种子随机" : "") +
            `\n${(d.report || "").split("\n").pop() || ""}`;
    } catch (e) {
        out.textContent = "取指令失败：" + e;
    }
}

// ---------------- 挂到节点 ----------------

function hideWidgets(node) {
    // 不要改 w.type！否则前端存盘时会把该控件整条丢掉。
    for (const w of node.widgets || []) {
        if (!HIDDEN.includes(w.name)) continue;
        w.hidden = true;
        if (w.options && typeof w.options === "object") w.options.hidden = true;
        w.computeSize = () => [0, -4];
        w.draw = () => {};
        if (w.element) w.element.style.display = "none";
        if (w.inputEl) w.inputEl.style.display = "none";
    }
    const h = (node.widgets?.length || 0) * 26 + 84;
    node.setSize?.([node.size?.[0] || 340, Math.min(h, 240)]);
}

app.registerExtension({
    name: "ExprLab.Panel",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== NODE_NAME) return;

        const onCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            onCreated?.apply(this, arguments);
            const node = this;
            hideWidgets(node);

            const btn = node.addWidget("button", BTN_LABEL, null, () => ensurePanel(node));
            btn.serialize = false;

            // 节点体上显示当前选择
            node.onDrawForeground = function (ctx) {
                if (this.flags?.collapsed) return;
                const mode = curMode(this);
                const ids = curIds(this);
                const names = ids.map((id) => (itemOf(id)?.cn || id));
                let txt;
                if (!names.length) txt = `${mode} · 未选（按种子随机）`;
                else if (mode === "单张编辑") txt = `表情：${names[0]}`;
                else txt = `${mode.replace(/（.*?）/g, "")}：${names.join(" / ")}`;
                if (txt.length > 34) txt = txt.slice(0, 33) + "…";
                ctx.save();
                ctx.font = "12px system-ui";
                ctx.fillStyle = "#c9a0b8";
                ctx.fillText(txt, 10, this.size[1] - 10);
                ctx.restore();
            };

            lib().then(() => { if (PANEL?.node === node) renderAll(node); });
        };

        const onRemoved = nodeType.prototype.onRemoved;
        nodeType.prototype.onRemoved = function () {
            if (PANEL?.node === this) closePanel();
            onRemoved?.apply(this, arguments);
        };
    },
});
