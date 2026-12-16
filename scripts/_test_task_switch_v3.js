const fs = require("fs");
const _fns = new Function(fs.readFileSync("_labhub_funcs3.js", "utf8") + "\nreturn {applyTaskForStyle, TASK_CLAUSE_REAL, TASK_CLAUSE_ANIME, TASK_CLAUSE_GUOFENG, TASK_CLAUSE_IDOL, DUO_STYLE_PHRASES};")();
const { applyTaskForStyle, TASK_CLAUSE_REAL, TASK_CLAUSE_ANIME, TASK_CLAUSE_GUOFENG, TASK_CLAUSE_IDOL, DUO_STYLE_PHRASES } = _fns;
function mk(task){ return { "1": { inputs: { value: task } } }; }
const V = (p) => p["1"].inputs.value;
let fails = 0;
function ok(cond, msg){ if(!cond){ console.log("FAIL:", msg); fails++; } else console.log("ok:", msg); }

// ---- 单人 TASK（从动漫起步）----
const singleAnime = 'TASK: 6) "The subject must always be drawn as a single 2D anime illustration: the character and the entire background are drawn in 2D anime style (anime face proportions, anime eyes, painted anime background art), never a real person, photograph or photorealistic background, and the main character is the only person in the frame."';
const p = mk(singleAnime);
applyTaskForStyle(p, "真人·国风");
let v = V(p);
ok(v.includes(TASK_CLAUSE_REAL), "国风→REAL clause");
ok(v.includes("REAL-PHOTO SCENE RULE"), "国风→REAL scene rule");
ok(v.includes("EAST ASIAN LOOK"), "国风→EA rule");
ok(!v.includes("2D anime illustration"), "国风→anime clause removed");
applyTaskForStyle(p, "真人·旧版偶像感");
v = V(p);
ok(v.includes(TASK_CLAUSE_IDOL), "偶像感→IDOL clause");
ok(v.includes("SEMI-REALISTIC SCENE RULE") && !v.includes("REAL-PHOTO SCENE RULE"), "偶像感→scene rule swapped");
ok(v.includes("EAST ASIAN LOOK"), "偶像感→EA rule");
ok((v.match(/EAST ASIAN LOOK/g)||[]).length === 1, "偶像感→single EA rule");
ok((v.match(/SCENE RULE/g)||[]).length === 1, "偶像感→single scene rule");
applyTaskForStyle(p, "二次元");
v = V(p);
ok(v.includes(TASK_CLAUSE_ANIME), "back→ANIME clause");
ok(!v.includes("SCENE RULE") && !v.includes("EAST ASIAN LOOK"), "back→rules stripped");
ok(v === singleAnime.replace(TASK_CLAUSE_ANIME.replace(/^The whole image must be a single /, "The subject must always be drawn as a single "), TASK_CLAUSE_ANIME), "back→identical to upgraded original");
applyTaskForStyle(p, "真人·时尚杂志");
ok(V(p).includes(TASK_CLAUSE_REAL) && V(p).includes("REAL-PHOTO SCENE RULE"), "时尚杂志→REAL works");

// ---- 双人 TASK（从动漫起步）----
const duoAnime = 'TASK: 2) "the TWO-PERSON illustration" "two adult anime characters" "drawn in the medium named in your style note (never the words \"this file\"; never real people or photographs)" "The subject must always be drawn as a single 2D anime illustration, and the main character is the only person in the frame."';
for (const [lbl, idx] of [["真人·国风",1],["真人·旧版偶像感",2],["真人·时尚杂志",1]]) {
  const q = mk(duoAnime);
  applyTaskForStyle(q, lbl);
  const w = V(q);
  ok(w.includes(DUO_STYLE_PHRASES[0][idx]), lbl+" duo phrase1");
  ok(w.includes(DUO_STYLE_PHRASES[1][idx]), lbl+" duo phrase2");
  ok(w.includes(DUO_STYLE_PHRASES[2][idx]), lbl+" duo phrase3");
  ok(!w.includes(DUO_STYLE_PHRASES[0][0]) && !w.includes(DUO_STYLE_PHRASES[1][0]) && !w.includes(DUO_STYLE_PHRASES[2][0]), lbl+" duo no anime left");
  applyTaskForStyle(q, "国风");
  const back = V(q);
  ok(back.includes(DUO_STYLE_PHRASES[0][0]) && back.includes(DUO_STYLE_PHRASES[1][0]) && back.includes(DUO_STYLE_PHRASES[2][0]), lbl+" duo→国风 back anime phrases");
  ok(back.includes(TASK_CLAUSE_GUOFENG), lbl+" duo→国风 GUOFENG clause");
  ok(!back.includes("SCENE RULE") && !back.includes("EAST ASIAN LOOK"), lbl+" duo→国风 rules stripped");
}
console.log(fails ? ("FAILURES: " + fails) : "ALL PASS");
process.exit(fails ? 1 : 0);
