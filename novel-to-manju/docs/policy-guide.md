# 规则策略层使用指南

整套工作流每一步都可以单独配置规则，也可以配置整条流水线的全局规则。策略是可选的——不配置就用内置默认；配置后按层级覆盖生效。

## 目录结构

```
novel-to-manju/
├── policies/                      # 全局默认策略（对所有项目生效）
│   ├── pipeline.json              # 全局策略：整部剧统一规则
│   └── stages/                    # 各步骤策略（只写差异项）
│       ├── novel.json  script.json  bible.json
│       ├── storyboard.json  frames.json  audio.json  video.json
└── projects/<项目id>/
    └── policies/                  # 项目自己的策略（覆盖全局默认）
        ├── pipeline.json
        └── stages/...
```

## 三层覆盖规则

```
内置默认 (代码 BUILTIN)
   ↓ 覆盖
全局策略 policies/pipeline.json（顶层 or 项目）
   ↓ 覆盖
步骤策略 policies/stages/<step>.json（顶层 or 项目）
```

- **深度合并**：对象递归合并，叶子值覆盖。例如全局 `duration_ms={min:2000,max:6000,chars:230}`，步骤写 `{max:4000}`，结果为 `{min:2000,max:4000,chars:230}`。
- **步骤只写差异**：没写的字段自动继承全局。
- **项目优先**：项目自己的 `policies/` 覆盖顶层的 `policies/`（同层内仍是步骤覆盖全局）。
- **JSON 格式**：拼错字段会被 `validate_policy.py` 抓到（schema 设了 `additionalProperties: false`）。

## 策略字段一览

### creation（创作参数）
| 步骤 | 字段 |
|---|---|
| novel | `chapter_count`、`style`、`synopsis_required` |
| script | `dialogue_density`、`externalize_thought`、`max_chars_per_line` |
| bible | `personality_modulation_strength`、`require_expression_profile`、`style_keywords_count`、`aspect_ratio` |
| storyboard | `duration_ms.{min,max,dialogue_ms_per_char}`、`camera_style`、`use_expression_profile` |
| frames | `preserve_prompt_verbatim`、`prefer_reference_image` |
| audio | `bgm_volume`、`voice_emotion_modulation`、`subtitle_required` |

### execution（执行策略）
| 分组 | 字段 |
|---|---|
| strictness | `require_acceptance_between_stages`、`fail_on_warning`、`allow_degradation` |
| tools | `image_provider`、`image_model`、`tts_provider`、`video_encoder` |
| degradation | `missing_image`(placeholder/skip/fail)、`missing_audio`(silence/skip/fail) |

完整定义见 `contracts/policy.schema.json`。

## 常用操作

### 1. 查看某步骤最终生效的策略（含来源追踪）

```bash
python3 skills/novel-to-manju-contracts/scripts/resolve_policy.py storyboard --explain
```

`--explain` 会显示每个字段的值和来源（builtin / pipeline / stage），便于调试覆盖关系。加 `--project <项目目录>` 让项目策略参与合并：

```bash
python3 .../resolve_policy.py novel --project projects/my-story --explain
```

### 2. 修改规则

- 改**整部剧统一规则** → 编辑 `policies/pipeline.json`
- 改**某一步的规则** → 编辑 `policies/stages/<step>.json`，只写要覆盖的字段
- 只针对**某个项目** → 在该项目的 `policies/` 下建同名文件

例：让分镜节奏更快——在 `stages/storyboard.json` 写：
```json
{ "schema": "policy/v1", "version": "1.0.0",
  "creation": { "storyboard": { "duration_ms": { "max": 4000 }, "camera_style": "快节奏" } } }
```

### 3. 校验策略文件

```bash
python3 skills/novel-to-manju-contracts/scripts/validate_policy.py policies
```

## 各模块如何读取策略

每个 skill 在工作流开头解析策略并据此调整行为：
- `novel-generator` → `resolve_policy.py novel`（如 `chapter_count` 决定写几章）
- `novel-to-script` → `script`（`dialogue_density`、`max_chars_per_line`）
- `script-to-bible` → `bible`（`personality_modulation_strength`、`aspect_ratio`）
- `script-to-storyboard` → `storyboard`（`duration_ms`、`camera_style`）
- `storyboard-to-frames` → `frames`（`prefer_reference_image`）
- `script-to-audio` → `audio`（`bgm_volume`、`voice_emotion_modulation`）
- `frames-to-video` → `video`（`allow_degradation`、`missing_image`）

## 示例

顶层默认策略演示了三种覆盖场景：
- `stages/novel.json`：章节数 5 → 3（步骤覆盖全局）
- `stages/bible.json`：画风比例 16:9 → 9:16、关键词 6 → 8（步骤覆盖全局）
- `stages/storyboard.json`：时长上限 6000 → 4000、运镜→快节奏（嵌套深度合并）
- `stages/video.json`：严格模式，不允许降级（执行策略覆盖）

`projects/golden-rainy-rooftop/policies/pipeline.json` 演示项目级覆盖（章节数改为 2）。
