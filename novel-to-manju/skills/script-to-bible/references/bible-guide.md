# 设定集生成规则（行业知识固化）

从剧本 `script.json` 生成设定集 `bible.json`。设定集是"风格与形象的单一真相源"——下游分镜与画面生成都依赖它保证一致性。本文件把判断规则固化，便于核对与验收。

## 核心作用

| bible 字段 | 下游用途 |
|-----------|----------|
| `style.keywords[]` | 拼进**每一条**画面提示词，保证画风统一 |
| `style.palette[]` | 色彩规范，避免每格画面色调漂移 |
| `style.aspect_ratio` | 画面比例，与 storyboard 一致 |
| `characters[].appearance` | 角色形象一致性（同一角色每格都长一样） |
| `characters[].expression_profile` | **性格→表演调制**：控制表情/神态/动作，使同一情绪在不同性格上表现不同 |
| `characters[].voice` | 配音模块选择声线 |
| `locations[].description` | 场景画面一致性 |

## 硬性规则（验收会查）

1. **id 必须对齐上游**：
   - `characters[].id` 用 `char-001`…，必须与剧本里出现的 `character_id` 完全一致（少一个都会导致验收 FAIL）。
   - `locations[].id` 用 `loc-001`…，必须与剧本里所有 `scene.location_id` 完全一致。
2. **角色必填字段**：`id`、`name`、`appearance`、`personality` 都不能空。
   - `appearance` 要具体到外貌特征（发型、衣着、年龄感、标志性特征），不要写"帅气""漂亮"这类抽象词。
   - 示例：「三十多岁男性，短发，深色风衣，眼神坚毅而疲惫」✔ ／「一个帅哥」✘
3. **场景必填字段**：`id`、`name`、`description`。`description` 要含可视觉化的环境要素（时间、光线、天气、关键物件）。
4. **style.keywords 不能空**（验收会给 WARN）：列出 4-8 个风格关键词，如 `国漫写实 / 电影感光影 / 冷色调 / 雨夜 / 高质量`。这些词会被画面生成模块直接拼进提示词。
5. **voice 声线**：每个有对白的角色都要写 `voice`（如「低沉男声，成熟稳重」），供配音模块使用。
6. **palette 用 HEX**：主色列表用 `#RRGGBB` 格式，3-6 个。
7. **expression_profile（性格→表演调制档案）必须为每个角色生成**：
   - `baseline`：一句话表演基调，如「清冷克制」「开朗外放」「沉稳内敛」。
   - `expression_map`：对白用到的每种情绪都要有条目，value 写该性格下**具体可见**的表情神态动作。
   - `motion_style`：动作幅度与节奏，如「幅度小、克制、留白多」。
   - 缺任一角色或情绪映射 → 验收 FAIL（有对白的角色必须覆盖）。

## 性格→表演调制：如何写出有差异的 expression_map

这是让角色"活起来"的关键：**情绪是通用的，表演是被性格调制的**。同一个「喜悦」，开朗的人与清冷的人表现必须明显不同：

| 情绪 | 开朗外向的角色 | 清冷内敛的角色 |
|------|----------------|----------------|
| 喜悦 | 咧嘴露齿大笑、眼睛弯成月牙、身体前倾、拍手 | 唇角极轻微上扬、几乎不可察、眼神稍亮即收、不露齿 |
| 愤怒 | 提高音量、瞪眼、肢体幅度大 | 眼神骤冷、下颌微抬、语气更冷而非提高音量 |
| 悲伤 | 表情明显垮下、眼眶湿润、寻求安慰 | 睫毛轻颤、目光转向别处、克制不落泪 |
| 惊讶 | 张大嘴、身体后仰、夸张 | 眉心极轻一动、旋即归于平静 |

写 mapping 的要点：
- 用**可拍摄的**身体语言（嘴角、眼神、下颌、手指、肩线、站姿），不写「他很开心」这类抽象词。
- 同一角色的各情绪之间要有统一的性格底色（清冷的人即使喜悦也很克制）。
- 不同角色之间同一情绪要有**明显差异**——这是验收会抽查的。
- 参考剧本里该角色已有的动作/神态描写，保持人设一致。

## 从剧本提取信息的方法

1. 遍历所有 `scenes[].beats[]`，收集 `character_id` → 得到角色清单；结合对白内容推断性格与声线。
2. 遍历所有 `scenes[].location_id` 与 `location` → 得到场景清单；结合动作描写补全环境细节。
3. 从题材与故事氛围推断画风：
   - 都市悬疑 → 写实/电影感/冷色调
   - 玄幻仙侠 → 国风/水墨/飘逸
   - 轻松日常 → 明亮/治愈/柔和
   - 用户有明确偏好时以用户为准。
4. 按 `script/v1` 的角色出现顺序分配 `char-001`…，按场景首次出现顺序分配 `loc-001`…。

## 输出结构（bible/v1）

```
bible.json
├─ schema/version/project_id
├─ style { name, description, palette[], keywords[], aspect_ratio }
├─ characters[] { id, name, role, appearance, personality, expression_profile{baseline, expression_map{}, motion_style}, outfits[], voice, reference_image? }
├─ locations[] { id, name, description, reference_image? }
└─ props[] { id, name, description }
```

## 工作流

1. 读 `../novel-to-manju-contracts/references/contracts-guide.md` 的 `bible` 节。
2. 读本规则。
3. 从 `script.json` 提取角色/场景/风格，产出 `03-bible/bible.json`。
4. 验收：`acceptance_check.py <项目目录> --stages project,script,bible`（会校验 id 引用一致性）。
5. 更新 `project.json` 的 `pipeline.bible.status=done`。

## 常见坑

- 角色 id 与剧本对不上 → 验收 FAIL，务必逐一核对。
- `appearance` 写得太抽象 → 画面生成时角色每格都变样。
- `keywords` 为空 → 验收 WARN，且画面风格会漂移。
- `expression_map` 缺情绪或写成抽象词 → 画面失去性格差异，验收 FAIL。
- 不同角色的同一情绪写得差不多 → 违背"人物维度"目标，务必做出明显差异。
