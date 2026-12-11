---
name: script-to-audio
description: "从分镜表 storyboard.json 和设定集 bible.json 生成配音/音效清单 audio.json（角色配音、旁白、音效、BGM），是小说转漫剧工作流的第 06 步。当用户说『生成配音』『给剧本配音』『加音效和背景乐』，或需要为漫剧准备音频轨时使用。可独立使用（只需分镜+设定集），也可作为流水线一环。核心保证声线由角色性格决定、情绪传递到位。"
---

# Script-to-Audio（配音 / 音效）

> 版本：1.0.0 ｜ 流水线第 06 步 ｜ 契约：输入 `storyboard/v1` + `bible/v1` → 输出 `audio/v1` + 音频

## Overview

把分镜里的对白/旁白/音效转成**音频轨清单**。延续"人物维度"设计：画面由性格控制表情，声音由性格控制声线——同一句"你终于来了"，清冷女声与开朗女声的语速/语调/气息完全不同。规则固化在 `references/audio-guide.md`。

## When to use

- 已有分镜表，要生成配音/音效/BGM
- 漫剧合成前，需要音频轨
- 只想单独做音频这一步

## 工作流

1. 读 `../novel-to-manju-contracts/references/contracts-guide.md` 的 `audio` 节。
2. 读 `references/audio-guide.md`（声线=性格、情绪调制、三类音轨规则）。
3. **建清单**（零依赖脚本）：
   ```bash
   python3 <skill>/scripts/build_audio_manifest.py <项目目录>
   ```
   生成 `06-audio/audio.json`，全部 `status=pending`。每条 voice 轨的 `notes` 写明"声线 + 表演基调 + 情绪调制"的 TTS 指令。
4. **逐轨生成音频**（TTS / 音效库 / BGM）：
   - voice：按 `text` + `notes` 的声线情绪指令合成，保存到 `file_path`
   - sfx / bgm：按 `text` 描述生成或取素材
   - 生成后把 `status` 改为 `generated`。
5. 验收：`python3 <workspace>/novel-to-manju/skills/novel-to-manju-contracts/scripts/acceptance_check.py <项目目录> --stages project,script,bible,storyboard,frames,audio`，退出码 0 才算完成（voice 覆盖 + emotion 传递 + 文件存在）。
6. 更新 `project.json` 的 `pipeline.audio.status=done`。

## 关键约束

- ✅ 每条对白/旁白都有 voice 轨，台词原文不漏
- ✅ voice 轨的 `emotion` 与分镜镜头一致（验收会查）
- ✅ 声线来自 bible 的 `voice`，情绪调制参考 `expression_profile.baseline`
- ✅ `status=generated` 的音频文件必须真实存在
- ❌ 不要漏台词、不要串角色声线
- ❌ 无 TTS 能力时保持 `pending`，不要伪装已生成

## 环境提示

实际 TTS 需要语音合成服务。本模块先把清单与规则落地；若无 TTS 能力，tracks 保持 `pending`，`notes` 已备好可直接用于批量合成。验收脚本在未生成时不报失败，只检查结构与引用。

## 独立使用示例

用户：「给这个剧本配音，加音效」
→ 建清单 → 逐轨合成 → 改 status → 验收 → 交付。

## Resources

### scripts/
- `build_audio_manifest.py` — storyboard + bible → audio.json 清单（零依赖，幂等）

### references/
- `audio-guide.md` — 配音音效规则（声线性格调制 + 情绪映射 + 常见坑）

### 依赖
- 契约：`../novel-to-manju-contracts`（storyboard/v1、bible/v1、audio/v1）
- 验收：`../novel-to-manju-contracts/scripts/acceptance_check.py`
