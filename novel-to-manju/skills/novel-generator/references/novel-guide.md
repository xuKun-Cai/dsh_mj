# 小说生成规则（行业知识固化）

根据用户设定生成规范化小说 `novel.json`（流水线第 01 步，源头模块）。生成的小说会直接喂给"小说→剧本"模块，因此结构必须规范、节拍清晰、对白可改编。

## 输入：用户设定

从用户描述提取（缺的就用合理默认值并说明）：
- 题材/类型（都市悬疑 / 玄幻 / 言情 / 科幻…）
- 核心设定（世界观、主角、冲突）
- 篇幅偏好（短篇 3-5 章 / 中篇 8-12 章）
- 风格色调（轻松 / 沉重 / 爽快 / 细腻）

## 输出结构（novel/v1）

```
novel.json
├─ schema/version/project_id/title
├─ synopsis        故事梗概（1-3 句）
├─ metadata { genre, tags[], author, source_file }
├─ characters[] { id(char-001…), name, role, description }
└─ chapters[]
   └─ { id(ch-001…), index, title, paragraphs[] }
      └─ { type, text, speaker? }
```

`paragraphs[].type`：`scene`（场景/环境描写）/ `narration`（旁白叙述）/ `dialogue`（对白，speaker 必填）/ `thought`（心理）。

## 硬性规则（验收会查）

1. **章节 id 连续**：`ch-001`、`ch-002`…，`index` 从 1 开始。
2. **每章至少 3 个段落**，且对白段落必须有 `speaker`。
3. **角色 id 一致**：`characters[].id` 与对白 `speaker` 对应的角色要能对上（speaker 用角色名，characters 里要有同名角色）。
4. **synopsis 非空**：下游改编需要梗概。
5. **对白要有"戏"**：避免纯说明性对话，每句对白带冲突/信息/情绪，便于改剧本。
6. **场景转化友好**：多写可见的动作与环境（下游要转成镜头），少写大段不可视化的内心独白（必要的用 thought 标记）。

## 创作流程

1. 读 `../novel-to-manju-contracts/references/contracts-guide.md` 的 `novel` 节。
2. 提取用户设定，补全缺失项（说明默认值）。
3. 设计梗概 + 角色表 + 章节大纲（每章一个核心事件）。
4. 逐章写正文：场景开头定调 → 对白推进冲突 → 动作/神态收尾。
5. 产出 `01-novel/novel.json`，另存人类可读版 `01-novel/novel.md`（可选）。
6. 建 `project.json`（`source.type=generated`）。
7. 验收：`acceptance_check.py <项目目录> --stages project,novel`，退出码 0 才算完成。
8. 更新 `pipeline.novel.status=done`。

## 与下游的衔接

本模块产出的 `novel.json` 就是 `novel-to-script` 的输入——生成后可直接说"把这部小说改成剧本"串入流水线。

## 常见坑

- 对白没有 speaker → 下游无法识别谁说话。
- 全是叙述没有对白 → 改编成剧本时没戏。
- 章节 id 跳号 → 验收 FAIL。
- 心理描写过多 → 画面生成时无法外化。
