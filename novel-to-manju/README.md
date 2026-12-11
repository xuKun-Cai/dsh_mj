# Novel → Manju（小说到漫剧工作流）

一套**可独立使用、也能按序串联**的模块工作流，把小说（AI 生成的或外部找到的）逐步转成漫剧。

## 设计理念

整套系统由若干模块组成，模块之间只通过**标准化数据契约**交换数据：

- **独立使用**：每个模块单独跑——比如只用「小说生成」产出小说，或只用「小说 → 剧本」把外部小说改成剧本。
- **按序串联**：因为格式统一，模块能像积木一样拼成完整流水线：小说 → 剧本 → 设定集 → 分镜 → 画面 → 配音 → 合成。
- **渐进扩展**：先搭地基（数据契约 + 项目骨架），再一个一个加模块，加新模块不影响已有模块。

## 当前进度

- [x] 地基：数据契约 + 项目骨架 + 契约总览 skill + 自动验收工具
- [x] 模块 01：小说生成 ✅ 已实现并端到端验证（源头模块，可独立使用）
- [x] 模块 02：小说 → 剧本（外部小说导入 / 通用改编）✅ 已实现并端到端验证
- [x] 模块 03：设定集生成 ✅ 已实现并端到端验证
- [x] 模块 04：剧本 → 分镜 ✅ 已实现并端到端验证
- [x] 模块 05：分镜 → 画面 ✅ 已实现并端到端验证（清单+一致性规则；AI 出图需配置图像 API key）
- [x] 模块 06：配音 / 音效 ✅ 已实现并端到端验证（清单+声线性格规则；真实合成需 TTS 服务）
- [x] 模块 07：合成成片 ✅ 已实现并用 ffmpeg 真实出片验证
- [x] 规则策略层：全局 + 单步可配置，三层覆盖 ✅ 已实现并验证

### ⚙️ 规则策略层（全局 + 每一步单独配置）

每一步的规则都可以单独配置，也可以配置整条流水线的全局规则。层级：`内置默认 < 全局 policies/pipeline.json < 步骤 policies/stages/<step>.json`（深度合并、步骤覆盖全局；项目自己的 `policies/` 覆盖顶层）。JSON 格式，可选。

```bash
# 查看某步骤最终生效策略 + 每个字段的来源
python3 skills/novel-to-manju-contracts/scripts/resolve_policy.py storyboard --explain

# 校验策略文件（拼错字段会报错）
python3 skills/novel-to-manju-contracts/scripts/validate_policy.py policies
```

策略分两类：**creation**（创作参数：章节数/画风比例/性格调制强度/镜头时长/对白密度等）和 **execution**（执行策略：验收严格度/工具选择/缺图缺音降级等）。改整部剧规则编辑 `policies/pipeline.json`；改某一步编辑 `policies/stages/<step>.json` 只写差异项。完整说明见 [docs/policy-guide.md](docs/policy-guide.md)。

### 模块 07 用法（可独立使用）

```bash
# 有 ffmpeg：画面+配音+字幕 → 真实 mp4（--fast 快速低清验证）
python3 skills/frames-to-video/scripts/assemble_video.py projects/<项目id> --fast
# 产出 07-final/final.json + output.mp4 + subtitles.srt
# 验收
python3 skills/novel-to-manju-contracts/scripts/acceptance_check.py projects/<项目id> --stages project,script,bible,storyboard,frames,audio,final
```

demo-import 已真实合成 53 秒 mp4（20 镜头，缺图自动用占位帧、缺音静音，降级项写入 notes）。规则见 `skills/frames-to-video/references/video-guide.md`。

### 模块 01 用法（源头，可独立使用）

用户给设定 → `skills/novel-generator` 生成 `01-novel/novel.json` → 可直接接 `novel-to-script` 转剧本。规则见 `skills/novel-generator/references/novel-guide.md`。示例 `projects/demo-generated/`（《旧书店的来信》3 章）。

### 模块 06 用法（可独立使用）

```bash
# 1. 建清单：分镜+设定集 → audio.json（对白/旁白→voice轨、sfx、bgm，全 pending）
python3 skills/script-to-audio/scripts/build_audio_manifest.py projects/<项目id>

# 2. 逐轨合成音频（TTS/音效库），保存到 file_path，status 改 generated
# 3. 验收（对白镜头 voice 覆盖 + emotion 传递 + generated 文件存在）
python3 skills/novel-to-manju-contracts/scripts/acceptance_check.py projects/<项目id> --stages project,script,bible,storyboard,frames,audio
```

声线由角色性格决定（和画面同理）：`notes` 写明"声线 + 表演基调 + 情绪调制"的 TTS 指令，例如清冷角色「冷静」→ 语速平稳、音调低、几乎无起伏。规则见 `skills/script-to-audio/references/audio-guide.md`。demo 已建 13 轨清单（11 配音+1 音效+1 BGM），真实合成需配置 TTS 服务。

### 模块 05 用法（可独立使用）

```bash
# 1. 建清单：分镜 → frames.json（每格 status=pending，提示词原样保留）
python3 skills/storyboard-to-frames/scripts/build_frame_manifest.py projects/<项目id>

# 2. 逐格生成图片（图像工具），保存到 frames.json 的 image_path，并把 status 改 generated
# 3. 验收（会查 shot 覆盖 + generated 帧文件真实存在）
python3 skills/novel-to-manju-contracts/scripts/acceptance_check.py projects/<项目id> --stages project,script,bible,storyboard,frames
```

一致性规则见 `skills/storyboard-to-frames/references/frames-guide.md`：角色外貌、性格表情、画风关键词三重保留。demo 项目已建 20 格清单；当前环境未配置图像 API key，demo 中 shot-003 为占位图（notes 已标注），配置 key 后可一键重生成全部。

### 模块 03/04 用法（均可独立使用）

- 「根据剧本生成设定集」→ `skills/script-to-bible`（产出 `03-bible/bible.json`，规则见 `bible-guide.md`）
- 「根据剧本生成分镜表」→ `skills/script-to-storyboard`（产出 `04-storyboard/storyboard.json`，规则见 `storyboard-guide.md`）

`projects/demo-import/` 已串联 5 阶段（小说→剧本→设定集→分镜），验收 12/12 通过；每条 `visual_prompt` 自带 bible 风格关键词，保证画风一致。

### ⭐ 人物维度：性格调制表情（关键特性）

漫剧的角色不能千人一面。为实现"开朗的笑 ≠ 清冷的笑"，在 `bible.json` 的角色里新增 `expression_profile`：

```
expression_profile = {
  baseline: "清冷克制" / "开朗外放" / "沉稳内敛",
  expression_map: { "喜悦": "<该性格下具体的表情神态动作>", ... },  // 每种情绪
  motion_style: "动作幅度小、克制" / "幅度大、灵动"
}
```

- **设定集模块**为每个角色生成这份档案，不同角色同一情绪必须明显不同（规则见 `script-to-bible/references/bible-guide.md`）
- **分镜模块**强制查 `expression_map[emotion]` 拼进 `visual_prompt`，禁止裸写"喜悦地笑"（规则见 `script-to-storyboard/references/storyboard-guide.md`）
- **验收工具**新增两项检查：`expression_profile` 是否覆盖对白情绪、对白镜头是否真的用了性格化表情（demo 实测 11 个对白镜头全部通过）

示例对照（喜悦）：开朗 = "咧嘴露齿大笑、眼睛弯成月牙、身体前倾"；清冷 = "唇角极轻微上扬、几乎不可察、眼神稍亮即收、不露齿"。

### 模块 02 用法示例（小说 → 剧本，可独立使用）

```bash
# 1. 外部小说 txt/md → novel.json（脚本做确定性切分/对白识别）
python3 skills/novel-to-script/scripts/import_novel.py <小说文件> projects/<项目id> \
  --title "书名" --author "作者" --genre "都市悬疑" --project-id <项目id>

# 2. 我按改编规则把 novel.json → script.json（说话人/情绪/动作由改编阶段补齐）
# 3. 验收
python3 skills/novel-to-manju-contracts/scripts/acceptance_check.py projects/<项目id> --stages project,novel,script
```

完整可运行示例见 `projects/demo-import/`（sample-novel.txt → novel.json → script.json，验收 6/6 通过）。
改编规则固化在 `skills/novel-to-script/references/adaptation-guide.md`。

## 目录结构

```
novel-to-manju/
├── README.md              本文件
├── contracts/             数据契约（权威定义）
│   ├── *.schema.json      8 个 JSON Schema
│   ├── examples/          最小完整示例（「雨夜天台」贯通例子）
│   └── README.md          契约总览
├── skills/                各环节模块（独立 skill）
│   └── novel-to-manju-contracts/   ✅ 契约总览（地基）
├── projects/              具体作品项目
│   └── _template/         项目模板（复制后改 project_id）
└── docs/                  扩展文档
```

## 流水线

| 阶段 | 模块 | 输入 | 输出 |
|------|------|------|------|
| 00 | 素材导入 | 原始文件 / 口述 | `project.json` + `novel.json` |
| 01 | 小说生成 | 用户设定 | `novel.json` |
| 02 | 小说 → 剧本 | `novel.json` | `script.json` |
| 03 | 设定集生成 | `script.json` | `bible.json` |
| 04 | 剧本 → 分镜 | `script.json` + `bible.json` | `storyboard.json` |
| 05 | 分镜 → 画面 | `storyboard.json` + `bible.json` | `frames.json` + 图片 |
| 06 | 配音 / 音效 | `script.json` + `storyboard.json` | `audio.json` + 音频 |
| 07 | 合成成片 | 以上全部 | `final.json` + 视频 |

## 如何使用

### 单独使用某个模块

直接告诉我你要哪一步，例如：
- 「帮我从设定生成一个小说」→ 调用小说生成模块，产出 `novel.json`
- 「把我这本小说改成剧本」→ 调用小说转剧本模块，产出 `script.json`
- 「根据剧本生成设定集」→ 调用设定集模块，产出 `bible.json`

只要提供该模块所需的输入（契约文件，或直接给我信息），就能单独运行。

### 串联成完整流程

复制模板建项目，然后按顺序推进：

```bash
cp -r projects/_template projects/<你的项目id>
```

每完成一步，更新 `project.json` 的 `pipeline` 状态，下一步自动读取上一步的输出契约。

### 校验契约（格式合规）

```bash
python3 skills/novel-to-manju-contracts/scripts/validate_contracts.py projects/<项目id>/01-novel/novel.json
```

### 项目验收（如何评判产物是否合格）

不需要行业知识——跑验收脚本看报告。它检查格式合规 + **跨契约引用一致性**（能否串到下一步）：

```bash
python3 skills/novel-to-manju-contracts/scripts/acceptance_check.py projects/<项目id>
# 退出码 0 = 合格，1 = 有失败项（可用于 CI）
```

基准项目 `projects/golden-rainy-rooftop` 应始终全绿（16/16），它就是"合格产物长什么样"的参照物。新项目跑同样命令，对照报告即可判断。

评判分三层：L1 契约合规（机器自动）、L2 样例验收（看报告 + 产物能否串下去）、L3 内容质量（你主观判断，用 golden case 反馈迭代）。作为开发者，你只需做 L2/L3 的"验收方"，行业知识已固化进契约字段与规则里。

## 下一步

地基已就绪。接下来可以从任意一个模块开始——建议优先做「小说 → 剧本」这个核心环节（你提到的典型用例），然后按需扩展。
