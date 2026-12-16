# 相关参数速查（实测值）

所有数值来自本机 RTX 5060 Ti 16GB / Qwen-Image 2.1 int8 实测，改参数前先看这里。

## 采样（关键）

| 项 | 值 | 说明 |
|---|---|---|
| steps | **25** | 官方 KSampler 标准值。**8 步 Turbo 会写实弱、糊字、构图漂移** |
| sampler_name | `euler` | |
| scheduler | `simple` | |
| cfg | `1.0` | Qwen 2.1 蒸馏模型，不要调高 |
| denoise | `1.0` | |
| seed | `20251213` | 工作流里固定；`ExprLabBatch` 用 42，随机槽按种子抽 |
| resolution | `1024` | `TextEncodeQwenImage21` 参考图缩放目标边长 |
| 图鉴画布 | `1344×768`，中灰 `(128,128,128)` 垫边 | `ResizeAndPadImage`；灰底不对会留灰块/边界痕 |

单张 25 步约 28–33s，8 连发 225s（约 28s/张）；ControlNet 类约 55s。

## LoRA 强度

| LoRA | 强度 | 备注 |
|---|---|---|
| `Qwen2.1_Anime_consistency` | 0.7 | 单张表情编辑默认叠加，MAE 4.11→2.58、脸 MAE 11.84→6.44 |
| `Qwen2.1 一致性无偏移_GH_V1.0` | 0.7 | 换背景保脸 |
| `expressions_qwen_edit` | 1.0 | 图鉴 3×2，配中文 6 表情提示词 |
| `character-sheet-...-e9` | 1.0 | 角色设定图 3×2 |
| `Qwen2.1_万物移除Remove_GH` | 1.0 | 局部移除 |
| `Qwen2.1_扩图_GH_3750` | 1.0 | 配 GH 填充模式 |
| `VNCCS_QI2_PoseStudioV1.1` | 1.0 | 多图姿势迁移 |
| `QI2.1_AnyAngle` | 0.6 也花屏 | 不建议直接文生/编辑式提示 |

## 节点参数

- `ExprLabPicker`：`模式` = 单张编辑 / 四宫格 2×2 / 图鉴 3×2；`表情` 存 item id（多选用逗号），留空按 `随机种子` 抽；`保留句` 默认 `她的脸型、脸部朝向、发型、姿势与手势、服装、背景和画风都完全保持不变。`
- `ExprLabBatch`：`张数` = 4 张 / 8 张；`表情1..8` 为槽位（槽位号 = 分支号），`（未选）` 或超出张数的槽位输出 `ExecutionBlocker(None)` → 对应分支整条跳过；`🎲 随机` 按种子抽且尽量不与前面槽位重复；输出 `提示词1..8` + `说明`。
- 面板路由：`GET /exprlab/library`、`/exprlab/build`、`/exprlab/batch_build`、`/exprlab/reload`、`/exprlab/thumb/{id}.jpg`。
- 表情库：`custom_nodes/ExprLab/presets/expr_library.json`（25 项：24 实测表情 + neutral；字段 `id/cn/group/detail/sheet`），改文件后面板点「↻ 重读库」即生效。

## 提示词写法

`只修改图中女孩的表情：<眉毛/眼睛/嘴巴/脸颊分别写清楚>。` + 保留句。不要只写「开心一点」。
偏弱表情的实测修正：鼓腮要写「青蛙鼓气、脸颊鼓得又圆又大」；嫌弃写「半月眼+鼻子皱起」；尴尬加「冷汗+露牙尬笑」；恳求加「眼睛睁到最大水汪汪+咬下唇」。

## 已知坑

1. 必须 25 步 euler/simple/CFG1，8 步 Turbo 质量差。
2. 多行长列表 / 小号价格数字第 4 行起崩字；3 行以内大字稳。
3. 写实化（动漫→真人）质感好但手部多指、构图会漂移。
4. ControlNet Union 直接喂人偶线条图（或人偶→Canny）只复刻人偶；姿势迁移优先「多图 + PoseStudio LoRA」。
5. Expressions Sheet 官方英文触发词在动漫图上网格只占左 2/3；改中文 6 表情提示词两 seed 均满幅干净。
6. Expressions Sheet 图鉴自定义非训练集 6 表情会飘成上 4 下 3，建议用默认/近似训练集组合。
7. 四宫格一次最多 2×2；不能顺手改姿势/头部朝向（构图锁死），改动作走多图姿势迁移。
8. 加自定义节点后需重启 ComfyUI 后端才加载；桌面端可用自己的界面重启，headless 需按原参数带 `--extra-model-paths-config` 等启动。
