# 本地生图后端（免费、离线、可插拔）

目标：不依赖收费三方服务，在本地生成高质量漫剧画面；同一套流水线在 macOS 与 Windows 都能跑。

## 设计：可插拔后端

上层流水线只调用一个统一接口 `generate_image(prompt, out_path, options)`，具体由哪个后端执行由配置决定：

```
novel-to-manju/skills/storyboard-to-frames/scripts/image_backends/
├── __init__.py          # generate_image() 统一入口，按配置分发
├── draw_things.py       # macOS：draw-things-cli（Apple Silicon CoreML/Metal）
├── comfyui.py           # Windows/Mac：ComfyUI 本地服务（Automatic1111 兼容 API）
└── config.json          # 当前启用哪个后端、模型、分辨率、步数
```

切换后端只改 `config.json` 的 `backend` 字段，流水线其它部分不变。

## 后端一：Draw Things CLI（macOS，推荐当前机器）

- 开源 GPLv3，Apple Silicon 原生加速，官方称 macOS 上最快
- 命令（官方 README 确认）：
  ```bash
  draw-things-cli generate --model <模型名> --prompt "<提示词>" --output <输出路径>
  # 查看模型：draw-things-cli models list
  # 确保模型：draw-things-cli models ensure <模型名>
  # 训练 LoRA：draw-things-cli train lora ...
  ```
- 模型目录默认：`~/Library/Containers/com.liuliu.draw-things/Data/Documents/Models`，可用 `--models-dir` / `DRAWTHINGS_MODELS_DIR` 覆盖
- 优点：无需 Python ML 环境，M1 Pro 直接跑
- 缺点：macOS 专用；模型需下载（Flux 量化约 6-8GB）

## 后端二：ComfyUI（Windows + macOS 通用）

- 开源，Windows 上生图的主力方案
- 通过本地 HTTP API（Automatic1111 兼容，端口 7860）调用
- 优点：跨平台、生态成熟、LoRA/ControlNet 支持最全
- 缺点：需装 Python + PyTorch + 模型，配置复杂

## 角色一致性（关键）

要让"二哈"和"红衣女人"每张图都是同一张脸，两条路：
1. **LoRA 训练**：用已生成的角色锚点图（如 shot-014 红衣女人、shot-004 二哈）各训练一个小 LoRA，生成时加载对应 LoRA + 触发词。Draw Things CLI 和 ComfyUI 都支持。
2. **img2img + 参考图**：以角色锚点图为参考做图生图，一致性弱于 LoRA 但零训练成本。

## 现实约束（诚实说明）

- 本机 M1 Pro / 16GB：能跑 Flux 量化版，但约 30秒~2分钟/张，26 张需 20-60 分钟
- 磁盘：生图前需保证至少 15GB 可用（当前约 27GB，勉强够）
- 质量：本地 Flux/SDXL 能出写实人像，但电影级 2K 人像、精准文字（如工装"物业管理"字样）仍可能不如商用模型，需要抽卡/后期

## 当前进度

- [  ] draw-things-cli 二进制下载（GitHub release 280MB，断点续传中）
- [  ] Flux 量化模型下载
- [  ] 测试图验证画质/速度
- [  ] 统一接口 + config 落地
- [  ] Windows ComfyUI 后端（换机时再做）
