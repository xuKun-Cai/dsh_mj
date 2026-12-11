# 数据契约填写指南（易读版）

权威 schema 位于 `<workspace>/novel-to-manju/contracts/*.schema.json`，最小完整示例位于 `contracts/examples/*.json`。本文件是便于阅读的字段速查；冲突时以 schema 为准。

## 通用字段

所有契约顶层都有：
- `schema`：固定标识（如 `novel/v1`），用于版本兼容判断
- `version`：语义版本
- `project_id`：与 `project.json` 一致

命名规则：
- id：短横线小写英文 + 序号，如 `char-001`、`ch-001`、`sc-001`、`shot-001`、`loc-001`、`beat-001`
- 时间：ISO 8601 带时区，如 `2026-12-11T13:44:50+08:00`
- 文件路径：相对项目根目录的 POSIX 路径，如 `05-frames/shot-001.png`

---

## project.json（project/v1）

项目元信息与流水线状态。必填：`schema`、`version`、`project_id`、`title`、`created_at`、`pipeline`。

`source.type` 取值：`generated`（AI生成）/ `imported`（外部导入）/ `manual`（手工）。

`pipeline` 是一个对象，key 为阶段名（import / novel / script / bible / storyboard / frames / audio / final），value：
- `status`：`pending` / `in_progress` / `done` / `skipped`
- `output`：输出文件路径
- `updated_at`：更新时间

## novel.json（novel/v1）

规范化小说文本。必填：`schema`、`version`、`project_id`、`title`、`chapters`。

- `synopsis`：故事梗概
- `metadata`：`genre`、`tags`、`author`、`source_file`
- `characters`：角色简表 `{id, name, role, description}`
- `chapters[]`：`{id, index, title, paragraphs[]}`
  - `paragraphs[]`：`{type, text, speaker?}`，type 取值 `narration`（旁白）/ `dialogue`（对白）/ `thought`（心理）/ `scene`（场景描写）。对白/心理时 `speaker` 必填。

## script.json（script/v1）

分场剧本。必填：`schema`、`version`、`project_id`、`title`、`scenes`。

- `source_chapters[]`：来源章节 id
- `scenes[]`：`{id, index, heading, location, time, location_id?, summary?, beats[]}`
- `beats[]`（剧情节拍，按时间顺序）：
  - `type`：`action` / `dialogue` / `narration` / `transition`
  - `character_id`、`speaker`、`text`、`action`、`emotion`、`note`

改编要点：把小说的叙述性段落转成「动作 + 台词 + 情绪」，每条台词带 `emotion` 供配音使用；场景关联 `location_id` 供设定集与分镜复用。

## bible.json（bible/v1）

设定集。必填：`schema`、`version`、`project_id`、`style`、`characters`、`locations`。

- `style`：`{name, description, palette[], keywords[], aspect_ratio}` —— `keywords` 会拼进所有画面提示词，是风格一致性的关键
- `characters[]`：`{id, name, role, appearance, personality, expression_profile, outfits[], voice, reference_image?}`
  - `appearance` 用于角色形象一致性，`voice` 供配音
  - `expression_profile`（性格→表演调制档案，**关键**）：`{baseline, expression_map, motion_style}`
    - `baseline`：表演基调（如「清冷克制」/「开朗外放」）
    - `expression_map`：情绪→具体表情神态动作，key 为 emotion 取值（如「喜悦」），value 为该性格下的外化表现。**开朗的笑与清冷的笑差异必须在这里体现**
    - `motion_style`：动作节奏与幅度（如「幅度小、克制」/「幅度大、灵动」）
  - 分镜生成时，对白镜头必须查该角色 `expression_map[emotion]` 拼进画面提示词，而非裸写情绪词
- `locations[]`：`{id, name, description, reference_image?}`
- `props[]`：`{id, name, description}`

## storyboard.json（storyboard/v1）

分镜表。必填：`schema`、`version`、`project_id`、`shots`。

- `aspect_ratio`：画面比例（与 bible.style 一致）
- `shots[]`：`{id, index, scene_id, beat_ids[], duration_ms, camera, visual_prompt, character_ids[], location_id, audio{}, transition_out}`
  - `visual_prompt`：画面描述，**应自带风格关键词**，可直接用于图像生成
  - `audio`：`{dialogue, speaker, emotion, narration, sfx[]}`
  - `duration_ms`：镜头时长，影响成片节奏

## frames.json（frames/v1）

画面清单。必填：`schema`、`version`、`project_id`、`frames`。

- `style_keywords[]`：本次生成用的风格关键词
- `frames[]`：`{shot_id, image_path, prompt_used?, seed?, status, notes?}`
  - `status`：`pending` / `generated` / `approved` / `revision`

## audio.json（audio/v1）

音频清单。必填：`schema`、`version`、`project_id`、`tracks`。

- `tracks[]`：`{id, type, shot_id?, character_id?, text?, emotion?, file_path, duration_ms?, status, notes?}`
  - `type`：`voice`（配音）/ `sfx`（音效）/ `bgm`（背景乐）
  - `notes`：合成指令「声线 + 表演基调 + 情绪调制」，供 TTS 使用；声线来自 bible 的 `voice`，情绪用 `expression_profile` 调制（开朗/清冷的同一种情绪声音表现不同）

## final.json（final/v1）

成片清单。必填：`schema`、`version`、`project_id`、`video_path`、`duration_ms`、`shot_timeline`。

- `resolution`、`fps`、`subtitle_file`
- `shot_timeline[]`：`{shot_id, start_ms, end_ms}` —— 镜头拼接时间线，供校验与二次剪辑
