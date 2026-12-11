---
name: frames-to-video
description: "把画面帧、配音、字幕合成为最终漫剧视频 final.json + mp4，是小说转漫剧工作流的第 07 步（收口）。当用户说『合成漫剧』『生成成片』『把分镜画面和配音拼成视频』，或需要最终视频文件时使用。可独立使用（只需分镜+画面+音频清单），也可作为流水线最后一步。用 ffmpeg 真实出片，缺图缺音自动降级。"
---

# Frames-to-Video（合成成片）

> 版本：1.0.0 ｜ 流水线第 07 步（收口）｜ 契约：输入 `storyboard/v1`+`frames/v1`+`audio/v1` → 输出 `final/v1` + mp4

## Overview

把前面所有模块的产物拼成**最终漫剧视频**。用 ffmpeg 完成：静态图加轻微 Ken Burns 动感、叠加配音、烧录字幕、拼接成片。规则固化在 `references/video-guide.md`。这是整条流水线的收口，也可独立使用。

## When to use

- 已有分镜/画面/音频，要生成最终视频
- 漫剧成片、导出 mp4
- 只想单独做合成这一步

## 工作流

1. 读 `../novel-to-manju-contracts/references/contracts-guide.md` 的 `final` 节。
2. 读 `references/video-guide.md`（timeline 连续性、降级策略、ffmpeg 命令）。
3. **合成**：
   ```bash
   python3 <skill>/scripts/assemble_video.py <项目目录> [--fast] [--no-video]
   ```
   - `--fast`：640x360  ultrafast，快速验证流程用
   - `--no-video`：无 ffmpeg 时只出清单+字幕
   - 产出 `07-final/final.json`、`subtitles.srt`、`output.mp4`
4. 验收：`python3 <workspace>/novel-to-manju-contracts/scripts/acceptance_check.py <项目目录> --stages project,script,bible,storyboard,frames,audio,final`，退出码 0 才算完成（timeline 覆盖/连续 + 视频文件存在）。
5. 更新 `project.json` 的 `pipeline.final.status=done`。

## 关键约束

- ✅ `shot_timeline` 覆盖所有 shot，时间连续无重叠，每镜时长 = storyboard 的 `duration_ms`
- ✅ 分辨率/比例与 bible 的 `aspect_ratio` 一致
- ✅ 字幕烧录进视频（漫剧对白需要字幕）
- ✅ 缺图用纯色占位、缺音静音，降级项写入 `final.json.notes`
- ❌ 不要用错误的时长导致音画不同步
- ❌ 不要跳过缺失镜头（用占位补位）

## 环境

当前环境有 ffmpeg（`/opt/homebrew/bin/ffmpeg`），可真实出片。没有 ffmpeg 时用 `--no-video` 仍产出可验收的清单与字幕。

## 独立使用示例

用户：「把这些画面和配音合成视频」
→ 读清单 → assemble_video → 验收 → 交付 mp4。

## Resources

### scripts/
- `assemble_video.py` — ffmpeg 合成（Ken Burns + 配音 + 字幕 + 拼接），支持 --fast/--no-video

### references/
- `video-guide.md` — 合成规则（timeline + 降级 + ffmpeg 命令）

### 依赖
- 契约：`../novel-to-manju-contracts`（storyboard/frames/audio/final）
- 验收：`../novel-to-manju-contracts/scripts/acceptance_check.py`
