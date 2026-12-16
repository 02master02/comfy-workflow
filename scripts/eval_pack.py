# -*- coding: utf-8 -*-
"""对表情包逐个跑 eval_box.py，汇总写到 out/box/pack_eval.txt"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_expr_pack import DEFS, DEFS_B, EYE_L, EYE_R

pack = "b" if "--pack" in sys.argv and sys.argv[sys.argv.index("--pack") + 1] == "b" else "a"
PDEFS = DEFS if pack == "a" else DEFS_B
lines = []
for name, cn, cat, *_ in PDEFS:
    img = os.path.join(HERE, "out", "box", f"pack_{name}_成图.png")
    if not os.path.exists(img):
        lines.append(f"== {name} {cn} [缺失]\n")
        continue
    m = next(d[4] for d in PDEFS if d[0] == name)
    r = subprocess.run([sys.executable, os.path.join(HERE, "eval_box.py"), "--name", f"pack_{name}",
                        "--boxes", f"{EYE_L};{EYE_R};{m}", "--blend", "60"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    lines.append(f"## {cat} | {cn} | {name}\n" + (r.stdout or "").strip() + "\n" + (r.stderr or "").strip())
txt = "\n".join(lines)
open(os.path.join(HERE, "out", "box", "pack_eval.txt" if pack == "a" else "pack_b_eval.txt"), "w", encoding="utf-8").write(txt)
print(txt)
