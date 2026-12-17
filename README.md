# comfy-workflow

ComfyUI 表情编辑工作流合集：**Qwen-Image 2.1 角色表情手选 / 批量连发 / 图鉴生成**，以及早期 Krea2 表情重绘工作流。
模型权重、输入图、生成结果**均不入库**，按 [requirements-models.md](requirements-models.md) 自行准备。

## 快速开始

```bash
# 1. 装依赖（仅仓库内脚本需要；ComfyUI 本体请用自带 venv）
pip install -r requirements.txt

# 2. 按 requirements-models.md 下载主模型三件套 + LoRA 到 ComfyUI 的 models/ 目录

# 3. 装自定义节点：把本仓库 custom_nodes/ExprLab/ 整个复制到 ComfyUI/custom_nodes/ExprLab/
#    重启 ComfyUI 后端（新节点需重启才加载），网页 F5 刷新

# 4. 把 workflows/ 里想要的 .json 复制到 ComfyUI/user/default/workflows/，在工作流列表打开
```

默认参考图 `input/_expr_src.png`（半身像）；换成自己的角色图即可。
标准参数、LoRA 强度、已知坑见 [docs/PARAMETERS.md](docs/PARAMETERS.md)。

## 工作流一览（workflows/，共 30 个：本机在用 19 个 + 11 个历史版）

完整说明、每个工作流引用的模型与自定义节点见 [docs/WORKFLOWS.md](docs/WORKFLOWS.md)。

### 生图 / 随机生成 / 文生图（13 个，Krea2 + Qwen 一键模板）

| 文件 | 用途 | 关键依赖 |
|---|---|---|
| `@二次元女随机生成(含NSFW）.json` | 二次元女性角色随机生图 | CharLab + OutfitLab + LabRandomHub + SeedVR2 |
| `@真人版女随机生成(含NSFW）.json` | 真人写实女性随机生图 | krea2-Cc-MJ-影视柔光 LoRA + OutfitLab |
| `@国风女随机生成V4（换子图id）.json` | 国风女性随机生图 | GuofengOutfitBuilder / GuofengSceneBuilder |
| `@画风图鉴（StyleLab 分支）.json` | 一张图 → 多画风图鉴（动漫系 15 种，含**国风**分支索引 1：Krea2_DreamWeaveHanfu 1.0 + 国风写手；**日漫手绘**分支索引 23：krea2-detailed-monochrome-manga 0.55，传统日本手绘钢笔排线 + 网点半调） | StyleLab 分支（StyleLabPicker/StyleLabRoute）；真人分支前串东亚面孔 LoRA |
| `@双人动作图鉴（StyleLab 双人分支）.json` | 双人动作图鉴（动漫系 15 种，含**国风**分支索引 1；双人写手 `krea2-duo-国风.txt`；**日漫手绘**分支索引 23：krea2-detailed-monochrome-manga 0.55） | DuoLabBuilder + StyleLab（真人分支前串东亚面孔 LoRA） |
| `@真人图鉴（StyleLab 真人分支）.json` | 单人**真人画风图鉴**（真人系 9 种画风：真人·影视柔光 / 时尚杂志 / 复古胶片 / 暗黑电影 / 奇幻写实 / 写实油画 / **真人·国风**（写实汉服古风写真）/ **真人·旧版偶像感**（复刻旧版日系半写实 galgame 偶像手感）/ **真人·仙侠**（架空仙侠幻想服装：半透流光薄纱、金线刺绣、飘浮纱带、银饰珠链，云海仙宫），随机或轮换全部；人物固定东亚中日韩面孔） | `RealStylePicker` + StyleLab 分支 14–22（14 影视柔光 0.6；15–19 各挂 1 只真人写实 LoRA；20 国风=写手直通 `StyleLabBypass`；21 旧版偶像感=影视柔光 0.6；22 仙侠=奇幻写实 0.6）+ 共用**东亚面孔 LoRA** `hina_Krea2Turbo_asianMix_v6.0-R4` 1.0（节点 9341 串在分支 14–22 之前） |
| `@真人双人图鉴（StyleLab 双人分支）.json` | 双人真人画风图鉴（同上 9 种真人画风；人物固定东亚中日韩面孔） | DuoLabBuilder + `RealStylePicker` + StyleLab 分支 14–22 + 共用东亚面孔 LoRA（节点 9341） |
| `Krea2 白玉AIO 文生图（全模型版）.json` | Krea2 白玉 AIO 文生图 | SageAttention + SeedVR2 |
| `Krea2-二次元-现代厚涂-v6-LoRA版.json` | 二次元现代厚涂 v6 LoRA 版 | Krea2 + 2 个风格 LoRA |
| `Krea2-二次元-现代厚涂-清透逆光-5LoRA.json` | 二次元现代厚涂清透逆光 | Krea2 + 5 个风格 LoRA |
| `Krea2-白垩光标准档.json` | 白垩光标准档 | K2EditorialBuilder |
| `批量出图（草稿档）.json` | 批量出图草稿档 | CharLab + OutfitLab + LabRandomHub |
| `Qwen-Image+2.1+一键+表情_动作_多视图+生成.json` | Qwen2.1 官方一键表情/动作/多视图 | GH 节点 + 7 子图 |

### Qwen2.1 / Krea2 表情选择、批量、图鉴（12 个）

| 文件 | 作用 | 关键配置 |
|---|---|---|
| `Qwen2.1-表情多选（4或8张·ExprLab）.json` | **★ 像画风选择一样**：传 1 张图 → 选 4/8 张 → 逐槽位点表情 → 各走对应分支出图 | `ExprLabBatch` 8 槽位 → 8 条 KSampler 分支；未选分支 `ExecutionBlocker` 自动跳过；存 `output/qwexpr_batch/slot1..8` |
| `Qwen2.1-表情手选（ExprLab）.json` | 单张精修 / 四宫格 2×2，面板点卡片选表情 | `ExprLabPicker` → `TextEncodeQwenImage21`；可选 `Anime_consistency×0.7` |
| `Qwen2.1-表情图鉴手选（ExprLab+SheetLoRA）.json` | 3×2 六格表情图鉴，ExprLab 接管提示词 | `expressions_qwen_edit×1.0` + 1344×768 灰底画布 |
| `Qwen2.1-表情图鉴LoRA（ExpressionsSheet）.json` | 作者官方子图版本（中文 6 表情提示） | 同上，LoadImage 默认 `_expr_src.png` |
| `Qwen2.1-角色表情批量（8连发）.json` | 固定提示词 8 分支一次队列出 8 张 | 8 分支共享 LOADER/参考图，25 步 |
| `Qwen2.1-角色四宫格批量（4连发）.json` | 一次出 4 张四宫格（16 个表情格） | 同上 |
| `Qwen2.1 无痕扩图（本地）.json` | 无痕扩图 | GH 灰 128 画布 + `Qwen2.1_扩图_GH_3750` |
| `Krea2-一键+表情_动作_多视图+生成.json` | Krea2 一键表情/动作/多视图 | Krea2 模型 + 表情 LoRA |
| `Krea2-表情重绘（局部眼睛）.json` | 局部眼睛重绘 | InpaintCropImproved / StitchImproved |
| `Krea2-表情重绘（局部眼睛）+可选表情LoRA.json` | 同上 + 可选表情 LoRA | 可挂 `krea2_detailed_emotions_v1` |
| `Krea2-表情重绘（框选眼+嘴）.json` | 框选眼+嘴局部精修 | mask/bbox |
| `Krea2-表情重绘（框选眼+嘴 三框精细版）.json` | 三框精细版 | 三框 mask |

### 表情基础节点 / 放大 / 姿势（5 个）

| 文件 | 作用 | 关键节点 / 模型 |
|---|---|---|
| `表情编辑-基础（图片）.json` | ExpressionEditor 基础表情编辑器 | ExpressionEditor（不依赖模型） |
| `表情迁移-从参考图取表情.json` | 从参考图取表情迁移 | ExpressionEditor |
| `SeedVR2 补放大.json` | 单张/图补放大 | SeedVR2（`seedvr2_ema_3b_fp8_e4m3fn` + `ema_vae_fp16`） |
| `SeedVR2 目录批量放大.json` | 输出目录批量放大 | `SeedVR2DirBatchUpscaler` |
| `【Work-Fisher】无限姿势+无限视角（支持双人）.json` | 无限姿势 + 无限视角（支持双人） | Fisher* + TripoSplat + birefnet + dino_v3 |

## 自定义节点（custom_nodes/ExprLab/）

- `ExprLabPicker`（★ 表情手选）：单张编辑 / 四宫格 2×2 / 图鉴 3×2 三种模式，输出 `提示词 / 自检报告 / 元数据`。
- `ExprLabBatch`（★ 表情多选 · 4/8连发）：张数 + 8 槽位 → `提示词1..8` + 说明；空槽挡住对应分支。
- `js/expr_panel.js`、`js/expr_batch_panel.js`：带实测缩略图的卡片面板（分组 / 搜索 / 🎲随机 / 提示词预览）。
- `presets/expr_library.json` + `presets/thumbs/*.jpg`：25 个表情库与缩略图（24 实测 + neutral）。

路由：`/exprlab/library`、`/exprlab/build`、`/exprlab/batch_build`、`/exprlab/reload`、`/exprlab/thumb/{id}.jpg`。

## 脚本（scripts/）

| 类别 | 脚本 | 用法示例 |
|---|---|---|
| 表情库 / 批量 | `qwen_exprs.py`, `qwen_expr_batch.py` | `python qwen_expr_batch.py --all` / `--group 颜艺` / `--only smile_soft,shy` / `--mode grid --all` / `--consist 0.7` / `--seed 42` |
| 工作流生成 | `build_exprlab_workflows.py`, `build_exprlab_presets.py`, `build_qwen_expr_workflow.py` | `python build_exprlab_workflows.py --install` |
| 整队实测 | `test_exprlab.py`, `test_exprlab_batch.py` | `python test_exprlab_batch.py --only partial4` / `--only full8` / `--dry` |
| Qwen 能力实测 / 评估 | `qwen_test.py`, `qwen_eval.py`, `qwen_sheet.py` | `python qwen_test.py --list` / `--only t2i_poster` / `--all` |
| Krea2 系列 | `build_krea2_pack.py`, `build_box_workflow*.py`, `run_*.py`, `eval_*.py`, `*_sheet.py`, `make_expr_pack.py` 等 | 见各文件头部 docstring |

脚本默认连 `http://127.0.0.1:8188`，输入/输出目录硬编码为 `D:/Comfy-Desktop/ComfyUI-Shared/input|output`，换机器时改脚本头部常量。
拼图鉴与量化评估需要 Pillow + numpy（`requirements.txt`）；只出图用标准库即可。

## 其他

- `prompts/`：表情提示词文本（框选、Krea2 图鉴包等）。
- `docs/WORKFLOWS.md`：30 个工作流逐项说明（模型/节点依赖）；`docs/PARAMETERS.md`：参数速查。
- `docs/`：Krea2/框选/角色表情图鉴说明、试点报告等。
- `.gitignore`：排除 `*.safetensors`、图片、日志、`out/`、`downloads/`、`.workbuddy/` 等（ExprLab 缩略图为例外保留）。

## 实测结论（摘要）

- 强项：中文海报大字、单图局部表情精修（改动集中约 8% 像素、脸区外零变化）、多图姿势/服装迁移、无痕扩图、3×2 表情图鉴。
- 短板：写实化手部多指、长列表小字第 4 行起崩字、ControlNet 直喂人偶只复刻人偶、四宫格一次最多 2×2 且不能改动作。
- 分支选择实测：4 张模式只选 3 个槽位 → 只出 3 张；8 张模式 7 指定 + 1 随机 → 225s 出 8 张，构图/手势/服装全锁死。
