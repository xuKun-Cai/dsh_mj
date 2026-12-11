# 分镜生成规则（行业知识固化）

从剧本 `script.json` + 设定集 `bible.json` 生成分镜表 `storyboard.json`。分镜是画面生成的直接输入——每条 `visual_prompt` 会被送给图像模型，因此必须自带风格关键词且可视觉化。规则固化如下，便于核对与验收。

## 核心映射

| 剧本元素 | 分镜表达 |
|----------|----------|
| 一个 beat | 通常一个镜头；过长的动作 beat 可拆成 2 个镜头 |
| `beat.action` | `visual_prompt` 的主体画面描述 |
| `beat.text`（对白/旁白） | `audio.dialogue` / `audio.narration` |
| `beat.emotion` | `audio.emotion`（影响配音） |
| **`beat.emotion` + 角色 `expression_profile`** | **`visual_prompt` 里的表情神态动作（性格调制，核心！）** |
| `scene.location_id` | `shot.location_id` |
| `scene.beats[].character_id` | `shot.character_ids[]` |

## 硬性规则（验收会查）

1. **shot id 唯一**：`shot-001`、`shot-002`…，连续编号。
2. **每个 shot 必填**：`id`、`index`、`scene_id`、`duration_ms`、`visual_prompt`、`audio`。
   - `scene_id` 必须指向剧本里真实存在的场景（验收会查）。
   - `beat_ids[]` 必须指向真实 beat id。
   - `duration_ms` 正整数，建议单镜头 2000–6000ms（漫剧节奏）。
3. **`visual_prompt` 必须自带风格关键词**（验收 + 画面质量关键）：
   - 把 `bible.style.keywords` 拼进描述，例如：
     「深夜暴雨中的天台，林川撑黑伞站在边缘，冷色调电影感光影，国漫写实，高质量」
   - 描述要具体可画：人物外貌（引用 bible 的 appearance 要点）、动作、环境、光线、镜头视角。
   - 不要写抽象心理（"他很悲伤"）→ 写成可见表情（"眼眶微红，下颌紧绷"）。
4. **【核心】表情神态动作必须由角色性格调制**（人物维度，验收会查）：
   - 涉及角色的镜头（尤其是有 `emotion` 的对白/情绪镜头），**必须**查该角色 `bible.characters[].expression_profile.expression_map[emotion]`，把其中的具体描述拼进 `visual_prompt`。
   - **禁止**只写裸情绪词（如"喜悦地笑"）——开朗的人咧嘴露齿大笑、清冷的人唇角极轻上扬眼神稍亮即收，两者必须用各自的 expression_map 描述，不能雷同。
   - 同时参考该角色的 `motion_style` 控制动作幅度与节奏，并遵循 `baseline` 表演基调。
   - 例：苏晚（清冷）「喜悦」→ 拼「唇角极轻微上扬、几乎不可察，眼神稍亮即收，不露齿」；林川（沉稳）「沉重」→ 拼「眼睑低垂，肩线微沉，长久沉默」。
   - 只有环境/无角色的镜头可跳过此项。
5. **`camera` 运镜**：从常用集合选——`全景 / 中景 / 近景 / 特写 / 过肩 / 俯拍 / 仰拍 / 推近 / 拉远 / 摇镜`，可组合（"全景缓推"）。
6. **`audio` 字段**：
   - 对白镜头填 `dialogue` + `speaker` + `emotion`（与剧本一致）。
   - 旁白镜头填 `narration`。
   - 环境音填 `sfx[]`（如「雨声」「脚步声」）。
7. **风格一致性**：整部分镜用同一套风格关键词与色调（来自 bible），不要中途变风格。

## 从剧本拆分镜的方法

1. 遍历 `scenes[]`，对每个 scene 按 beat 顺序处理。
2. 每个 beat → 一个 shot（动作 beat 用其 action 作画面；对白 beat 用说话人的画面）。
3. 给每个 shot 补 `camera`（根据 beat 性质：动作→中景/全景，对白→近景/过肩，情绪重点→特写）。
4. 给 `visual_prompt` 拼接：角色外貌要点 + **expression_map[emotion]（性格调制的表情神态动作）** + motion_style 要点 + 环境 + bible 风格关键词。
5. 估 `duration_ms`：对白按字数估（约 4-5 字/秒），动作 2000-4000ms。
6. 填 `audio`：从 beat 提取对白/旁白/情绪，从场景推断 sfx（雨天加「雨声」）。
7. 设置 `transition_out`（切 / 淡出 / 叠化）。

## 输出结构（storyboard/v1）

```
storyboard.json
├─ schema/version/project_id/aspect_ratio
└─ shots[]
   ├─ id, index, scene_id, beat_ids[], duration_ms
   ├─ camera, visual_prompt, character_ids[], location_id
   ├─ audio { dialogue, speaker, emotion, narration, sfx[] }
   └─ transition_out
```

## 工作流

1. 读 `../novel-to-manju-contracts/references/contracts-guide.md` 的 `storyboard` 节。
2. 读本规则 + bible 的 `style.keywords` 与角色 `appearance`。
3. 产出 `04-storyboard/storyboard.json`。
4. 验收：`acceptance_check.py <项目目录> --stages project,script,bible,storyboard`（会校验 scene_id/beat_id/id 引用一致性）。
5. 更新 `project.json` 的 `pipeline.storyboard.status=done`。

## 常见坑

- `visual_prompt` 忘记带风格关键词 → 每格画面风格漂移（最大质量风险）。
- 只写裸情绪词、不查 `expression_map` → 所有角色笑得一模一样，失去人物维度（验收 FAIL）。
- `scene_id` / `beat_id` 写错 → 验收 FAIL。
- 一条 beat 塞太多信息 → 拆成多个镜头。
- 对白与画面人物对不上（`speaker` 不在 `character_ids` 里）→ 配音会串音。
