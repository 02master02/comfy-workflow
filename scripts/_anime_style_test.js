// 动漫系 StyleLab 画风实拍测试（双人 API 基础提示词 imgmeta_prompt.json）
// 用法: node _anime_style_test.js "<画风名>" [seed] [tag] [extraWords]
const fs = require("fs");
const path = require("path");
const COMFY = "http://127.0.0.1:8188";

async function jsonFetch(url, opt) {
  const r = await fetch(url, opt);
  const t = await r.text();
  try { return { ok: r.ok, status: r.status, data: JSON.parse(t) }; } catch (e) { return { ok: r.ok, status: r.status, data: t }; }
}

async function main() {
  const label = process.argv[2];
  const seedArg = process.argv[3] ? parseInt(process.argv[3], 10) : 12345;
  const tag = process.argv[4] || "t";
  if (!label) { console.error("usage: node _anime_style_test.js <画风> [seed] [tag]"); process.exit(2); }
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
  p["9200"] = { class_type: "StyleLabPicker", inputs: { "画风": label } };
  p["9006:9300"].inputs["索引"] = ["9200", 0];
  p["9006:9301"].inputs["索引"] = ["9200", 0];
  if (label === "日漫手绘") {
    p["9006:9337"] = {
      class_type: "LoraLoader",
      inputs: {
        lora_name: "krea2-detailed-monochrome-manga.safetensors",
        strength_model: 1.0, strength_clip: 1.0,
        model: ["9006:1142:1130", 0], clip: ["9006:1142:1131", 0],
      },
    };
    p["9006:9300"].inputs["分支23"] = ["9006:9337", 0];
    p["9006:9301"].inputs["分支23"] = ["9006:9337", 1];
  }
  const xb = p["124:114:103"].inputs;
  xb.skill_mode = "手动";
  xb.skill_name = "krea2-duo-" + label + ".txt";
  xb.temperature = 0.55;
  xb.seed = seedArg;
  p["9006:1141"].inputs.value = seedArg;
  p["9006:1152"].inputs.noise_seed = Math.floor(Math.random() * 1e15);
  const prefix = "测试/动漫风格/" + label.replace("·", "_") + "_" + tag;
  p["9005"].inputs.filename_prefix = prefix;
  console.log("submitting", label, "seed", seedArg, "skill", xb.skill_name, "prefix", prefix);
  const t0 = Date.now();
  const sub = await jsonFetch(COMFY + "/prompt", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt: p, client_id: "anime-style-test-" + Date.now() }),
  });
  if (!sub.ok || (sub.data.node_errors && Object.keys(sub.data.node_errors).length)) {
    console.error("submit failed", sub.status, JSON.stringify(sub.data).slice(0, 3000));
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
  if (st !== "success") { console.error("FAILED", st, JSON.stringify(hist.status).slice(0, 1500)); process.exit(1); }
  let rewritten = "";
  try { rewritten = hist.outputs["125"]?.text?.[0] || hist.outputs["124:114:103"]?.text?.[0] || ""; } catch (e) {}
  const imgs = hist.outputs["9005"]?.images || [];
  const outDir = path.join("out", "anime_style_gen");
  fs.mkdirSync(outDir, { recursive: true });
  const recPath = path.join(outDir, label.replace("·", "_") + "_seed" + seedArg + "_" + tag + ".json");
  fs.writeFileSync(recPath, JSON.stringify({ label, seed: seedArg, mode: tag, sec, rewritten, images: imgs }, null, 2));
  console.log("DONE", st, sec + "s", "images:", imgs.map((x) => x.filename).join(", "));
  console.log("REWRITE:", rewritten.slice(0, 700));
  console.log("REC:", recPath);
}

main().catch((e) => { console.error(e); process.exit(1); });
