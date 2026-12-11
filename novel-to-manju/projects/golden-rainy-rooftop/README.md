# 项目模板

复制整个 `_template` 目录，改名为你的 `project_id`（如 `my-story`），然后填写 `project.json`。

## 目录用途

| 目录 | 存放内容 | 对应契约 |
|------|----------|----------|
| `00-source/` | 原始素材（外部小说 txt/docx、用户设定草稿等） | — |
| `01-novel/` | 规范化小说 | `novel.json` |
| `02-script/` | 分场剧本 | `script.json` |
| `03-bible/` | 设定集（角色/场景/画风） | `bible.json` |
| `04-storyboard/` | 分镜表 | `storyboard.json` |
| `05-frames/` | 分镜画面图片 + 清单 | `frames.json` |
| `06-audio/` | 配音/音效/BGM + 清单 | `audio.json` |
| `07-final/` | 成片 + 字幕 + 清单 | `final.json` |

## project.json

初始化时必填：`project_id`、`title`、`created_at`；`pipeline` 里各阶段初始状态一般为 `pending`。来源为 AI 生成时把 `source.type` 设为 `generated`，外部导入设为 `imported`。

可参考 `contracts/examples/` 下的「雨夜天台」贯通示例填写。
