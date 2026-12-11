# 合成成片规则（行业知识固化）

把画面帧（`frames.json` + 图片）、音频（`audio.json` + 音频）、字幕合成最终漫剧视频 `final.json` + mp4。用 ffmpeg 完成，规则固化如下。

## 合成流水线

对每个镜头 shot（按 `storyboard.shots[].index` 顺序）：

1. **静态图 → 视频片段**：画面图 + `duration_ms` → 一段视频。默认加轻微 Ken Burns（缓慢缩放/平移）让静态图有动感（漫剧常用手法）。
2. **配音对齐**：该镜头的 `voice` 轨音频叠加到片段（对齐 `start_ms`）。
3. **音效/BGM**：`sfx` 轨对应该镜头；`bgm` 全局铺底（音量压低，如 0.15）。
4. **字幕**：对白/旁白文字生成 srt 字幕，时间对齐镜头。
5. **拼接**：所有片段按顺序 concat，Bearers 转场（`transition_out` 可选实现）。

## 硬性规则（验收会查）

1. **`final.json` 的 `shot_timeline` 必须覆盖 storyboard 所有 shot**，时间连续无重叠：`start_ms[i] = end_ms[i-1]`，`end_ms = start + duration_ms`。
2. **`duration_ms` 与 storyboard 一致**：每个镜头时长 = 分镜里该 shot 的 `duration_ms`。
3. **`video_path` 文件必须真实存在**（验收会查）。
4. **字幕文件存在时，`subtitle_file` 路径要正确**。
5. **分辨率/比例与 bible.style.aspect_ratio 一致**（16:9 → 1920x1080）。
6. **缺图/缺音频时的降级**：
   - 画面缺失 → 用纯色占位帧（不中断合成），在 notes 记录
   - 音频缺失 → 该镜头静音，在 notes 记录
   - 降级项要写进 `final.json` 的 `notes`，便于后续补做

## ffmpeg 关键命令（assemble_video.py 已封装）

```bash
# 静态图 + 时长 → 片段（Ken Burns 缓动）
ffmpeg -loop 1 -i shot.png -t 4 -vf "scale=1920:1080,zoompan=z='min(zoom+0.0005,1.05)':d=96" -c:v libx264 -pix_fmt yuv420p seg.mp4

# 画面 + 配音 → 合并片段
ffmpeg -i seg.mp4 -i voice.mp3 -c:v copy -c:a aac -shortest seg_av.mp4

# 拼接所有片段
ffmpeg -f concat -safe 0 -i list.txt -c copy output.mp4

# 烧录字幕
ffmpeg -i output.mp4 -vf "subtitles=sub.srt" final.mp4
```

## 工作流

1. 读 `../novel-to-manju-contracts/references/contracts-guide.md` 的 `final` 节。
2. 读本规则。
3. **合成**：`python3 scripts/assemble_video.py <项目目录> [--no-video]`（有 ffmpeg 就真出 mp4；`--no-video` 只生成清单与时间线，用于无 ffmpeg 环境）。
4. 产出 `07-final/final.json` + `07-final/output.mp4` + `07-final/subtitles.srt`。
5. 验收：`acceptance_check.py <项目目录> --stages project,script,bible,storyboard,frames,audio,final`（会查 timeline 覆盖/连续/与实际一致 + 视频文件存在）。
6. 更新 `project.json` 的 `pipeline.final.status=done`。

## 常见坑

- timeline 时间断档或重叠 → 验收 FAIL，成片会跳帧。
- 时长没用 storyboard 的值 → 音画不同步。
- 缺图直接跳过 → 镜头数对不上；要用占位帧补位。
- 字幕没烧录 → 用户看不懂对白（漫剧通常要有字幕）。
