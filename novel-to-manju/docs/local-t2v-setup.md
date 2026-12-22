# 本机文生视频（FastMetal-QAD）— 已安装可用

免费、离线、Apple Silicon 原生。在本机 M1 Pro 16GB 实测通过。

## 状态：✅ 已安装并验证

- 模型：`FastVideo/FastMetal-1.3B-QAD`（ModelScope 下载，1.51GB）
  - 路径：`models/fastmetal/models/FastVideo--FastMetal-1.3B-QAD/snapshots/master`
- 推理框架：`tools/fastvideo-src`（FastVideo 官方源码）
- 推理脚本：`tools/mlx_wan_prompt_to_video.py`（官方入口）
- 封装脚本：`skills/frames-to-video/scripts/local_t2v.py`
- 实测：21 帧 480p 约 200 秒，峰值内存 2.76GB，画面质量接近参考视频

## 用法

```bash
python3 skills/frames-to-video/scripts/local_t2v.py \
  "a cinematic portrait, rain at night, warm lamp, slow camera push-in, film quality" \
  output.mp4 --frames 21 --width 832 --height 480
```

- `--frames 21` ≈ 1.3 秒；`--frames 81` ≈ 5 秒（4n+1）
- 更高质量：把 `local_t2v.py` 里的 `MODEL` 换成 `FastMetal-5B-QAD`（ModelScope 同名仓库，约 15GB，内存约 9.3GB，720p）

## 关键坑（已解决，记录备查）

1. 缓存目录 `~/.cache/fastvideo` 被沙箱拦截 → 脚本运行时设 `HOME=<harness>/.home`
2. TAEHV 解码器需要从 GitHub 下载，网络不通 → 用 `--decode-backend wan-vae`（模型自带 VAE，稍慢但无需下载）
3. fastvideo 依赖多（transformers 5.15、tokenizers<0.23 等），已全部装齐；降 transformers 到 4.x 会破坏它

## 效果定位

- 文生视频（T2V）：从文字生成镜头
- 图生视频（I2V）：需换 5B TI2V 模型（24GB，本机下载/运行受限）
- 与 Seedance 的差距：FastMetal-1.3B 是轻量快速模型，画质和指令遵循明显弱于 Seedance 2.0；5B 版更接近但仍非同级

## 2026-12-22 更新：5B 已验证，效果接近参考视频

- 模型：`FastVideo/FastMetal-5B-QAD`（ModelScope，5.3GB），路径 `models/fastmetal5`
- 入口：`tools/fastvideo-src/examples/inference/basic/mlx_wan22_generate.py`
- 封装：`skills/frames-to-video/scripts/local_t2v_5b.py`（`--portrait` 出 704×1280 竖屏）
- 实测：M1 Pro 16GB 生成 41 帧 720p 竖屏约 12-15 分钟，输出 1.7 秒
- 效果：真人质感、光影、细节明显优于 1.3B，接近参考视频（720×1280 便利店镜头）水准
- 关键：`examples/` 目录需加 `__init__.py` 才能 import；缓存仍用 fake HOME
- 结论：质量差主要是 1.3B 档位 + 640×384 分辨率问题，不是提示词
