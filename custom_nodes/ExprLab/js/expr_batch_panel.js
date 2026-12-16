/*
 * ExprLab 批量面板 —— 「★ 表情多选 · 4/8连发」节点（ExprLabBatch）。
 *
 * 交互：
 *   · 顶部选「张数」：4 张 / 8 张（写回节点「张数」widget）
 *   · 点卡片往槽位里放表情（编号 1..N 就是分支 1..N）；再点一次移除
 *   · 右侧列槽位 / 实时预览每个槽位生成的编辑指令
 *   · 「🎲 随机填满」「推荐组合」「清空」
 * 槽位写回节点「表情1..表情8」widget（值 = 『温柔微笑 · smile_soft』|『🎲 随机』|『（未选）』），
 * 节点本体只显示张数/种子/保留句/前缀，8 个槽位控件由面板管理（隐藏）。
 */
import { app } from "../../scripts/app.js";

const NODE_NAME = "ExprLabBatch";
const SLOT_WIDGETS = Array.from({ length: 8 }, (_, i) => `表情${i + 1}`);
const BTN_LABEL = "⚙ 打开表情多选面板";
const HIDE_ON_CANVAS = [...SLOT_WIDGETS];
const API = "/exprlab";
const ACCENT = "#d9789f";
const EMPTY = "（未选）";
const RANDOM = "🎲 随机";
const MARKS = ["①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧"];
const COUNTS = ["4 张", "8 张"];
const REC4 = ["smile_soft", "laugh", "surprised", "shy"];
const REC8 = ["smile_soft", "laugh", "surprised", "shy", "angry", "sulk", "wink", "yawn"];

let LIB = null;
let LOADING = null;
let PANEL = null;
const STATE = { group: "全部", keyword: "", preview: 0 };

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

const itemOf = (id) => (LIB?.items || []).find((x) => x.id === id);
const choiceOf = (it) => `${it.cn} · ${it.id}`;

function curCount(node) {
    return String(getV(node, "张数", "4 张")).includes("8") ? 8 : 4;
}

/** 读 8 个槽位：null（未选） | {rand:true} | {id} */
function readSlots(node) {
    return SLOT_WIDGETS.map((name) => {
        const v = String(getV(node, name, EMPTY) || "").trim();
        if (!v || v === EMPTY) return null;
        if (v === RANDOM || v.startsWith("🎲")) return { rand: true };
        const it = (LIB?.items || []).find((x) => choiceOf(x) === v || x.id === v || x.cn === v);
        return it ? { id: it.id } : null;
    });
}

function writeSlots(node, slots) {
    for (let i = 0; i < 8; i++) {
        const s = slots[i];
        let val = EMPTY;
        if (s?.rand) val = RANDOM;
        else if (s?.id) {
            const it = itemOf(s.id);
            val = it ? choiceOf(it) : EMPTY;
        }
        setW(node, SLOT_WIDGETS[i], val);
    }
}

const slotLabel = (s) => (!s ? "（跳过）" : s.rand ? "🎲 随机" : (itemOf(s.id)?.cn || s.id));

// ---------------- 样式 ----------------

function injectCSS() {
    if (document.getElementById("elb-css")) return;
    const s = document.createElement("style");
    s.id = "elb-css";
    s.textContent = `
#elb-mask{position:fixed;inset:0;background:rgba(0,0,0,.62);z-index:10050;display:flex;align-items:center;justify-content:center;font:13px/1.5 system-ui,"Segoe UI",sans-serif}
#elb-panel{width:90vw;height:88vh;max-width:1660px;background:#171b22;color:#d6dae2;border:1px solid #2b3240;border-radius:12px;display:flex;flex-direction:column;overflow:hidden;box-shadow:0 18px 60px rgba(0,0,0,.6)}
.elb-head{display:flex;align-items:center;gap:10px;padding:10px 14px;border-bottom:1px solid #262c38;flex:none}
.elb-title{font-weight:600;color:#eaf0ff;margin-right:6px}
.elb-sub{color:#7c8698;font-size:12px}
.elb-x{margin-left:auto;background:#232a36;border:1px solid #313a4a;color:#c9d2e2;border-radius:6px;padding:4px 10px;cursor:pointer}
.elb-x:hover{background:#2c3543}
.elb-body{flex:1;display:flex;min-height:0}
.elb-left{flex:1;display:flex;flex-direction:column;min-width:0;padding:10px 8px 10px 14px}
.elb-right{width:430px;flex:none;border-left:1px solid #262c38;padding:12px 14px;overflow:auto;display:flex;flex-direction:column;gap:10px}
.elb-row{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:6px}
.elb-lab{color:#7c8698;font-size:12px;margin-right:2px}
.elb-chip{background:#202734;border:1px solid #2d3646;color:#b9c3d4;border-radius:14px;padding:3px 11px;cursor:pointer;font-size:12px;white-space:nowrap}
.elb-chip:hover{border-color:${ACCENT};color:#e6eeff}
.elb-chip.on{background:${ACCENT};border-color:${ACCENT};color:#fff}
.elb-grid{flex:1;overflow:auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(128px,1fr));gap:10px;padding:4px 6px 20px 0;align-content:start}
.elb-card{background:#1d232e;border:1px solid #2b3341;border-radius:9px;overflow:hidden;cursor:pointer;position:relative;transition:.12s}
.elb-card:hover{border-color:#5b7ab0;background:#222a37}
.elb-card.on{border-color:${ACCENT};box-shadow:0 0 0 2px ${ACCENT} inset;background:#2a2030}
.elb-card.off{opacity:.55}
.elb-card img{display:block;width:100%;aspect-ratio:2/3;object-fit:cover;background:#10141a}
.elb-card .cap{padding:5px 7px 6px}
.elb-card .t{color:#e6ecf7;font-size:12px;line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.elb-card .g{color:#7b8698;font-size:10px;margin-top:2px}
.elb-num{position:absolute;top:5px;left:5px;min-width:20px;height:20px;line-height:20px;text-align:center;border-radius:10px;background:${ACCENT};color:#fff;font-size:11px;font-weight:600;padding:0 4px;display:none}
.elb-card.on .elb-num{display:block}
.elb-rowauto{position:absolute;top:5px;right:5px;background:#3a3345;color:#ffd7a1;border-radius:8px;font-size:10px;padding:1px 5px}
.elb-sec{color:#8b96a9;font-size:11px;letter-spacing:.06em;text-transform:uppercase;margin:2px 0 4px}
.elb-box{background:#12161d;border:1px solid #262d39;border-radius:8px;padding:9px 10px;font-size:12px;line-height:1.65;color:#cfd7e4;white-space:pre-wrap;word-break:break-word;max-height:300px;overflow:auto}
.elb-btn{background:${ACCENT};border:0;color:#fff;border-radius:7px;padding:7px 12px;cursor:pointer;font-size:12px}
.elb-btn.ghost{background:#232a36;border:1px solid #313a4a;color:#c9d2e2}
.elb-btn:hover{filter:brightness(1.1)}
.elb-empty{color:#69737f;font-size:12px;padding:10px}
.elb-note{color:#ffb454;font-size:11px;white-space:pre-wrap}
input.elb-inp{background:#202734;border:1px solid #2d3646;color:#c9d2e2;border-radius:6px;padding:4px 9px;font-size:12px;min-width:160px}
.elb-slot{display:flex;align-items:center;gap:7px;background:#1c222d;border:1px solid #2a3240;border-radius:8px;padding:5px 8px;font-size:12px;cursor:pointer;margin-bottom:4px}
.elb-slot:hover{border-color:#5b7ab0}
.elb-slot.on{border-color:${ACCENT};background:#2a2030}
.elb-slot .mk{color:${ACCENT};font-weight:700;width:16px;flex:none}
.elb-slot .nm{flex:1;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.elb-slot .nm.skip{color:#7b8698}
.elb-slot .nm.rand{color:#ffd7a1}
.elb-slot .rm{color:#8a94a6;padding:0 3px}
.elb-slot .rm:hover{color:#fff}
`;
    document.head.appendChild(s);
}

// ---------------- 面板 ----------------

function closePanel() {
    if (PANEL?.mask) PANEL.mask.remove();
    PANEL = null;
}

function ensurePanel(node) {
    if (PANEL) { PANEL.node = node; renderAll(node); return PANEL; }
    injectCSS();
    const mask = el("div"); mask.id = "elb-mask";
    const panel = el("div"); panel.id = "elb-panel";
    mask.appendChild(panel);
    document.body.appendChild(mask);

    const head = el("div", "elb-head");
    head.appendChild(el("div", "elb-title", "表情多选 · 4/8连发 · ExprLab"));
    const sub = el("div", "elb-sub", "选张数 → 点卡片放表情 → 右侧预览 → 关面板 Run");
    head.appendChild(sub);
    const reload = el("button", "elb-btn ghost", "↻ 重读库");
    reload.onclick = async () => {
        await fetch(`${API}/reload`);
        LIB = null; LOADING = null;
        await lib();
        renderAll(node);
        sub.textContent = `库已重读 · ${LIB?.meta?.count ?? 0} 条`;
    };
    head.appendChild(reload);
    const x = el("button", "elb-x", "关闭 ✕");
    x.onclick = closePanel;
    head.appendChild(x);
    panel.appendChild(head);

    const body = el("div", "elb-body");
    const left = el("div", "elb-left");
    const right = el("div", "elb-right");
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

// ---------------- 槽位操作 ----------------

function setCount(node, v) {
    if (curCount(node) === (v.includes("8") ? 8 : 4) && String(getV(node, "张数", "")) === v) return;
    setW(node, "张数", v);
    const n = v.includes("8") ? 8 : 4;
    const slots = readSlots(node);
    if (n === 8) {
        // 4 → 8：空槽位用推荐 8 连发补齐，省得再点一遍
        const rec = REC8.map((id) => ({ id }));
        let filled = false;
        for (let i = 4; i < 8; i++) {
            if (!slots[i]) {
                const r = rec[i] || null;
                if (r && !slots.slice(0, i).some((s) => s && s.id === r.id)) { slots[i] = r; filled = true; }
            }
        }
        if (filled) writeSlots(node, slots);
    }
    renderAll(node);
}

function toggleCard(node, id) {
    const n = curCount(node);
    const all = readSlots(node);
    const active = all.slice(0, n);
    const at = active.findIndex((s) => s && s.id === id);
    if (at >= 0) {
        active[at] = null;
    } else {
        const empty = active.findIndex((s) => !s);
        if (empty >= 0) active[empty] = { id };
        else { active.shift(); active.push({ id }); }
    }
    const next = active.concat(all.slice(n));
    while (next.length < 8) next.push(null);
    writeSlots(node, next.slice(0, 8));
    renderAll(node);
}

function randomFill(node) {
    const n = curCount(node);
    const all = readSlots(node);
    const pool = (filtered().length ? filtered() : (LIB?.items || [])).map((x) => x.id);
    if (!pool.length) return;
    const copy = pool.slice();
    const active = [];
    for (let i = 0; i < n; i++) {
        if (!copy.length) break;
        active.push({ id: copy.splice(Math.floor(Math.random() * copy.length), 1)[0] });
    }
    const next = active.concat(all.slice(n));
    while (next.length < 8) next.push(null);
    writeSlots(node, next.slice(0, 8));
    renderAll(node);
}

function presetFill(node) {
    const n = curCount(node);
    const ids = n === 8 ? REC8 : REC4;
    const next = ids.filter((x) => itemOf(x)).map((id) => ({ id }));
    while (next.length < 8) next.push(null);
    writeSlots(node, next.slice(0, 8));
    renderAll(node);
}

function clearAll(node) {
    writeSlots(node, [null, null, null, null, null, null, null, null]);
    renderAll(node);
}

// ---------------- 左侧：张数 + 卡片 ----------------

function renderLeft(node) {
    const L = PANEL.left;
    L.innerHTML = "";
    if (!LIB) { L.appendChild(el("div", "elb-empty", "正在加载表情库…")); return; }
    const n = curCount(node);
    const all = readSlots(node);
    const active = all.slice(0, n);

    // 张数 chips
    const r0 = el("div", "elb-row");
    r0.appendChild(el("span", "elb-lab", "生成张数"));
    for (const c of COUNTS) {
        const on = c.includes("8") ? n === 8 : n === 4;
        const chip = el("div", "elb-chip" + (on ? " on" : ""), c === "4 张" ? "4 张（分支 1-4）" : "8 张（分支 1-8）");
        chip.onclick = () => setCount(node, c);
        r0.appendChild(chip);
    }
    const tip0 = el("span", "elb-lab",
        n === 4 ? "只跑槽位①-④；⑤-⑧不生成" : "槽位①-⑧全开");
    tip0.style.marginLeft = "8px";
    r0.appendChild(tip0);
    L.appendChild(r0);

    // 分组 + 搜索 + 按钮
    const r1 = el("div", "elb-row");
    r1.appendChild(el("span", "elb-lab", "分组"));
    const groups = ["全部", ...(LIB.groups || [])];
    const counts = {};
    for (const it of LIB.items) counts[it.group] = (counts[it.group] || 0) + 1;
    for (const g of groups) {
        const c = el("div", "elb-chip" + (STATE.group === g ? " on" : ""),
            g === "全部" ? `全部 ${LIB.items.length}` : `${g} ${counts[g] || 0}`);
        c.onclick = () => { STATE.group = g; renderLeft(node); };
        r1.appendChild(c);
    }
    const inp = el("input", "elb-inp");
    inp.placeholder = "搜表情名 / 描述词";
    inp.value = STATE.keyword;
    inp.oninput = () => { STATE.keyword = inp.value; renderCards(node); };
    r1.appendChild(inp);
    const rand = el("button", "elb-btn ghost", "🎲 随机填满");
    rand.title = `把槽位 1-${n} 随机填满（不重复）`;
    rand.onclick = () => randomFill(node);
    r1.appendChild(rand);
    const rec = el("button", "elb-btn ghost", "推荐组合");
    rec.onclick = () => presetFill(node);
    r1.appendChild(rec);
    const clr = el("button", "elb-btn ghost", "✕ 清空");
    clr.onclick = () => clearAll(node);
    r1.appendChild(clr);
    L.appendChild(r1);

    const picked = active.filter((s) => s).length;
    const tip = el("div", "elb-lab", `已选 ${picked}/${n}` +
        ` · 每个槽位对应一条生成分支，未选的槽位直接跳过（不出图、不耗时）`);
    tip.style.marginBottom = "6px";
    L.appendChild(tip);

    const grid = el("div", "elb-grid");
    grid.id = "elb-grid";
    L.appendChild(grid);
    renderCards(node);
}

function renderCards(node) {
    const grid = PANEL.left.querySelector("#elb-grid");
    if (!grid) return;
    grid.innerHTML = "";
    const list = filtered();
    if (!list.length) { grid.appendChild(el("div", "elb-empty", "没有符合条件的表情")); return; }
    const n = curCount(node);
    const active = readSlots(node).slice(0, n);
    for (const it of list) {
        const idx = active.findIndex((s) => s && s.id === it.id);
        const c = el("div", "elb-card" + (idx >= 0 ? " on" : ""));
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
        if (idx >= 0) c.appendChild(el("div", "elb-num", MARKS[idx]));
        c.title = `${it.cn}（${it.id}）\n${it.detail || ""}\n点击：放入下一个空槽位 / 再点移除`;
        c.onclick = () => toggleCard(node, it.id);
        grid.appendChild(c);
    }
}

// ---------------- 右侧：槽位列表 + 预览 ----------------

async function renderRight(node) {
    const R = PANEL.right;
    R.innerHTML = "";
    const n = curCount(node);
    const all = readSlots(node);

    R.appendChild(el("div", "elb-sec", "槽位（= 生成分支 1-8）"));
    if (STATE.preview >= n) STATE.preview = 0;
    for (let i = 0; i < 8; i++) {
        const on = i < n;
        const s = all[i];
        const row = el("div", "elb-slot" + (on && STATE.preview === i ? " on" : ""));
        if (!on) row.style.opacity = ".4";
        row.appendChild(el("span", "mk", MARKS[i]));
        const label = !on ? "（4 张模式：不生成）" : slotLabel(s);
        const cls = !on || !s ? "nm skip" : s.rand ? "nm rand" : "nm";
        row.appendChild(el("span", cls, label));
        if (on) {
            const rm = el("span", "rm", "✕");
            rm.title = "清空该槽位（该分支跳过）";
            rm.onclick = (e) => {
                e.stopPropagation();
                const next = all.slice();
                next[i] = null;
                writeSlots(node, next);
                renderAll(node);
            };
            row.appendChild(rm);
            row.onclick = () => { STATE.preview = i; renderRight(node); };
        }
        R.appendChild(row);
    }
    const add = el("div", "elb-row");
    const rnd = el("button", "elb-btn ghost", "🎲 随机填满");
    rnd.onclick = () => randomFill(node);
    add.appendChild(rnd);
    const rec = el("button", "elb-btn ghost", "推荐组合");
    rec.onclick = () => presetFill(node);
    add.appendChild(rec);
    R.appendChild(add);

    R.appendChild(el("div", "elb-sec", `槽位 ${MARKS[STATE.preview]} 的编辑指令预览`));
    const box = el("div", "elb-box", "拼装中…");
    box.id = "elb-out";
    R.appendChild(box);
    const note = el("div", "elb-note");
    R.appendChild(note);

    const bar = el("div", "elb-row");
    const copy = el("button", "elb-btn", "复制该槽位指令");
    copy.onclick = async () => {
        try { await navigator.clipboard.writeText(box.textContent || ""); copy.textContent = "已复制 ✓"; }
        catch { copy.textContent = "复制失败"; }
        setTimeout(() => (copy.textContent = "复制该槽位指令"), 1400);
    };
    bar.appendChild(copy);
    const wake = el("button", "elb-btn ghost", "写回节点并刷新");
    wake.onclick = () => { writeSlots(node, readSlots(node)); renderAll(node); };
    bar.appendChild(wake);
    R.appendChild(bar);

    // 实时预览（与节点内 build_batch 同一套逻辑）
    const q = new URLSearchParams({
        count: getV(node, "张数", "4 张"),
        slots: SLOT_WIDGETS.map((w) => String(getV(node, w, EMPTY) || "")).join("|"),
        lock: getV(node, "保留句", ""),
        prefix: getV(node, "前缀", ""),
        seed: String(getV(node, "随机种子", 0)),
    });
    try {
        const d = await (await fetch(`${API}/batch_build?${q}`)).json();
        if (d.error) { box.textContent = "错误：" + d.error; return; }
        const row = (d.slots || [])[STATE.preview];
        if (!row || !row.on) {
            box.textContent = "（该槽位未选 / 不生成 → 对应分支会被跳过）";
            note.textContent = (d.report || "").split("\n")[0] || "";
        } else {
            box.textContent = row.text || "（空）";
            note.textContent = `${row.cn}（${row.id}）· ${(row.text || "").length} 字\n` +
                ((d.report || "").split("\n")[1] || "");
        }
    } catch (e) {
        box.textContent = "取指令失败：" + e;
    }
}

// ---------------- 挂到节点 ----------------

function hideWidgets(node) {
    for (const w of node.widgets || []) {
        if (!HIDE_ON_CANVAS.includes(w.name)) continue;
        w.hidden = true;
        if (w.options && typeof w.options === "object") w.options.hidden = true;
        w.computeSize = () => [0, -4];
        w.draw = () => {};
        if (w.element) w.element.style.display = "none";
        if (w.inputEl) w.inputEl.style.display = "none";
    }
    node.setSize?.([Math.max(node.size?.[0] || 360, 380), Math.min((node.widgets?.length || 0) * 24 + 70, 300)]);
}

app.registerExtension({
    name: "ExprLab.BatchPanel",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== NODE_NAME) return;

        const onCreated = nodeType.prototype.onNodeCreated;
        nodeType.prototype.onNodeCreated = function () {
            onCreated?.apply(this, arguments);
            const node = this;
            hideWidgets(node);

            const btn = node.addWidget("button", BTN_LABEL, null, () => ensurePanel(node));
            btn.serialize = false;

            node.onDrawForeground = function (ctx) {
                if (this.flags?.collapsed) return;
                const n = curCount(this);
                const slots = readSlots(this).slice(0, n);
                const names = slots.map((s) => (!s ? "—" : s.rand ? "🎲" : (itemOf(s.id)?.cn || s.id)));
                let txt = `${n} 张：` + names.join(" / ");
                if (txt.length > 46) txt = txt.slice(0, 45) + "…";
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
