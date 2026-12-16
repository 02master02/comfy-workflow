# Krea2 表情 LoRA 试点报告（2026-12-16）

针对「用 Krea2 专用表情 LoRA / 表情构建节点 改善 `Krea2-表情重绘（局部眼睛）` 工作流」的核实与实测。

## 一、结论（TL;DR）

1. **你贴的建议里，3 个表情 LoRA 和 Krea2ExpressionBuilder 都真实存在**；但 **FaceGrid 18 查不到**（唯一同名的是 SD1.5 的老 LoRA `facegrid`），Civitai 上真正对应的是 `Character Facial Expression Difference Table——人物表情差分表`（Krea 2）。
2. 实际下载并测了 3 个能从 HuggingFace 镜像拿到的表情 LoRA：`Detailed Emotions and Expressions`、`Expression Helper`、`Krea2 Natural Expressions V2`。
3. **在你现有的「只改眼睛」工作流里，这 3 个 LoRA 没有带来肉眼可见的改善**：
   - 原提示词（半阖眼上瞟）+ denoise 0.75：结果与 baseline 几乎一样，只有睫毛/高光/眼白多一点的细节差（遮罩内平均像素差 8.6–10.9/255）。
   - 翻眼（只剩眼白、瞳孔消失，denoise 1.0 + 强度 1.0）：baseline 就能让**画面右侧那只眼**翻成全白，但另一只眼仍保留青绿虹膜；3 个 LoRA 都**没能**让两只眼同时翻白。
   - 惊讶（瞪大眼 + 小瞳孔，denoise 0.75 + 强度 0.8）：baseline 已能做到；`Expression Helper 0.8` 的瞪眼最夸张，但只是细节级差别。
   - **真正决定表情能不能改出来的是遮罩范围 + 提示词 + denoise，而不是表情 LoRA**：把遮罩换成整张脸（椭圆覆盖眉/眼/鼻/嘴/脸颊）后，同一套惊讶提示词连 baseline 都能做出瞪眼张嘴的表情；LoRA 只是让瞳孔更小、腮红/泪光多一点。
4. 所以：**只改眼睛的场景不用装这些 LoRA**；想把表情（嘴、眉、脸颊）改丰富，得把遮罩放到整脸 + 五官描述（可按需再挂 Detailed Emotions 0.8–0.9 / Natural Expressions 0.8 加分）。

## 二、建议逐条核实

| 建议里的东西 | 是否真实 | 核实结果 | 能否本地下载 |
|---|---|---|---|
| Zeste Expressions | ✅ | Civitai 2821450，v2.0（Krea 2），file `ZesteExpressionsV26K.safetensors` 223MB | ❌ Civitai 下载 401（要求登录），HF/镜像未找到 |
| Detailed Emotions and Expressions | ✅ | Civitai 2829908，v1 `Emotions V1`（Krea 2），rank32 / 78 图 10 epoch / 1400 步 | ✅ 已从 HF 镜像 `Zaytron40k/krea2-detailed-emotions` 下载（228.6MB） |
| Expression Helper | ✅ | Civitai 2829471（Krea 2） | ✅ 已从 HF `RunningHubAI/rh-emotion-expression-assistant-lora` 下载 `Emotions.safetensors`（191.9MB，本地改名 `krea2_expression_helper_v1.safetensors`） |
| Krea2ExpressionBuilder（ComfyUI-Photoshoot） | ✅ | 仓库 `ralksta/ComfyUI-Photoshoot` 的 `nodes/expression_builder.py` 确实定义了 `Krea2ExpressionBuilder`（显示名 `Photoshoot – Ausdruck`），带 seed、mood/eyes/brows/head 等维度，只输出 STRING 提示词 | 未装、未测（纯提示词拼装器，不生成图） |
| FaceGrid 18（FEPOSEGRID / 6×3） | ❌ 查无此模型 | Civitai 搜索 `FaceGrid` 只命中 SD1.5 的 `facegrid`；实际相近的是 `Character Facial Expression Difference Table——人物表情差分表`（Civitai 2796740，Krea 2，左全身 + 右 2×4 表情差分格，推荐强度 0.8–1.2） | ❌ Civitai 下载需登录 |
| （顺带发现，未测） | ✅ | Krea 2 表情滑块系列 `Krea 2 Facial Expression Control Slider LoRA Series`（Civitai 2937585：face/eye/mouth 各 27MB，靠权重正负连续控制，无触发词）；`Expression Slider | Krea 2 [Zero-Train]`（2956697，0.77MB）；`Emotion Puppeteer`（607937，Krea2 v2.0，229MB） | ❌ 均需 Civitai 登录；滑块 LoRA 对「只改眼睛」理论上最对症，可后续补测 |

## 三、已下载的 LoRA（放在 `D:/Comfy-Desktop/ComfyUI-Shared/models/loras/`）

| 文件 | 大小 | 元数据确认 |
|---|---|---|
| `krea2_detailed_emotions_v1.safetensors` | 228,588,936 B | base=krea2，rank 32，78 图 / 10 epoch，训练 1400 步；触发词 `Detailed Emotions and Expressions` |
| `krea2_expression_helper_v1.safetensors` | 191,879,344 B | Krea2 表情基础 LoRA（原文件名 Emotions.safetensors），无触发词 |
| `krea2_natural_expressions_V2.safetensors` | 228,587,896 B | base=krea2，svd rank 32，训练 1750 步 |

ComfyUI 重启后已确认 `object_info/LoraLoader` 能列出这 3 个文件，工作流可直接选。

## 四、实测设计

- 工作流：`user/default/workflows/Krea2-表情重绘（局部眼睛）.json`（Krea2 turbo nvfp4 + qwen3vl-4b-abliterated + 6 个风格 LoRA + KSampler 10 步 cfg1 euler simple）
- 输入：`_expr_src.png` + 眼睛遮罩（`_expr_src_alpha.png` 的 alpha 承载，等价 `_expr_mask_eyes.png`）；全脸测试用新建的 `_expr_src_face_alpha.png`（椭圆覆盖整脸，覆盖率 5.13%）
- 所有对比同一 seed `20251213`；每张约 29–30 秒（RTX 5060 Ti）
- 对比图都在 `out/`，都是从**成图（result）**原坐标裁的（`裁剪预览` 节点连的是原图裁剪，不反映重绘结果，别拿它做对比）
- 像素差统计：与 baseline 比，遮罩内的平均 |Δ|（0–255）

### 实验 A：原提示词（半阖眼上瞟），只遮眼睛，denoise 0.75

| 变体 | LoRA 强度 | 遮罩内 mean\|Δ\| vs baseline | 遮罩外 mean\|Δ\| | 观感 |
|---|---|---|---|---|
| baseline | — | 0（与源图差 23.03） | 0 | 半阖眼、上瞟、眼白一条，成功 |
| +Detailed Emotions | 0.7 | 10.08 | 0.010 | 眼睛略圆一点、高光略多，**不如 baseline 半阖** |
| +Expression Helper | 0.7 | 8.58 | 0.008 | 与 baseline 几乎一样，略更垂 |
| +Natural Expressions V2 | 0.8 | 10.88 | 0.008 | 与 baseline 几乎一样，左眼更垂一点 |

对比图：`out/compare_eyes.png`（面部）、`out/compare_eyes_zoom.png`（眼部放大）

### 实验 B：翻眼（只剩眼白、瞳孔消失），只遮眼睛，denoise 1.0，强度 1.0

提示词：`...both eyes rolled far back into her head so that only the whites are visible, the irises and pupils completely hidden beneath the upper eyelids, a wide blank expanse of pure white sclera...`

| 变体 | 结果 |
|---|---|
| baseline | 画面右眼=全白眼（无瞳孔，带螺旋线），画面左眼=仍是青绿虹膜半阖；**只翻一只** |
| +Detailed Emotions 1.0 | 同上；左眼虹膜被推得更靠上、下方露出一点眼白 |
| +Expression Helper 1.0 | 同上；左眼虹膜略靠上 |
| +Natural Expressions V2 1.0 | 同上；左眼同样略靠上，其余无差别 |

结论：**3 个 LoRA 都没解决「两只眼同时只剩眼白」**；baseline 在 denoise 1.0 下已能做到单眼翻白——这是提示词+denoise 的功劳，不是 LoRA。

对比图：`out/compare_rolled_face.png`（脸部）、`out/compare_rolled_eyes.png`（眼带）、`out/zoom_rolled_lefteye.png` / `out/zoom_rolled_righteye.png`（单眼特写）

### 实验 C：惊讶瞪眼（小瞳孔 + 四周眼白），只遮眼睛，denoise 0.75，强度 0.8

| 变体 | 观感 |
|---|---|
| baseline | 两眼瞪大、虹膜偏小、四周露白，已成立 |
| +Detailed Emotions 0.8 | 右眼更雾更空、瞳孔更小；左眼虹膜偏上 |
| +Expression Helper 0.8 | 两眼最圆最瞪、瞳孔最小，惊讶感最强 |
| +Natural Expressions V2 0.8 | 与 Helper 接近，次强 |

对比图：`out/compare_shock_face.png`、`out/compare_shock_eyes.png`

### 实验 D：整脸椭圆遮罩 + 整脸惊讶提示词（张嘴倒吸一口气、挑眉、瞳孔缩点），denoise 0.8，强度 0.9

| 变体 | 观感 |
|---|---|
| baseline | **已能**做出瞪眼 + 张嘴 + 腮红线的震惊脸 |
| +Detailed Emotions 0.9 | 惊讶感更强：瞳孔针尖大、张嘴露齿、腮红明显 |
| +Expression Helper 0.9 | 与 baseline 接近，瞳孔略大 |
| +Natural Expressions V2 0.9 | 瞳孔最小、眼周泛红/泪光更明显，恐慌感最足 |

对比图：`out/compare_faceshock_face.png`、`out/compare_faceshock_result.png`

## 五、为什么「只改眼睛」几乎没提升

- 3 个表情 LoRA 都是按**整张脸的表情**（嘴、眉、脸颊、眼部联动）训练的；本工作流只把眼睛那一小块放进遮罩，嘴和眉毛根本不让改，LoRA 能发挥的空间被砍掉了大半。
- 在只改眼睛的任务里，Krea2 本身对具体几何描述（半阖、眼白条、瞳孔缩点、虹膜位置）响应已经够好；baseline 失败的是**极端状态**（两只眼同时翻到只剩眼白），这更像模型的先验/概念缺失，普通表情 LoRA 补不上。
- 实测里唯一明确有效的两个杠杆：**放大遮罩到整脸**（实验 D，表情立刻能做）和 **denoise 1.0 的纯噪声重绘**（实验 B，单眼翻白）。实验 D 说明表情 LoRA 是「锦上添花」而不是「必需品」。

## 六、建议

1. **保持现有「只改眼睛」工作流不变即可**；想更稳，把 denoise 当作强度旋钮（0.55 轻 / 0.75 中 / 0.9–1.0 重），提示词写具体眼睑、虹膜、眼白位置。
2. **要改「表情」而不只是眼睛**：把遮罩扩到整脸（可参考我生成的椭圆遮罩 `_expr_src_face_alpha.png`），提示词写 `眉 + 眼 + 嘴 + 脸颊` 的具体运动；这时可以挂 `Detailed Emotions` 0.8–0.9（或 `Natural Expressions V2` 0.8）当加分项。
3. **想要真正的「翻眼 / 只剩眼白」双眼版**：这 3 个 LoRA 不行，继续用你原 Note 里的路线（SDXL/Illustrious + 对口小模型/LoRA 只补眼块再贴回），或之后想办法拿到 **Zeste Expressions v2.0**（社区口碑里对极端表情覆盖最广）再测。
4. 如你还想试 Civitai 上那几个（Zeste / 表情滑块 / Emotion Puppeteer / 人物表情差分表）：需要你在浏览器登录 Civitai 手动下载，或在 LoRA Manager 里填 Civitai API Key；拿到文件后我可以直接用同一套脚本补测。其中 **eye slider（27MB，负权重=眼睑下垂/眯眼，正权重=睁大）** 对「只改眼睛」最值得试。

## 七、产出与文件

**工作区 `C:/Users/MASTER/WorkBuddy/2026-12-16-09-40-00/`**
- `表情LoRA试点报告.md`（本文件）
- `out/` 对比图与全部成图（`*_result.png` 为 1168×1704 成图；`compare_*.png` 为对比图）
- `run_expr_test.py` —— 读取工作流 JSON 转 API prompt 提交 ComfyUI，可指定 `--variant baseline|detailed|helper|natural`、`--prompt-file`、`--denoise`、`--strength`、`--seed`、`--image`、`--wf`
- `make_sheet.py` —— 对比图拼接
- `compose_grid.py` —— 早期拼图+差异统计（`diff_stats` 有效）
- `add_lora_node.py` —— 生成带可选表情 LoRA 节点的工作流副本
- `prompts/hard_rolled.txt`、`prompts/shock.txt`、`prompts/face_shock.txt`
- `Krea2-表情重绘（局部眼睛）+可选表情LoRA.json` —— 工作流副本

**ComfyUI（原工作流未改动，mtime 仍是 12-13 20:25）**
- 新增 `user/default/workflows/Krea2-表情重绘（局部眼睛）+可选表情LoRA.json`：在 LoRA1–6 之后、CLIPTextEncode/KSampler 之前插入节点 ⑦ `LoraLoader`（默认 `krea2_detailed_emotions_v1.safetensors` 0.8/0.8，选中按 Ctrl+B 可旁路回原版），并附实测说明 Note。已用 API 实跑通过（`newwf_check`，30.2s）。
- 新增输入 `D:/Comfy-Desktop/ComfyUI-Shared/input/_expr_src_face_alpha.png`（全脸椭圆遮罩测试用 RGBA）
- 新增 LoRA 3 个（见上表）

**环境说明**：测试中途 ComfyUI Desktop 退出了（约 10:02，8188 无监听），我用 Desktop 原来的启动参数（同一 `.venv`、同一 `extra-model-paths` yaml、同一 Shared input/output）重新起了 headless 后端完成测试；测试完成后已停掉，需使用时正常打开 Comfy Desktop 即可。
