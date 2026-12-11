---
name: novel-to-script
description: "把小说（外部 txt/md 文件或已有 novel.json）改编成结构化分场剧本 script.json，是小说转漫剧工作流的核心模块。当用户说『把这本小说改成剧本』『从小说生成剧本』『导入小说并改编』，或已有小说文本需要转成可拍摄的剧本时使用。可独立使用（只需小说文本），也可作为流水线第 02 步（输入 novel.json）。"
---

# Novel-to-Script（小说 → 剧本）

> 版本：1.0.0 ｜ 流水线第 02 步 ｜ 契约：输入 `novel/v1` → 输出 `script/v1`

## Overview

把小说改编成**结构化分场剧本**。这一模块把专业改编知识固化成规则（见 `references/adaptation-guide.md`），把确定性的文本处理交给脚本（见 `scripts/import_novel.py`），因此既能独立使用，也能接入流水线。

## When to use

- 用户给了外部小说文件（txt/md）要改成剧本
- 用户口头描述故事，要先成小说再成剧本（可配合小说生成模块）
- 已有 `novel.json`，需要产出 `script.json`
- 只想做"小说→剧本"这一步，不关心后续画面/配音

## 两种入口

### 入口 A：外部小说文件（最常见）

用户给出 `.txt` / `.md` 文件路径时，先用导入脚本生成 `novel.json`：

```bash
python3 <skill>/scripts/import_novel.py <小说文件> <项目目录> \
  --title "书名" --author "作者" --genre "都市" --project-id "my-story"
```

脚本会切分章节、识别对白与说话人（启发式，可能不准），产出 `<项目目录>/01-novel/novel.json`。

### 入口 B：已有 novel.json

直接进入改编步骤。若用户直接给文本、没有文件，我先把文本写成 `novel.json`（结构参考 `contracts/examples/novel.json`）。

## 改编工作流

1. **加载契约规范**：读 `../novel-to-manju-contracts/references/contracts-guide.md` 里的 `novel` 与 `script` 两节。
2. **读改编规则**：读 `references/adaptation-guide.md`（行业知识固化，逐条遵守）。
3. **改编**：按"地点 + 时间"切场景；逐段转换对白/动作/心理为 beat；给每条对白标 `speaker` 和 `emotion`；给每个场景标 `location_id`。
4. **产出**：写 `<项目目录>/02-script/script.json`（结构严格遵循 `script/v1` schema）。
5. **验收**：跑项目验收工具，确认产物合格：
   ```bash
   python3 <workspace>/novel-to-manju/skills/novel-to-manju-contracts/scripts/acceptance_check.py <项目目录> --stages project,script
   ```
   退出码 0 才算完成。若失败，按报告修复后重跑。
6. **更新流水线状态**：把 `project.json` 的 `pipeline.script.status` 设为 `done`，`output` 填 `02-script/script.json`。

## 关键约束

- ✅ 一个场景 = 一个地点 + 一个时间段；变了就拆场景
- ✅ 每条对白都有 `speaker` + `emotion`（从规定集合选）
- ✅ 角色 / 场景 id 与 `novel.json` 及后续 `bible.json` 一致
- ✅ `action` 写可见动作，不写抽象心理
- ❌ 不要把大段小说原文照搬成一个 beat
- ❌ 不要发明 schema 之外的字段

## 独立使用示例

用户：「把这个 txt 改成剧本：/path/to/novel.txt」
→ 我跑导入脚本 → 读改编规则 → 产出 script.json → 跑验收 → 交付剧本。

用户：「我给你一段小说，帮我改成分场剧本」（直接贴文本）
→ 我把文本整理成 novel.json → 同上流程。

## Resources

### scripts/
- `import_novel.py` — 外部 txt/md → novel.json（零依赖，启发式章节/对白识别）

### references/
- `adaptation-guide.md` — 改编规则（行业知识固化，硬性规则 + 工作流 + 常见坑）

### 依赖
- 契约定义：`../novel-to-manju-contracts`（novel/v1、script/v1）
- 验收工具：`../novel-to-manju-contracts/scripts/acceptance_check.py`
