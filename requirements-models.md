# requirements-models.md — 模型 / LoRA 清单（权重不入库）

> 本仓库**不上传任何 `.safetensors`**（见 `.gitignore`）。复现时按下面清单自行下载，放到对应目录即可。
> 本机布局：`D:/Comfy-Desktop/ComfyUI-Shared/models/...`，输入图放 `input/`，输出在 `output/`。
> 通用 ComfyUI 布局换成 `ComfyUI/models/...` 即可；工作流 JSON 里只存文件名，不存绝对路径。

## 1. 必装：Qwen-Image 2.1 主模型（三件套）

| 文件 | 目录 | 用途 |
|---|---|---|
| `chatrlabs_qwen21_s90000_int8convrot.safetensors` | `models/unet/`（或 `diffusion_models/`） | 主 UNET，int8 convrot 量化版 |
| `qwen3vl_8b_int8_convrot.safetensors` | `models/clip/`（text_encoders） | 文本编码器，CLIPLoader 的 type 选 `qwen_image` |
| `qwen_image_2.1_vae_bf16.safetensors` | `models/vae/` | VAE |

备选（工作流里出现过，非默认）：`qwen_image_2.1_int8_convrot.safetensors`、`qwen3vl-4b-abliterated_fp8_e4m3fn.safetensors`、`qwen_image_vae.safetensors`。

## 2. 建议装：Qwen 2.1 LoRA（放 `models/loras/`）

| 文件 | 大小 | 强度 | 来源 | 用途 |
|---|---|---|---|---|
| `Qwen2.1_Anime_consistency.safetensors` | 168MB | 0.7 | HF `WarmBloodAban/Qwen-Image-2.1-LoRAs` | 保脸/角色一致性，单张表情编辑默认叠加 |
| `expressions_qwen_edit.safetensors` | 42MB | 1.0 | CivitAI `3000993` Expressions Sheet | 一张图 → 1344×768 的 3×2 表情图鉴 |
| `character-sheet-qwen-image-2.1-edit-lora-e9.safetensors` | 42MB | 1.0 | CivitAI `2995608` Character Sheet | 3×2 角色设定图（姿态/角度） |
| `Qwen2.1 一致性无偏移_GH_V1.0.safetensors` | — | 0.7 | 本地 GH 系列 | 换背景保脸（脸 MAE 8.2 vs 无 LoRA 19.7） |
| `Qwen2.1_万物移除Remove_GH.safetensors` | — | 1.0 | 本地 GH 系列 | 局部移除（去项圈等） |
| `Qwen2.1_扩图_GH_3750.safetensors` | — | 1.0 | 本地 GH 系列 | 无痕扩图（配 GH 灰 128 填充画布） |
| `VNCCS_QI2_PoseStudioV1.1.safetensors` | — | 1.0 | 本地 | 多图姿势迁移 |
| `QI2.1_AnyAngle.safetensors` | — | — | 本地 | 视角变换（**直接文生/编辑提示会花屏，慎用**） |

未拿到：`Q21_Emote_Version 1/2 .safetensors`（CivitAI `3032955`，99 个短语表情触发词，152MB），该版本需 CivitAI 登录，浏览器手动下载后放到同一目录。

## 3. Krea2 相关（`models/unet|diffusion_models/`、`models/loras/`、`models/vae/`、`models/clip/`，生图/随机生成/画风图鉴工作流需要）

**Krea2 主模型 / VAE / 文本编码器**：`krea2_turbo_nvfp4.safetensors`、`KREA_MIDJ_1.safetensors`、`Krea2Rella_c1-st8000.safetensors`、`ema_vae_fp16.safetensors`、`qwen_image_vae.safetensors`、`qwen3vl-4b-abliterated_fp8_e4m3fn.safetensors`（Krea2 文本编码器）、`qwen3vl_8b_int8_convrot.safetensors`（部分工作流用）、`light_c1-st2000.safetensors`、`wlop_c1-st4000.safetensors`、`si_(wooupp)_000001000.safetensors`、`z3zz4-k2-4_c1-st5000.safetensors`。

**Krea2 风格 / 表情 LoRA**：`Krea2_DreamWeaveHanfu.safetensors`、`krea2-Cc-MJ-影视柔光.safetensors`、`Krea2_AnimeColor_NeonCrystalArt.safetensors`、`luminous-anime-film.safetensors`、`krea2-anime-cyberpunk.safetensors`、`krea2-anime-manga-linework.safetensors`、`krea2-anime-storybook.safetensors`、`krea2-anime-ukiyo-meiji.safetensors`、`krea2-fantasy-realism.safetensors`、`krea2-figurecrafter-pvc-v2.safetensors`、`krea2-pixelart-5x5.safetensors`、`krea2-watercolor-detailed-anime.safetensors`、`meion_krea2_style_v7.0_c1-st4000.safetensors`、`Beautiful V2.safetensors`、`Flowerdream V2 花梦.safetensors`、`Niji上色.safetensors`、`Reoenl 插画风格 2024-2025.safetensors`、`VRChat 3D 风格 V2.5.safetensors`、`krea2_detailed_emotions_v1.safetensors`、`krea2_expression_helper_v1.safetensors`、`krea2_natural_expressions_V2.safetensors`。
  - 真人 / 日漫分支专用（括号为工作流内实际强度）：`krea2-detailed-monochrome-manga`（日漫手绘 0.55）、`hina_Krea2Turbo_asianMix_v6.0-R4`（真人分支共用东亚面孔 1.0，节点 9341）、`krea2-editorial-magazine-fashion`（0.9）、`krea2-lightbox-kodak-portra-400`（0.9）、`krea2-dark-fantasy-film`（0.8）、`krea2-fantasy-realism`（0.85，真人·仙侠 0.6）、`krea2-grimm-realistic-painting`（0.85）。

**SeedVR2 放大模型**（`models/upscale_models` 或 SeedVR2 默认目录）：`seedvr2_ema_3b_fp8_e4m3fn.safetensors`、`ema_vae_fp16.safetensors`。

**Work-Fisher 姿势/视角模型**：`QI2.1_AnyAngle.safetensors`、`VNCCS_QI2_PoseStudioV1.1.safetensors`、`birefnet.safetensors`、`dino_v3_vit_h.safetensors`、`flux2-vae.safetensors`、`triposplat_fp16.safetensors`、`triposplat_vae_decoder_fp16.safetensors`（另用 Qwen 主模型 + `qwen3vl_8b_int8_convrot` + `qwen_image_2.1_vae_bf16`）。

**Qwen 扩展**：`qwen3vl_8b_bf16.safetensors`、`qwen_image_2.1_int8_convrot.safetensors`（非默认但工作流引用过）。

⚠ Krea2 的表情 LoRA（512 tensors，`diffusion_model.blocks.*`）与 Qwen 2.1（384 tensors，`diffusion_model.transformer_blocks.*`）**架构不兼容，不能混用**，各走各自的工作流。

## 4. 自定义节点（非模型，但工作流依赖）

- 本仓库 `custom_nodes/ExprLab/` → 复制到 `ComfyUI/custom_nodes/ExprLab/`，**重启后端**后生效（节点 `ExprLabPicker`、`ExprLabBatch`）。
- 作者官方 Expressions Sheet 工作流依赖 KJNodes 的 `ResizeAndPadImage` / `ImageBlend`（ComfyUI-Manager 安装 `ComfyUI-KJNodes`）。
- 画风选择分支参考 `@画风图鉴（StyleLab 分支）.json` 依赖 StyleLab 自定义节点；本仓库的 ExprLab 分支机制与之相同（`ExecutionBlocker` 挡住未选分支）。

## 5. 输入图

工作流默认引用 `input/_expr_src.png`（1168×1704 半身像）与 `input/A_PASS1_dressed.png`（汉服全身）；图鉴模式需 1344×768 中灰(128)垫边画布（脚本 `scripts/build_exprlab_workflows.py` / `qwen_test.py` 会自动生成）。**图片同样不入库**，换成你自己的角色图即可。
