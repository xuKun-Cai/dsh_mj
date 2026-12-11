---
name: novel-to-manju-contracts
description: "小说转漫剧工作流的公共数据契约与项目骨架规范。当用户要做『小说生成/导入、小说转剧本、设定集、分镜、分镜生成画面、配音、合成漫剧』等任务，或需要初始化一个漫剧项目、对齐模块间的数据格式、校验契约文件时，使用本 skill。它是所有 novel-to-manju 模块的公共地基，其他模块都依赖这里定义的格式。"
---

# Novel-to-Manju Contracts（小说转漫剧数据契约）

> 版本：1.0.0

## Overview

本 skill 是整套「小说 → 漫剧」工作流的**地基**：定义统一的目录结构与数据契约，让每个环节（小说生成、导入、转剧本、设定集、分镜、画面、配音、合成）都能**独立使用**，又能**按序串联**。

核心思想：模块之间只通过标准契约文件通信。任何模块都能单独运行——只要提供它所需的输入契约；也能组合成全流程——因为输出格式天然对接下一步。

## When to use

- 初始化一个新的漫剧项目
- 开始任一 novel-to-manju 模块前，确认输入输出格式
- 校验 / 修复某个契约文件是否符合规范
- 需要理解整个流水线的阶段划分与数据流向

## 项目根目录

整套工作流位于：`<workspace>/novel-to-manju/`

```
novel-to-manju/
├── contracts/            # 数据契约（schema + 示例），本 skill 的规范来源
│   ├── *.schema.json
│   └── examples/*.json
├── skills/               # 各环节模块（独立 skill）
│   └── novel-to-manju-contracts/   # 本 skill
├── projects/             # 具体作品项目
│   └── <project_id>/
│       ├── project.json
│       ├── 00-source/   原始素材
│       ├── 01-novel/    novel.json
│       ├── 02-script/   script.json
│       ├── 03-bible/    bible.json
│       ├── 04-storyboard/ storyboard.json
│       ├── 05-frames/   frames.json + 图片
│       ├── 06-audio/    audio.json + 音频
│       └── 07-final/    final.json + 成片
└── docs/
```

## 流水线与契约对应

| 阶段 | 模块 | 输入契约 | 输出契约 |
|------|------|----------|----------|
| 00 | 素材导入 | 原始文件 / 口述 | `project.json` + `novel.json` |
| 01 | 小说生成 | 用户设定 | `novel.json` |
| 02 | 小说 → 剧本 | `novel.json` | `script.json` |
| 03 | 设定集生成 | `script.json` | `bible.json` |
| 04 | 剧本 → 分镜 | `script.json` + `bible.json` | `storyboard.json` |
| 05 | 分镜 → 画面 | `storyboard.json` + `bible.json` | `frames.json` + 图片 |
| 06 | 配音 / 音效 | `script.json` + `storyboard.json` | `audio.json` + 音频 |
| 07 | 合成成片 | 以上全部 | `final.json` + 视频 |

## 工作流程

### 1. 初始化新项目

复制模板并填写 `project.json`：

```bash
cp -r <workspace>/novel-to-manju/projects/_template <workspace>/novel-to-manju/projects/<project_id>
```

`project.json` 必填字段：`schema`(project/v1)、`version`、`project_id`、`title`、`created_at`、`pipeline`。`pipeline` 记录各阶段状态（pending / in_progress / done / skipped）。

### 2. 编写 / 读取契约

每个契约都有对应的 `references/contracts-guide.md` 说明与 `contracts/examples/*.json` 最小完整示例。**严格按示例结构产出**，不要发明新字段；确实需要扩展时，先更新 schema 与示例。

通用字段：所有契约对象都含 `schema`、`version`、`project_id`。id 用短横线小写英文；时间用 ISO 8601 带时区；文件路径用相对项目根目录的 POSIX 路径。

### 3. 校验契约

使用校验脚本检查文件是否符合 schema：

```bash
python3 <workspace>/novel-to-manju/skills/novel-to-manju-contracts/scripts/validate_contracts.py <契约json路径>
```

校验脚本需要 jsonschema 库；若缺失会给出安装提示。未安装时，至少人工核对 `schema`、`version`、`project_id` 三个字段及必填字段是否齐全。

### 4. 项目验收（评判产物是否合格）

开发者评判产物不需要行业知识——跑验收脚本，看报告即可。它做两类检查：

- **格式合规**：文件存在、JSON 合法、schema/version/project_id 齐全且一致
- **引用一致性（串联的关键）**：跨契约 id 引用是否对得上，例如 `storyboard.shots.scene_id` 必须指向真实场景、`frames.shot_id` 必须指向真实镜头、`final.shot_timeline` 必须指向真实镜头

```bash
# 验收整个项目
python3 <workspace>/novel-to-manju/skills/novel-to-manju-contracts/scripts/acceptance_check.py <项目目录>

# 只验收某几个阶段
python3 .../acceptance_check.py <项目目录> --stages script,bible,storyboard
```

退出码 0 = 全通过，1 = 有失败项（可直接用于 CI）。基准参照项目 `projects/golden-rainy-rooftop` 应始终全绿——新项目跑同样命令，对照它即可判断是否合格。

### 5. 规则策略（全局 + 单步可配置）

每一步的规则既可单独配置，也可配置全局策略。层级：内置默认 < 全局 `policies/pipeline.json` < 步骤 `policies/stages/<step>.json`，深度合并、步骤覆盖全局；项目自己的 `policies/` 覆盖顶层。策略是可选的。

```bash
# 查看某步骤最终生效策略（--explain 显示每个字段来源）
python3 <skill>/scripts/resolve_policy.py storyboard --explain
python3 <skill>/scripts/resolve_policy.py novel --project <项目目录> --explain

# 校验策略文件（拼错字段会被抓到）
python3 <skill>/scripts/validate_policy.py <workspace>/novel-to-manju/policies
```

各模块开始工作前应调用 `resolve_policy.py <step>` 取最终策略，按其中的 creation/execution 参数调整行为。完整说明见 `<workspace>/novel-to-manju/docs/policy-guide.md`。

## 关键约束（Do / Don't）

- ✅ 每个模块只读上游契约、只写自己负责的下游契约文件
- ✅ 角色 / 场景 id 在各契约间保持一致（char-001、loc-001 等）
- ✅ 视觉提示词（`visual_prompt`）应自带风格关键词，保证画面一致性
- ❌ 不要在契约里写绝对路径
- ❌ 不要跳过 schema 校验就进入下一模块（尤其画面和合成阶段）

## Resources

### references/
- `contracts-guide.md` — 8 个契约的字段说明与填写要点

### scripts/
- `validate_contracts.py` — 用 jsonschema 校验契约文件
- `acceptance_check.py` — 零依赖项目验收（格式合规 + 引用一致性），退出码可用于 CI
- `resolve_policy.py` — 三层合并策略（内置<全局<步骤），--explain 追踪字段来源
- `validate_policy.py` — 校验策略文件合法性（严格字段检查）

契约的权威定义在 `<workspace>/novel-to-manju/contracts/`，本 skill 的 references 是易读版本；两者冲突时以 contracts 目录的 schema 为准。
