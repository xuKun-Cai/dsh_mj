# 配音与音效生成规则（行业知识固化）

从 `storyboard.json` + `bible.json` 生成 `audio.json`（配音轨 voice / 音效轨 sfx / 背景乐轨 bgm）。音频是漫剧"角色活起来"的另一半——画面有性格，声音也要有性格。规则固化如下。

## 声线：性格决定"怎么说话"

| 来源字段 | 用途 |
|----------|------|
| `bible.characters[].voice` | 基础声线（如「清冷女声，克制」「低沉男声，成熟稳重」）——每个角色的声音身份 |
| `storyboard.shots[].audio.emotion` | 情绪（喜悦/愤怒/沉重…）——影响表演 |
| `bible.characters[].expression_profile.baseline` | 表演基调——影响语气收敛/外放 |

**关键**：同一个「喜悦」，开朗角色语速快、音调上扬、气息外放；清冷角色语速平缓、音调几乎不变、气息克制。TTS 生成时把"声线 + 情绪 + 基调"一起写进 voice 指令。

### 情绪→声音调制参考表

| 情绪 | 声音表现 |
|------|----------|
| 喜悦 | 开朗：语速快、音调上扬、带笑意；清冷：语速不变、音调微升即收、气息克制 |
| 愤怒 | 开朗/外放：音量提高、语速快；内敛：音量压低、咬字加重、语速放慢 |
| 悲伤 | 语速慢、气息弱、句尾下沉；内敛者更克制（几乎无颤音） |
| 沉重 | 语速慢、停顿多、音量低 |
| 紧张 | 语速略快、气息浅、句尾上扬 |
| 坚定 | 语速稳、咬字清晰、音量平稳有力 |
| 冷静 | 语速平稳、音调低、几乎无起伏 |

## 三类音轨

| type | 内容 | 来源 |
|------|------|------|
| `voice` | 角色配音 / 旁白 | 镜头 `audio.dialogue`（speaker + emotion）或 `audio.narration` |
| `sfx` | 环境音/动作音 | 镜头 `audio.sfx[]`（如「雨声」）；无明确标注时按场景推断 |
| `bgm` | 背景乐 | 全局一条，按题材（悬疑/温馨/激昂）选 |

## 硬性规则（验收会查）

1. **每条对白必须生成一条 voice 轨**：`text` = 台词原文，`speaker`/`character_id` 对齐镜头，不能漏。
2. **voice 轨的 `emotion` 与镜头一致**：验收会核对 `audio.emotion` 是否传到了 track。
3. **旁白也生成 voice 轨**：`text` = 旁白文本，`character_id` 可空（ narrator）。
4. **sfx 轨覆盖镜头 `audio.sfx[]`**：标注了就要有对应轨。
5. **bgm 全局一条**：`shot_id` 为空。
6. **`file_path` 必填**：相对项目根目录，如 `06-audio/shot-003-voice.mp3`。
7. **`status` 语义**：`pending`（清单已建，音频未生成）/ `generated`（已生成，文件存在）/ `approved`（人工通过）。

## 工作流

1. 读 `../novel-to-manju-contracts/references/contracts-guide.md` 的 `audio` 节。
2. 读本规则。
3. 建清单：`python3 scripts/build_audio_manifest.py <项目目录>` → `06-audio/audio.json`（全部 `status=pending`，voice 轨带 `voice`/`emotion` 调制说明写进 `notes`）。
4. 逐轨生成音频（TTS / 音效库 / BGM）：
   - voice：`text` + 声线 + 情绪调制 → 生成语音 → 保存到 `file_path`
   - sfx/bgm：按描述生成或取素材 → 保存到 `file_path`
   - 生成后把 `status` 改为 `generated`。
5. 验收：`acceptance_check.py <项目目录> --stages project,script,bible,storyboard,frames,audio`（会查 voice 覆盖 + emotion 传递 + 文件存在）。
6. 更新 `project.json` 的 `pipeline.audio.status=done`。

## TTS 与环境提示

实际语音合成需要 TTS 服务（如本地 Whisper 反向 / 云 TTS API）。本模块先把清单与规则落地；若无 TTS 能力， tracks 保持 `pending`，不伪装成已生成。清单里 `notes` 会写明每条轨的"声线+情绪"合成指令，配置 TTS 后可直接按 notes 批量生成。

## 常见坑

- 台词漏轨 → 成片缺声音，验收 FAIL。
- `emotion` 没传到 track → 配音没情绪，所有人一个调。
- 声线用错角色 → 串音（张冠李戴）。
- `status=generated` 但文件不存在 → 验收 FAIL。
