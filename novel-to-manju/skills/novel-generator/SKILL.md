---
name: novel-generator
description: "根据用户设定生成规范化小说 novel.json，是小说转漫剧工作流的第 01 步（源头）。当用户说『写一部小说』『生成小说』『从设定创作故事』，或需要先有小说再往下转成剧本/漫剧时使用。可独立使用（只需用户设定），也可作为流水线第一步。生成的小说直接对接 novel-to-script 模块。"
---

# Novel-Generator（小说生成）

> 版本：1.0.0 ｜ 流水线第 01 步（源头）｜ 契约：输入用户设定 → 输出 `novel/v1`

## Overview

根据用户设定创作规范化小说，输出 `novel.json`。这是整条流水线的源头——生成后可直接用 `novel-to-script` 改成剧本。创作规则固化在 `references/novel-guide.md`，让输出结构稳定、便于下游改编。

## When to use

- 用户给了题材/设定，要写小说
- 想先生成原创小说再转漫剧
- 只需要一部小说文本（独立使用）

## 工作流

1. 读 `../novel-to-manju-contracts/references/contracts-guide.md` 的 `novel` 节。
2. 读 `references/novel-guide.md`（章节结构、对白 speaker、场景友好等规则）。
3. 提取用户设定，补全缺失项并说明默认值；设计梗概 + 角色 + 章节大纲。
4. 逐章创作，产出 `<项目目录>/01-novel/novel.json`（结构遵循 `novel/v1`）。
5. 建/更新 `project.json`（`source.type=generated`）。
6. 验收：`python3 <workspace>/novel-to-manju-contracts/scripts/acceptance_check.py <项目目录> --stages project,novel`，退出码 0 才算完成。
7. 更新 `pipeline.novel.status=done`。

## 关键约束

- ✅ 章节 id 连续、index 从 1；每章至少 3 段
- ✅ 对白段落必须有 `speaker`，且角色在 `characters` 表里有对应
- ✅ `synopsis` 非空
- ✅ 多写可见动作/环境，便于下游转镜头
- ❌ 不要大段纯内心独白（下游画面无法外化）
- ❌ 不要发明 schema 外字段

## 独立使用示例

用户：「帮我写一部都市悬疑短篇，主角是个退休侦探」
→ 提取设定 → 创作 → 产出 novel.json → 验收 → 交付。

用户接着说：「把这部小说改成剧本」→ 串入 `novel-to-script` 模块，继续流水线。

## Resources

### references/
- `novel-guide.md` — 小说生成规则（输出结构 + 硬性规则 + 创作流程）

### 依赖
- 契约：`../novel-to-manju-contracts`（novel/v1）
- 下游：`novel-to-script`（小说→剧本）
- 验收：`../novel-to-manju-contracts/scripts/acceptance_check.py`
