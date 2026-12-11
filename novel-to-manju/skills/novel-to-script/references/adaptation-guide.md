# 小说 → 剧本改编规则（行业知识固化）

本文件把"怎么把小说改成剧本"的专业判断固化成可核对的规则。执行改编时逐条遵守；验收时逐条核对。目标是产出能被下游（设定集 / 分镜）直接使用的 `script.json`。

## 核心转换原则

| 小说元素 | 剧本表达 | 对应 script 字段 |
|----------|----------|------------------|
| 环境/场景描写 | 场景标题 + 地点 + 时间 | `scene.heading/location/time` |
| 人物动作/神态 | 动作节拍 | `beat.type=action` + `beat.action` |
| 对白 | 对白节拍 + 说话人 + 情绪 | `beat.type=dialogue` + `text/speaker/emotion` |
| 心理描写 | 尽量外化为动作或表情；无法外化才用旁白 | `beat.type=action` 或 `narration` |
| 叙述性过渡 | 场景切换节拍 | `beat.type=transition` |

## 硬性规则（必须遵守，验收会查）

1. **一个场景 = 一个地点 + 一个时间段**。地点或时间变了，必须拆成新场景。
   - 反例：同一场景里先"室内"后"室外" → 拆成 sc-001 / sc-002。
2. **每个 beat 必须有 id**，格式 `beat-001`，场景内连续、全局唯一。
3. **对白必须有 `text`、`speaker`、`emotion`**：
   - `speaker` 必须与小说里的说话人一致；导入阶段识别不出的，改编时结合上下文补齐。
   - `emotion` 从有限集合选：`平静 / 冷静 / 愤怒 / 悲伤 / 喜悦 / 紧张 / 恐惧 / 惊讶 / 沉重 / 讽刺 / 温柔 / 坚定`。不要发明新词。
4. **角色 id 统一**：用 `char-001`、`char-002`… 与 `novel.json` 的 characters 对齐；小说未列出就按首次出现顺序建立，**在 script 内保持一致**。
5. **关联地点**：每个场景的 `location_id` 填 `loc-001`…；若还没做设定集，先按地点名顺序编号，并保持后续 bible 用同一编号。
6. **对白优先、旁白克制**：每场戏以对白和动作为主；`narration` 只用于无法外化的关键信息（时间跳跃、背景交代）。一场戏的旁白不超过 2 条。
7. **节拍要可拍摄**：`action` 写具体可见的动作（"他攥紧伞柄，指节发白"），不要写抽象心理（"他感到不安"）。

## 输出结构（script/v1）

```
script.json
├─ schema/version/project_id/title
├─ source_chapters[]        来源章节 id
└─ scenes[]
   ├─ id, index, heading, location, time, location_id, summary
   └─ beats[]
      ├─ id, type(action|dialogue|narration|transition)
      ├─ character_id, speaker(对白时), text(对白/旁白时)
      ├─ action(动作时), emotion(对白时), note
```

## 改编工作流

1. 读 `novel.json` 的 chapters，逐章处理。
2. 按"地点 + 时间"把每章切成若干场景。
3. 逐段转换：场景描写→场景字段；对白→dialogue beat；动作/神态→action beat；心理→外化或 narration。
4. 给每条对白标 `speaker` 和 `emotion`；给每个场景标 `location_id`。
5. 写 `source_chapters`，记录来源。
6. 产出 `02-script/script.json`。
7. **跑验收**：`acceptance_check.py <项目目录> --stages project,script,bible`
   - 若 bible 还没做，脚本对 script 只检查内部完整性；做了 bible 后会校验 location_id / character_id 引用。

## 常见坑

- 小说里"他/她"指代不明：改编时结合上下文还原成具体角色名，再映射 id。
- 大段独白：拆成多个 beat，穿插动作，避免一条 beat 过长（建议单条 text ≤ 80 字）。
- 章节标题≠场景标题：章节可能含多场戏，不要照搬章节标题当场景标题。
-  speaker 为空：验收工具不强制，但下游配音需要——尽量补齐。
