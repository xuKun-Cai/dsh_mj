# 本机 I2V（图生视频）能力 — 状态与续接点

目标：效果优先、成本最低 —— 用本机 MLX 图生视频模型把 Cheso 静态图变成真正会动的镜头。

## 已完成（代码侧 100% 就绪）

1. 模型选定：`xorbits/Wan2.2-TI2V-5B-MLX`（ModelScope，24GB，MLX 原生，Apple Silicon 可跑）
2. 推理框架：`tools/mlx-video-src`（Blaizzy/mlx-video 源码 zip 安装）
   - 已清空 `mlx_video/__init__.py` 与 `mlx_video/models/__init__.py` 的重型 LTX 导入
   - 已修复依赖：numpy.testing、transformers 4.57、torchvision
   - CLI 验证通过：`PYTHONPATH=tools/mlx-video-src python -m mlx_video.models.wan_2.generate --help`
3. 工作流脚本：`skills/frames-to-video/scripts/i2v_generate.py`（单张 + --batch 两种模式）
   - 从 storyboard 的 camera/emotion 自动生成运镜提示词
   - 输出 `05-frames/_i2v/<shot_id>.mp4`

## 进行中（唯一阻塞）

模型下载（后台 job `bash-d6b630dd1108422a`，日志 `/tmp/wan_dl2.log`）：
- 目录：`models/wan22_mlx/models/xorbits--Wan2.2-TI2V-5B-MLX/snapshots/master`
- vae.safetensors 2.6GB ✅
- model.safetensors 8.2G/10G（88%）
- t5_encoder.safetensors 2.9G/11.4G（28%）
- 速度约 350KB/s，预计还需 6+ 小时；断点续传，中断后重跑 snapshot_download 即可

⚠️ 磁盘仅剩 11GB，下完需约 10GB，空间紧张。下载期间不要存大文件。

## 下载完成后的操作

```bash
PY="/Users/wz/Library/Application Support/dsh-desktop/harness/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3"
# 单镜头测试
$PY -u skills/frames-to-video/scripts/i2v_generate.py \
  projects/horror-test/05-frames/swap/shot-004.png \
  "cinematic push-in, subtle head movement, natural expression" /tmp/i2v_test.mp4 \
  --frames 41 --steps 20 --width 480 --height 832
# 批量（需先把 _final_src 从 swap 重建）
$PY -u skills/frames-to-video/scripts/i2v_generate.py --batch projects/horror-test
```

先用 41 帧 / 20 步 / 480p 做速度测试；确认 M1 Pro 16GB 跑得动再批量。

## 效果预期

Wan2.2 I2V 在权威评测（CVPR 2026 VABench、MindWorldBench）视觉质量接近 Seedance。
对应你提供的参考视频效果：静态图 → 角色微动 + 镜头推近 + 光影变化。
