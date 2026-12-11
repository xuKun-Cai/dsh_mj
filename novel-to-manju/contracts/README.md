# 数据契约总览（Data Contracts）

本目录定义「小说 → 漫剧」工作流中，各模块之间交换数据的**统一格式**。

## 核心原则

1. **模块只靠契约通信**：每个模块只读取上游契约、产出下游契约，不直接依赖其他模块的内部实现。
2. **可独立使用**：任何模块都可单独运行——只要你能提供它所需的输入契约（或用户直接提供等价信息）。
3. **可串联**：因为格式统一，模块可以像积木一样按顺序组合成完整流水线。
4. **人类可读 + 机器可校验**：契约用 JSON（便于程序处理），并附带 Markdown 说明和样例。

## 流水线与契约对应表

| 阶段 | 模块 | 输入契约 | 输出契约 |
|------|------|----------|----------|
| 00 | 素材导入 | 原始文件 / 用户口述 | `project.json` + `novel.json` |
| 01 | 小说生成 | 用户设定 | `novel.json` |
| 02 | 小说 → 剧本 | `novel.json` | `script.json` |
| 03 | 设定集生成 | `script.json` | `bible.json` |
| 04 | 剧本 → 分镜 | `script.json` + `bible.json` | `storyboard.json` |
| 05 | 分镜 → 画面 | `storyboard.json` + `bible.json` | `frames.json` + 图片 |
| 06 | 配音 / 音效 | `script.json` + `storyboard.json` | `audio.json` + 音频 |
| 07 | 合成成片 | 以上全部 | `final.json` + 视频 |

## 契约文件清单

- [`project.schema.json`](project.schema.json) — 项目元信息（全局唯一）
- [`novel.schema.json`](novel.schema.json) — 规范化小说文本（章节结构）
- [`script.schema.json`](script.schema.json) — 分场剧本（场景 / 人物 / 台词 / 动作）
- [`bible.schema.json`](bible.schema.json) — 设定集（角色 / 场景 / 画风 / 道具）
- [`storyboard.schema.json`](storyboard.schema.json) — 分镜表（镜头 / 画面 / 台词 / 时长）
- [`frames.schema.json`](frames.schema.json) — 画面清单（镜头 → 图片文件映射）
- [`audio.schema.json`](audio.schema.json) — 音频清单（配音 / 音效 / BGM）
- [`final.schema.json`](final.schema.json) — 成片清单

每个 schema 在 `examples/` 下有对应的最小完整示例。

## 通用字段约定

所有契约对象都包含：

| 字段 | 类型 | 说明 |
|------|------|------|
| `schema` | string | 契约标识，如 `novel/v1`，用于版本兼容 |
| `version` | string | 语义版本号 |
| `project_id` | string | 所属项目 id，与 `project.json` 一致 |

命名约定：
- 时间统一 ISO 8601（带时区）。
- id 用短横线小写英文，如 `ch-001`、`sc-003`、`shot-012`。
- 文件路径用相对项目根目录的 POSIX 路径。
