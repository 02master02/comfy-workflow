// 新画风实拍测试（真人·国风 / 真人·旧版偶像感）：基于 imgmeta_prompt.json（双人 API 提示词）改造
// 用法: node _newstyle_gen_test.js "真人·国风" [seed] [lora模式: bypass | dream0.4 | dream0.55] [tag]
//       node _newstyle_gen_test.js "真人·旧版偶像感" [seed] [""] [tag]
const fs = require("fs");
const path = require("path");
const COMFY = "http://127.0.0.1:8188";

const _fns = new Function(fs.readFileSync("_labhub_funcs3.js", "utf8") +
  "\nreturn {applyTaskForStyle, TASK_CLAUSE_REAL, TASK_CLAUSE_IDOL, DUO_STYLE_PHRASES};")();
const { applyTaskForStyle } = _fns;

const BR = {
  "真人": { node: "9006:9329", lora: "krea2-Cc-MJ-影视柔光.safetensors", s: 0.6, slot: 14 },
  "真人·时尚杂志": { node: "9006:9330", lora: "krea2-editorial-magazine-fashion.safetensors", s: 0.9, slot: 15 },
  "真人·复古胶片": { node: "9006:9331", lora: "krea2-lightbox-kodak-portra-400.safetensors", s: 0.9, slot: 16 },
  "真人·暗黑电影": { node: "9006:9332", lora: "krea2-dark-fantasy-film.safetensors", s: 0.8, slot: 17 },
  "真人·奇幻写实": { node: "9006:9333", lora: "krea2-fantasy-realism.safetensors", s: 0.85, slot: 18 },
  "真人·写实油画": { node: "9006:9334", lora: "krea2-grimm-realistic-painting.safetensors", s: 0.85, slot: 19 },
  "真人·国风": { node: "9006:9335", lora: null, s: 0, slot: 20, bypass: true },
  "真人·旧版偶像感": { node: "9006:9336", lora: "krea2-Cc-MJ-影视柔光.safetensors", s: 0.6, slot: 21 },
  "真人·仙侠": { node: "9006:9337", lora: "krea2-fantasy-realism.safetensors", s: 0.6, slot: 22 },
};
const LABELS = Object.keys(BR);

async function jsonFetch(url, opt) {
  const r = await fetch(url, opt);
  const t = await r.text();
  try { return { ok: r.ok, status: r.status, data: JSON.parse(t) }; } catch (e) { return { ok: r.ok, status: r.status, data: t }; }
}

async function main() {
  const label = process.argv[2];
  const seedArg = process.argv[3] ? parseInt(process.argv[3], 10) : 12345;
  const mode = process.argv[4] || "";
  const tag = process.argv[5] || mode || "bypass";
  const eaStrength = 1.0;
  if (!BR[label]) { console.error("unknown label", label, "choices:", LABELS); process.exit(2); }
  const b = { ...BR[label] };
  let loraName = b.lora, loraS = b.s, bypass = !!b.bypass;
  if (label === "真人·国风") {
    if (mode.startsWith("dream")) {
      loraName = "Krea2_DreamWeaveHanfu.safetensors";
      loraS = parseFloat(mode.replace("dream", "")) || 0.4;
      bypass = false;
    } else { bypass = true; loraName = null; }
  }
  if (label === "真人·仙侠" && mode === "") { bypass = false; loraName = b.lora; loraS = b.s; }
  if (label === "真人·仙侠") {
    if (mode.startsWith("wlop")) {
      loraName = "wlop_c1-st4000.safetensors";
      loraS = parseFloat(mode.replace("wlop", "")) || 0.3;
      bypass = false;
    } else if (mode.startsWith("fantasy")) {
      loraName = "krea2-fantasy-realism.safetensors";
      loraS = parseFloat(mode.replace("fantasy", "")) || 0.6;
      bypass = false;
    } else { bypass = true; loraName = null; }
  }
  if (label === "真人·仙侠" && mode === "") { bypass = false; loraName = b.lora; loraS = b.s; }

  const goodWords = ["photorealistic", "live-action", "real human skin"];
  const base = JSON.parse(fs.readFileSync("imgmeta_prompt.json", "utf8"));
  delete base["9006:1304"];
  delete base["9006:1143"];
  for (const [k, v] of Object.entries(base)) {
    if (!v || !v.inputs) continue;
    for (const [ik, iv] of Object.entries(v.inputs)) {
      if (Array.isArray(iv) && iv[0] === "9006:1304") {
        if (iv[1] === 0) v.inputs[ik] = ["9006:1142:1130", 0];
        else if (iv[1] === 1) v.inputs[ik] = ["9006:1142:1131", 0];
        else v.inputs[ik] = "";
      }
      if (Array.isArray(iv) && iv[0] === "9006:1143") v.inputs[ik] = "";
    }
  }
  const p = JSON.parse(JSON.stringify(base));
  p["9200"] = { class_type: "RealStylePicker", inputs: { "画风": label } };

  p["9006:9341"] = {
    class_type: "LoraLoader",
    inputs: {
      lora_name: "hina_Krea2Turbo_asianMix_v6.0-R4.safetensors",
      strength_model: eaStrength, strength_clip: eaStrength,
      model: ["9006:1142:1130", 0], clip: ["9006:1142:1131", 0],
    },
  };
  for (const lb of LABELS) {
    const x = BR[lb];
    if (lb === label) {
      if (bypass) {
        p[x.node] = { class_type: "StyleLabBypass", inputs: { model: ["9006:9341", 0], clip: ["9006:9341", 1] } };
      } else {
        p[x.node] = {
          class_type: "LoraLoader",
          inputs: { lora_name: loraName, strength_model: loraS, strength_clip: loraS, model: ["9006:9341", 0], clip: ["9006:9341", 1] },
        };
      }
    } else if (x.bypass) {
      p[x.node] = { class_type: "StyleLabBypass", inputs: { model: ["9006:9341", 0], clip: ["9006:9341", 1] } };
    } else {
      p[x.node] = {
        class_type: "LoraLoader",
        inputs: { lora_name: x.lora, strength_model: x.s, strength_clip: x.s, model: ["9006:9341", 0], clip: ["9006:9341", 1] },
      };
    }
    p["9006:9300"].inputs["分支" + x.slot] = [x.node, 0];
    p["9006:9301"].inputs["分支" + x.slot] = [x.node, 1];
  }

  applyTaskForStyle(p, label);

  const xb = p["124:114:103"].inputs;
  xb.skill_mode = "手动";
  xb.skill_name = "krea2-duo-" + label + ".txt";
  xb.temperature = 0.35;
  xb.seed = seedArg;
  p["9006:1141"].inputs.value = seedArg;
  p["9006:1152"].inputs.noise_seed = Math.floor(Math.random() * 1e15);
  const prefix = "测试/新画风/v3_" + label.replace("·", "_") + "_" + tag;
  p["9005"].inputs.filename_prefix = prefix;
  const taskVal = Object.values(p).find((n) => n && typeof n.inputs?.value === "string" && n.inputs.value.startsWith("TASK:"))?.inputs.value || "";

  console.log("submitting", label, "seed", seedArg, "mode", bypass ? "bypass" : (loraName + "@" + loraS), "skill", xb.skill_name, "prefix", prefix);
  const t0 = Date.now();
  const sub = await jsonFetch(COMFY + "/prompt", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt: p, client_id: "newstyle-test-" + Date.now() }),
  });
  if (!sub.ok || (sub.data.node_errors && Object.keys(sub.data.node_errors).length)) {
    console.error("submit failed", sub.status, JSON.stringify(sub.data).slice(0, 4000));
    process.exit(1);
  }
  const pid = sub.data.prompt_id;
  console.log("prompt_id", pid);
  let hist = null;
  while (Date.now() - t0 < 900000) {
    await new Promise((r) => setTimeout(r, 3000));
    const h = await jsonFetch(COMFY + "/history/" + pid);
    if (h.data && h.data[pid]) {
      const e = h.data[pid];
      if (e.status?.status_str === "error" || e.status?.completed || e.outputs) { hist = e; break; }
    }
  }
  if (!hist) { console.error("timeout"); process.exit(1); }
  const st = hist.status?.status_str;
  const sec = Math.round((Date.now() - t0) / 1000);
  if (st !== "success") {
    console.error("FAILED status", st, JSON.stringify(hist.status).slice(0, 2000));
    process.exit(1);
  }
  let rewritten = "";
  try { rewritten = hist.outputs["125"]?.text?.[0] || hist.outputs["124:114:103"]?.text?.[0] || ""; } catch (e) {}
  const imgs = hist.outputs["9005"]?.images || hist.outputs["9104:9103"]?.images || [];
  const outDir = path.join("out", "newstyle_gen");
  fs.mkdirSync(outDir, { recursive: true });
  const rec = { label, seed: seedArg, mode: tag, sec, taskVal, rewritten, images: imgs };
  const recPath = path.join(outDir, label.replace("·", "_") + "_seed" + seedArg + "_" + tag + ".json");
  fs.writeFileSync(recPath, JSON.stringify(rec, null, 2));
  console.log("DONE", st, sec + "s", "images:", imgs.map((x) => x.filename).join(", "));
  console.log("REWRITE:", rewritten.slice(0, 900));
  console.log("TASK_TAIL:", taskVal.slice(-420));
  console.log("REC:", recPath);
}

main().catch((e) => { console.error(e); process.exit(1); });
