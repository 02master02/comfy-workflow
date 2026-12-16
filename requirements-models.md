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

## 3. Krea2 相关（放 `models/unet/`、`models/loras/`，仅 Krea2 系列工作流需要）

`KREA_MIDJ_1.safetensors`、`krea2_turbo_nvfp4.safetensors`、`krea2_detailed_emotions_v1.safetensors`、`krea2_expression_helper_v1.safetensors`、`krea2_natural_expressions_V2.safetensors`、`Krea2Rella_c1-st8000.safetensors`、`light_c1-st2000.safetensors`、`si_(wooupp)_000001000.safetensors`、`wlop_c1-st4000.safetensors`、`z3zz4-k2-4_c1-st5000.safetensors`。

⚠ Krea2 的表情 LoRA（512 tensors，`diffusion_model.blocks.*`）与 Qwen 2.1（384 tensors，`diffusion_model.transformer_blocks.*`）**架构不兼容，不能混用**。

## 4. 自定义节点（非模型，但工作流依赖）

- 本仓库 `custom_nodes/ExprLab/` → 复制到 `ComfyUI/custom_nodes/ExprLab/`，**重启后端**后生效（节点 `ExprLabPicker`、`ExprLabBatch`）。
- 作者官方 Expressions Sheet 工作流依赖 KJNodes 的 `ResizeAndPadImage` / `ImageBlend`（ComfyUI-Manager 安装 `ComfyUI-KJNodes`）。
- 画风选择分支参考 `@画风图鉴（StyleLab 分支）.json` 依赖 StyleLab 自定义节点；本仓库的 ExprLab 分支机制与之相同（`ExecutionBlocker` 挡住未选分支）。

## 5. 输入图

工作流默认引用 `input/_expr_src.png`（1168×1704 半身像）与 `input/A_PASS1_dressed.png`（汉服全身）；图鉴模式需 1344×768 中灰(128)垫边画布（脚本 `scripts/build_exprlab_workflows.py` / `qwen_test.py` 会自动生成）。**图片同样不入库**，换成你自己的角色图即可。
