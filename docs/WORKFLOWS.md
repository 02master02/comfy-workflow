# 工作流清单（30 个：本机 ComfyUI `user/default/workflows/` 当前 19 个，另有 11 个历史版仅存本仓库 `workflows/`）

> 所有 `.json` 均未内嵌权重，只引用文件名；模型/LoRA 见 [../requirements-models.md](../requirements-models.md)。
> 自定义节点列表见文末。

## A. 生图 / 随机生成 / 文生图（13 个）

| 工作流 | 用途 | 关键依赖 |
|---|---|---|
| `@二次元女随机生成(含NSFW）.json` | 二次元女性角色随机生图（随机角色/服装/种子，含 NSFW 开关） | 6 子图；`CharLabBuilder` + `LabRandomHub` + `ConditioningKrea2Rebalance` + SeedVR2 放大；模型 `krea2_turbo_nvfp4`、`qwen3vl-4b-abliterated_fp8_e4m3fn`、`qwen3vl_8b_int8_convrot`、`qwen_image_vae`、`ema_vae_fp16`、`seedvr2_ema_3b_fp8_e4m3fn` |
| `@真人版女随机生成(含NSFW）.json` | 真人写实女性随机生图 | 3 子图；`CharLabBuilder` + `OutfitLabBuilder` + `LabRandomHub` + rgthree 分组开关；模型 `krea2_turbo_nvfp4`、LoRA `krea2-Cc-MJ-影视柔光`、SeedVR2 等 |
| `@国风女随机生成V4（换子图id）.json` | 国风女性随机生图（V4，换过子图 id） | 6 子图；`CharLabBuilder` + `GuofengOutfitBuilder` + `GuofengSceneBuilder` + `LabRandomHub`；模型同二次元随机 |
| `@画风图鉴（StyleLab 分支）.json` | 一张角色图 → 多画风图鉴（StyleLab 分支切换；动漫系 15 种，含国风分支索引 1：`Krea2_DreamWeaveHanfu` 1.0 + 国风写手 `krea2-guofeng-inksplash-writer.txt`；**日漫手绘**（分支索引 23，`krea2-detailed-monochrome-manga` 0.55，传统日本手绘钢笔排线 + 网点半调，区别于“黑白漫画”的干净线稿；写手 `krea2-style-日漫手绘.txt` / 双人 `krea2-duo-日漫手绘.txt`，含成人漫画胸型/乳晕分级与束缚道具模块）） | 6 子图；`StyleLabPicker` / `StyleLabRoute`；模型 23 个：`KREA_MIDJ_1`、`Krea2Rella_c1-st8000`、`Krea2_DreamWeaveHanfu`、`light_c1-st2000`、`wlop_c1-st4000`、`si_(wooupp)_000001000`、`z3zz4-k2-4_c1-st5000` + 多款 krea2 风格 LoRA；真人分支（14）前串东亚面孔 LoRA `hina_Krea2Turbo_asianMix_v6.0-R4` 1.0（节点 9341） |
| `@双人动作图鉴（StyleLab 双人分支）.json` | 双人动作图鉴（双人分支；动漫系 15 种，含国风分支索引 1：`Krea2_DreamWeaveHanfu` 1.0 + 双人国风写手 `krea2-duo-国风.txt`；**日漫手绘**（分支索引 23，`krea2-detailed-monochrome-manga` 0.55，双人写手 `krea2-duo-日漫手绘.txt`）） | 5 子图；`DuoLabBuilder` + `StyleLabPicker`；模型同画风图鉴 + 系列 krea2 风格 LoRA；真人分支（14）前串东亚面孔 LoRA（节点 9341） |
| `@真人图鉴（StyleLab 真人分支）.json` | 单人真人画风图鉴（真人系 9 种画风，`RealStylePicker` 默认随机/轮换都在真人系内） | 6 子图；`RealStylePicker`（📷 真人画风 · StyleLab）+ StyleLab 分支 14–22：真人·影视柔光 `krea2-Cc-MJ-影视柔光` 0.6 / 真人·时尚杂志 `krea2-editorial-magazine-fashion` 0.9 / 真人·复古胶片 `krea2-lightbox-kodak-portra-400` 0.9 / 真人·暗黑电影 `krea2-dark-fantasy-film` 0.8 / 真人·奇幻写实 `krea2-fantasy-realism` 0.85 / 真人·写实油画 `krea2-grimm-realistic-painting` 0.85 / **真人·国风**（分支 20，写手直通 `StyleLabBypass`，写真汉服古风摄影，无风格 LoRA）/ **真人·旧版偶像感**（分支 21，`krea2-Cc-MJ-影视柔光` 0.6，复刻旧版日系半写实 galgame 偶像手感；LabHub 自动切半写实 galgame TASK 口径）/ **真人·仙侠**（分支 22，奇幻写实 LoRA 0.6，架空仙侠幻想服装——层叠半透流光欧根纱/雪纺、金线刺绣、飘浮长纱带、银质花冠珠链流苏，云海仙宫；不是历史汉服复原）+ **共用东亚面孔 LoRA** `hina_Krea2Turbo_asianMix_v6.0-R4` 1.0（节点 9341 串在分支 14–22 之前）；写手 `krea2-style-真人.txt` / `krea2-style-真人·<风格>.txt`（锚点统一以 `asian woman, East Asian adult woman, East Asian facial features, almond-shaped eyes with natural double eyelids, soft oval face, ...` 开头）；输出 `图片/Krea2/真人图鉴/` |
| `@真人双人图鉴（StyleLab 双人分支）.json` | 双人真人画风图鉴（真人系 9 种画风） | 5 子图；`DuoLabBuilder` + `RealStylePicker`（默认随机）+ 分支 14–22 同上 6 只真人写实 LoRA + 真人·国风（直通，分支 20）+ 真人·旧版偶像感（影视柔光 0.6，分支 21）+ 真人·仙侠（奇幻写实 0.6，分支 22）+ 共用东亚面孔 LoRA（节点 9341）；写手 `krea2-duo-真人.txt` / `krea2-duo-真人·<风格>.txt`；输出 `图片/Krea2/真人双人图鉴/` |
| `Krea2 白玉AIO 文生图（全模型版）.json` | Krea2 白玉 AIO 文生图全模型版（27 节点） | `LoraLoaderModelOnly` + `PathchSageAttentionKJ` + `SEEDVR2_DIT/VAE` + rgthree；模型 `krea2_turbo_nvfp4`、`krea2-Cc-MJ-影视柔光`、`qwen3vl-4b-abliterated_fp8_e4m3fn`、`qwen_image_vae`、`ema_vae_fp16`、`seedvr2_ema_3b_fp8_e4m3fn` |
| `Krea2-二次元-现代厚涂-v6-LoRA版.json` | 二次元现代厚涂 v6 LoRA 版文生图 | `krea2_turbo_nvfp4`、`qwen3vl-4b-abliterated_fp8_e4m3fn`、`qwen_image_vae`、LoRA `Krea2_AnimeColor_NeonCrystalArt`、`luminous-anime-film`；`ConditioningKrea2Rebalance` |
| `Krea2-二次元-现代厚涂-清透逆光-5LoRA.json` | 二次元现代厚涂·清透逆光（5 个风格 LoRA 叠加） | 2 子图；`krea2_turbo_nvfp4`、`qwen3vl-4b-abliterated_fp8_e4m3fn`、`qwen_image_vae`；LoRA `Beautiful V2`、`Flowerdream V2 花梦`、`Niji上色`、`Reoenl 插画风格 2024-2025`、`VRChat 3D 风格 V2.5` |
| `Krea2-白垩光标准档.json` | 白垩光标准档文生图 | `K2EditorialBuilder`；`krea2_turbo_nvfp4`、`qwen3vl-4b-abliterated_fp8_e4m3fn`、`qwen_image_vae` |
| `批量出图（草稿档）.json` | 批量出图草稿档（随机角色/服装/画风组合快速抽卡） | 5 子图；`CharLabBuilder` + `OutfitLabBuilder` + `LabRandomHub`；`krea2_turbo_nvfp4`、`qwen3vl-4b-abliterated_fp8_e4m3fn`、`qwen3vl_8b_int8_convrot`、`qwen_image_vae` |
| `Qwen-Image+2.1+一键+表情_动作_多视图+生成.json` | Qwen-Image 2.1 官方一键「表情 / 动作 / 多视图」生成模板（7 子图） | GH 节点 `TextEncodeQwenImage21GH` 等 + `rgthree` + `CR Text` + `Goohai`；模型 `chatrlabs_qwen21_s90000_int8convrot`、`qwen3vl_8b_int8_convrot`、`qwen3vl_8b_bf16`、`qwen_image_2.1_int8_convrot`、`qwen_image_2.1_vae_bf16` |

> **Krea2 采样接线（2026-12-17 修复）**：`@二次元女随机生成` / `@画风图鉴` / `@双人动作图鉴` / `@真人图鉴` / `@真人双人图鉴` / `@国风女随机生成V4` / `批量出图（草稿档）` 的出图子图里，第一采样器 `KSampler`(1138) 与第二采样器 `KSamplerAdvanced`(1152) 的 `positive` **都接 `ConditioningKrea2Rebalance`(9001)**；此前第二采样器直接接 `CLIPTextEncode`(1133) 会绕过重平衡，把服装/裸露关键词的权重压低。

## B. Qwen2.1 / Krea2 表情手选、批量、图鉴（12 个）

`ExprLab` 系列（需自定义节点 `custom_nodes/ExprLab/`）：

| 工作流 | 用途 |
|---|---|
| `Qwen2.1-表情多选（4或8张·ExprLab）.json` | **★ 选 4/8 张 + 8 槽位各自点表情 → 各走对应分支**；未选分支自动跳过；输出 `qwexpr_batch/slot1..8` |
| `Qwen2.1-表情手选（ExprLab）.json` | 单张编辑 / 四宫格 2×2（ExprLabPicker 面板） |
| `Qwen2.1-表情图鉴手选（ExprLab+SheetLoRA）.json` | 3×2 图鉴（ExprLab 接管提示词 + `expressions_qwen_edit×1.0`） |
| `Qwen2.1-表情图鉴LoRA（ExpressionsSheet）.json` | 官方子图版 3×2 图鉴（中文 6 表情提示） |

固定提示词批量版：

| 工作流 | 用途 |
|---|---|
| `Qwen2.1-角色表情批量（8连发）.json` | 8 个分支顺序出 8 张指定表情 |
| `Qwen2.1-角色四宫格批量（4连发）.json` | 4 个分支顺序出 4 张四宫格 |
| `Qwen2.1 无痕扩图（本地）.json` | 无痕扩图（GH 灰 128 画布 + `Qwen2.1_扩图_GH_3750` LoRA；`ManualSigmas`/`CFGGuider`/`Goohai`） |

Krea2 表情系列：

| 工作流 | 用途 |
|---|---|
| `Krea2-一键+表情_动作_多视图+生成.json` | Krea2 一键表情/动作/多视图 |
| `Krea2-表情重绘（局部眼睛）.json` | 局部眼睛重绘（`InpaintCropImproved/InpaintStitchImproved`） |
| `Krea2-表情重绘（局部眼睛）+可选表情LoRA.json` | 同上 + 可选表情 LoRA（`krea2_detailed_emotions_v1`） |
| `Krea2-表情重绘（框选眼+嘴）.json` / `...三框精细版.json` | 框选眼+嘴局部重绘（mask/bbox 三框） |

## C. 表情基础节点 / 放大 / 姿势（5 个）

| 工作流 | 用途 | 关键节点 / 模型 |
|---|---|---|
| `表情编辑-基础（图片）.json` | ExpressionEditor 基础表情编辑器（不依赖模型） | `ExpressionEditor` / `EDITOR_LINK` / `EXP_DATA` |
| `表情迁移-从参考图取表情.json` | 从参考图提取表情迁移（不依赖模型） | `ExpressionEditor` |
| `SeedVR2 补放大.json` | 单张/图补放大 | `SeedVR2LoadDiTModel`、`SeedVR2VideoUpscaler`；`seedvr2_ema_3b_fp8_e4m3fn`、`ema_vae_fp16` |
| `SeedVR2 目录批量放大.json` | 输出目录批量放大 | `SeedVR2DirBatchUpscaler`；同上 |
| `【Work-Fisher】无限姿势+无限视角（支持双人）.json` | 无限姿势 + 无限视角（支持双人，3D 相机与姿态） | `Fisher*` 节点系、`TripoSplat*`、`RemoveBackground`；`QI2.1_AnyAngle`、`VNCCS_QI2_PoseStudioV1.1`、`birefnet`、`dino_v3_vit_h`、`flux2-vae`、`triposplat_fp16`、`triposplat_vae_decoder_fp16`、`chatrlabs_qwen21_s90000_int8convrot`、`qwen3vl_8b_int8_convrot`、`qwen_image_2.1_vae_bf16` |

## 自定义节点清单（ComfyUI/custom_nodes/ 需装）

- **本仓库自带**：`ExprLab`（`★ 表情手选`、`★ 表情多选`）
- **表情/角色/画风/生成工作流依赖**：`CharLab`、`DuoLab`、`OutfitLab`、`StyleLab`、`GuofengLab`（`GuofengOutfitBuilder`/`GuofengSceneBuilder`）、`LabHub`、`PoseLab`、`SceneLab`、`K2ScenarioPrompt`、`Comfyui-K2-Editorial`（`K2EditorialBuilder`）
- **工具类**：`ComfyUI-Easy-Use`、`rgthree-comfy`、`comfyui-kjnodes`（`PathchSageAttentionKJ`、`ResizeAndPadImage`）、`comfyui-krea2-conditioning`、`comfyui-lora-manager`、`ComfyUI-Inpaint-CropAndStitch`、`ComfyUI-SeedVR2_VideoUpscaler` + `SeedVR2DirBatch`、`ComfyUI-Fisher-Pose`、`krea2_pose_lookup`、`Goohaitools-comfyui`（GH 节点）、`ComfyUI_essentials`、`Comfyroll`、`XB_ToolBox`、`ComfyUI-TT-Resolution_selector-Node`、`comfyui_controlnet_aux`
- **Krea2 系列**：`krea2_turbo_nvfp4` 模型需要 `krea2` 系列支持（`ConditioningKrea2Rebalance` 来自 `comfyui-krea2-conditioning`）
- **放大**：`ComfyUI-SeedVR2_VideoUpscaler`（`SEEDVR2_DIT/VAE/TORCH_COMPILE`、`SeedVR2VideoUpscaler`、`SeedVR2LoadDiTModel/VAEModel`）
- **姿势/视角**：`ComfyUI-Fisher-Pose`（`Fisher*`、`TripoSplat*`、`LOAD3D_CAMERA`）

> 非核心节点若缺失，ComfyUI 打开工作流时会报红；按名称装对应节点包即可（多数在 ComfyUI-Manager 里可搜到）。本仓库只附 `ExprLab` 源码，其余自定义节点来自社区/本机环境，未复制。
