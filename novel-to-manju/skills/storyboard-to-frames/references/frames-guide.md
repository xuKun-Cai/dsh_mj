# 画面生成规则（行业知识固化）

从 `storyboard.json` + `bible.json` 生成逐格画面图片与 `frames.json`。画面生成的最大风险是**不一致**：同一角色每格变样、画风漂移、性格表情丢失。本文件把规避规则固化。

## 三类一致性（按重要性排序）

| 一致性 | 保证手段 |
|--------|----------|
| 角色形象一致 | 每格提示词**原样包含** bible 的 `appearance` 原文；优先用角色定妆图做参考图（edit 模式） |
| 性格表情一致 | 每格提示词包含 `expression_map[emotion]`（上游分镜已拼好，不要删改） |
| 画风一致 | 每格提示词包含 bible 的 `style.keywords` 原文；固定同一图像模型/参数 |

## 硬性规则（验收会查）

1. **frames.json 必须覆盖 storyboard 的每个 shot**：一一对应，不漏不多。
2. **每格 `image_path` 必填**，路径相对项目根目录，如 `05-frames/shot-001.png`。
3. **`prompt_used` 必须保留完整提示词**（含 appearance + expression + 风格关键词），不得简写——它是复现与修改的依据。
4. **`status` 语义**：
   - `pending`：清单已建，图未生成
   - `generated`：图已生成，文件真实存在（验收会查文件存在性）
   - `approved`：人工确认可用
   - `revision`：需重做
5. **角色参考图**：若 bible 有 `reference_image`，生成该角色出场的镜头时用它做参考（图像工具的 edit/source 模式），这是锁定形象最有效的手段。
6. **不要删改分镜提示词**：`storyboard.shots[].visual_prompt` 已经包含了性格调制的表达，直接沿用；若必须修改，同步更新 `prompt_used` 并保留性格化片段。

## 生成工作流

1. 读 `../novel-to-manju-contracts/references/contracts-guide.md` 的 `frames` 节。
2. 读本规则 + `storyboard.json` + `bible.json`。
3. 建清单：`python3 scripts/build_frame_manifest.py <项目目录>` → 生成 `05-frames/frames.json`，每格 `status=pending`，`prompt_used` = 分镜提示词。
4. 逐格生成图片（图像工具）：
   - 有角色定妆图 → 用 edit_image + 参考图，提示词沿用 `prompt_used`
   - 无定妆图 → 用 generate_image，提示词沿用 `prompt_used`
   - 保存到 `image_path` 指定位置。
5. 生成后把对应 `status` 改为 `generated`。
6. 验收：`acceptance_check.py <项目目录> --stages project,script,bible,storyboard,frames`（会校验 shot_id 覆盖 + generated 帧文件存在）。
7. 更新 `project.json` 的 `pipeline.frames.status=done`。

## 图像工具使用提示

- 本模块产出的是**静态画面帧**；"动效合成"（模块07）会把它们转成动态漫剧。
- 生成顺序建议：先生成角色定妆图（若有），再用它作参考批量生成各镜头，最后检查一致性。
- 若某格画面生成失败或质量差：把 `status` 标 `revision`，在 `notes` 写原因，单独重做，不要影响其他格。

## 常见坑

- 提示词被简写成"一个人站在天台" → 丢失 appearance 和性格表情，角色每格变样。
- `status` 标了 `generated` 但文件不存在 → 验收 FAIL。
- 中途换模型/参数 → 画风漂移。
- frames 漏了某个 shot → 验收 FAIL，合成时会缺镜头。
