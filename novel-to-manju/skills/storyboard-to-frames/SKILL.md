---
name: storyboard-to-frames
description: "把分镜表 storyboard.json 转成逐格画面图片与清单 frames.json，是小说转漫剧工作流的第 05 步。当用户说『根据分镜生成画面』『生成每格图片』『把分镜画出来』，或需要为漫剧准备静态画面帧时使用。可独立使用（只需分镜+设定集），也可作为流水线一环。核心保证角色形象、性格表情、画风三重一致。"
---

# Storyboard-to-Frames（分镜 → 画面）

> 版本：1.0.0 ｜ 流水线第 05 步 ｜ 契约：输入 `storyboard/v1` + `bible/v1` → 输出 `frames/v1` + 图片

## Overview

把分镜表转成**逐格画面图片**。最大风险是不一致（角色变样、画风漂移、性格表情丢失），因此本模块把上游已备好的提示词**原样保留**并强化一致性规则。规则固化在 `references/frames-guide.md`。

## When to use

- 已有分镜表，要生成每格画面
- 漫剧合成前，需要静态画面帧
- 只想单独做画面生成这一步

## 工作流

1. 读 `../novel-to-manju-contracts/references/contracts-guide.md` 的 `frames` 节。
2. 读 `references/frames-guide.md`（三重一致性 + 硬性规则）。
3. **建清单**（零依赖脚本）：
   ```bash
   python3 <skill>/scripts/build_frame_manifest.py <项目目录>
   ```
   生成 `05-frames/frames.json`，每格 `status=pending`，`prompt_used` = 分镜的 `visual_prompt` **原文**（含 appearance + 性格表情 + 风格关键词）。
4. **逐格生成图片**（图像工具）：
   - bible 有 `characters[].reference_image` → 用 `edit_image` + 参考图锁定形象，提示词沿用 `prompt_used`
   - 无参考图 → 用 `generate_image`，提示词沿用 `prompt_used`
   - 保存到 `frames.json` 里对应的 `image_path`。
5. 生成后把对应 `status` 改为 `generated`（可批量用脚本改 JSON）。
6. 验收：`python3 <workspace>/novel-to-manju/skills/novel-to-manju-contracts/scripts/acceptance_check.py <项目目录> --stages project,script,bible,storyboard,frames`，退出码 0 才算完成（会查 shot 覆盖 + generated 帧文件真实存在）。
7. 更新 `project.json` 的 `pipeline.frames.status=done`。

## 关键约束

- ✅ frames 覆盖 storyboard 每个 shot，一一对应
- ✅ `prompt_used` 原样保留分镜提示词，**不删改** appearance / 性格表情 / 风格关键词
- ✅ `status=generated` 的图片文件必须真实存在（验收会查）
- ✅ 有角色定妆图时优先用它做参考（锁定形象最有效）
- ✅ 全程用同一图像模型/参数，避免画风漂移
- ❌ 不要把提示词简写成"一个人站在天台"
- ❌ 不要漏镜头（合成时会缺帧）

## 图像与本项目环境

当前会话图像默认 provider 为 google（`gemini-3.1-flash-image`）。除非用户明确指定其他 provider/模型，调用图像工具时不要传 provider/model。生成图片会直接作为会话附件并可能保存到工作区；如需保存到项目路径，把图片复制到 `frames.json` 指定的 `image_path`。

## 独立使用示例

用户：「根据分镜生成画面」
→ 建清单 → 逐格生成图 → 改 status → 验收 → 交付。

## Resources

### scripts/
- `build_frame_manifest.py` — storyboard → frames.json 清单（零依赖，幂等）

### references/
- `frames-guide.md` — 画面生成规则（三重一致性 + 硬性规则 + 常见坑）

### 依赖
- 契约：`../novel-to-manju-contracts`（storyboard/v1、bible/v1、frames/v1）
- 验收：`../novel-to-manju-contracts/scripts/acceptance_check.py`
