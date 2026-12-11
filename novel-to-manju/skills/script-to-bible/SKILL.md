---
name: script-to-bible
description: "从分场剧本 script.json 生成设定集 bible.json（角色表、场景表、画风规范），是小说转漫剧工作流的第 03 步。当用户说『根据剧本生成设定集』『提取角色和场景设定』『确定画风』，或需要为后续分镜/画面生成准备风格与形象规范时使用。可独立使用（只需剧本），也可作为流水线的一环。"
---

# Script-to-Bible（剧本 → 设定集）

> 版本：1.0.0 ｜ 流水线第 03 步 ｜ 契约：输入 `script/v1` → 输出 `bible/v1`

## Overview

从剧本提取并生成**设定集**——它是整部漫剧"风格与形象的单一真相源"。下游分镜和画面生成依赖它保证：同一角色每格都长一样、整部剧画风统一。规则已固化在 `references/bible-guide.md`，你只需核对，不需要美术专业知识。

## When to use

- 已有剧本，要提取角色/场景/画风
- 进入分镜或画面阶段前，需要先定风格基线
- 只想单独生成设定集（不需要走完整流程）

## 工作流

1. 读 `../novel-to-manju-contracts/references/contracts-guide.md` 的 `bible` 节。
2. 读 `references/bible-guide.md`（角色 id 对齐、appearance 具体化、keywords 非空等硬性规则）。
3. 从 `<项目目录>/02-script/script.json` 提取：
   - 角色：所有 `beats[].character_id` → `char-001`…，推断 appearance/personality/voice
   - **表演档案**：为每个角色生成 `expression_profile`（baseline + expression_map + motion_style）。同一情绪在不同性格下必须明显不同——开朗的笑（咧嘴露齿、身体前倾）vs 清冷的笑（唇角极轻上扬、眼神稍亮即收）。详见 `references/bible-guide.md`。
   - 场景：所有 `scenes[].location_id` → `loc-001`…，结合动作描写补全环境
   - 画风：从题材推断 `style.keywords` / `palette` / `aspect_ratio`（用户有偏好以用户为准）
4. 产出 `<项目目录>/03-bible/bible.json`（严格遵循 `bible/v1`）。
5. 验收：`python3 <workspace>/novel-to-manju/skills/novel-to-manju-contracts/scripts/acceptance_check.py <项目目录> --stages project,script,bible`，退出码 0 才算完成。
6. 更新 `project.json` 的 `pipeline.bible.status=done`。

## 关键约束

- ✅ 角色/场景 id 与剧本**完全一致**（验收会查）
- ✅ `appearance` 具体到可视觉化的外貌特征，不写抽象形容词
- ✅ **每个角色都有 `expression_profile`，且 `expression_map` 覆盖其所有对白情绪**（验收会查）
- ✅ 不同角色的同一情绪表现**明显不同**（性格调制，这是"人物维度"的核心）
- ✅ `style.keywords` 非空（4-8 个），会拼进每条画面提示词
- ✅ 每个有对白的角色写 `voice`
- ❌ 不要发明剧本里没有的角色
- ❌ 不要用抽象风格词（"好看""高级"）代替具体关键词

## 独立使用示例

用户：「根据这个剧本生成设定集」
→ 读 script.json → 按规则提取角色/场景/画风 → 产出 bible.json → 验收 → 交付。

## Resources

### references/
- `bible-guide.md` — 设定集生成规则（提取方法 + 硬性规则 + 常见坑）

### 依赖
- 契约：`../novel-to-manju-contracts`（script/v1、bible/v1）
- 验收：`../novel-to-manju-contracts/scripts/acceptance_check.py`
