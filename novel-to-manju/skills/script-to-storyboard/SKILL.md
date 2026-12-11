---
name: script-to-storyboard
description: "从分场剧本 script.json 和设定集 bible.json 生成分镜表 storyboard.json（镜头、画面描述、运镜、台词、时长），是小说转漫剧工作流的第 04 步。当用户说『根据剧本生成分镜』『拆分镜头』『做分镜表』，或需要为画面生成准备逐格提示词时使用。可独立使用（只需剧本+设定集），也可作为流水线一环。"
---

# Script-to-Storyboard（剧本 → 分镜）

> 版本：1.0.0 ｜ 流水线第 04 步 ｜ 契约：输入 `script/v1` + `bible/v1` → 输出 `storyboard/v1`

## Overview

把剧本拆成**逐镜头分镜表**。每条 `visual_prompt` 自带风格关键词、可直接送图像模型——这是保证整部漫剧画风统一、角色形象一致的关键环节。规则固化在 `references/storyboard-guide.md`，你核对报告即可，不需要导演专业知识。

## When to use

- 已有剧本（和设定集），要拆镜头
- 画面生成前，需要逐格提示词
- 只想单独做分镜这一步

## 工作流

1. 读 `../novel-to-manju-contracts/references/contracts-guide.md` 的 `storyboard` 节。
2. 读 `references/storyboard-guide.md`（beat→shot 映射、风格关键词拼接、duration 估算等规则）。
3. 读 `<项目目录>/03-bible/bible.json` 取 `style.keywords` 与角色 `appearance`（若没有设定集，先跑 `script-to-bible` 或用默认风格）。
4. 从 `<项目目录>/02-script/script.json` 逐 scene 逐 beat 生成 shot，产出 `04-storyboard/storyboard.json`。
5. 验收：`python3 <workspace>/novel-to-manju/skills/novel-to-manju-contracts/scripts/acceptance_check.py <项目目录> --stages project,script,bible,storyboard`，退出码 0 才算完成。
6. 更新 `project.json` 的 `pipeline.storyboard.status=done`。

## 关键约束

- ✅ 每条 `visual_prompt` 都拼接 bible 的 `style.keywords`
- ✅ **【核心】有角色的镜头，其表情神态动作必须查该角色 `expression_profile.expression_map[emotion]`，禁止裸写情绪词**——开朗的笑与清冷的笑必须明显不同
- ✅ `scene_id` / `beat_ids` 指向真实剧本实体（验收会查）
- ✅ 对白镜头的 `speaker` 在该 shot 的 `character_ids` 里（防配音串音）
- ✅ `duration_ms` 合理（2000–6000ms）
- ❌ 不要写抽象心理描写进画面提示词
- ❌ 不要中途换风格关键词

## 独立使用示例

用户：「根据剧本生成分镜表」
→ 读 script.json + bible.json → 按规则拆镜头 → 产出 storyboard.json → 验收 → 交付。

## Resources

### references/
- `storyboard-guide.md` — 分镜生成规则（映射 + 硬性规则 + 常见坑）

### 依赖
- 契约：`../novel-to-manju-contracts`（script/v1、bible/v1、storyboard/v1）
- 上游：`script-to-bible` 模块（提供风格基线）
- 验收：`../novel-to-manju-contracts/scripts/acceptance_check.py`
