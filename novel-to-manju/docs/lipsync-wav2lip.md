# 本地唇形同步（Wav2Lip）

让静态角色图"开口说话"——嘴随配音动。免费、离线、Apple Silicon 加速。

## 方案对比与选择过程

| 方案 | 结果 |
|------|------|
| 纯代码面部动画 v1（IDW 变形） | 扭曲牙齿，放弃 |
| 纯代码 v2（椭圆覆盖） | 像贴膏药，放弃 |
| **SVD 图生视频** | 能出真实运动，但 M1 Pro 16GB 单镜头 30-40 分钟，26 镜头不可行，放弃 |
| **Wav2Lip 唇形同步** | ✅ 轻量（400MB）、MPS 加速、几秒/段、嘴随语音动，采用 |

## 依赖（全部本地/免费）

- 权重：`GYMaster/Wav2lip` 的 `wav2lip.pth`（416MB，ModelScope CDN 下载）
- 模型代码：`tools/wav2lip/models/`（wav2lip.py + conv.py，来自官方开源仓库）
- 人脸框：MediaPipe FaceLandmarker（已装，复用之前的模型）
- mel 特征：纯 numpy STFT + mel filterbank（不依赖 librosa/torchaudio）
- 推理：torch 2.16 + MPS

## 用法

```bash
PY="/Users/wz/Library/Application Support/dsh-desktop/harness/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3"
MPLCONFIGDIR=/tmp/mpl "$PY" -u skills/frames-to-video/scripts/wav2lip_animate.py \
  <角色图.png> <配音.mp3> <输出.mp4> [--fps 25]
```

输出视频时长自动匹配配音。只驱动嘴部（下半脸羽化混合回原图），头部/身体保持静态——这是 Wav2Lip 的能力边界。

## 当前效果与限制

- ✅ 嘴随语音开合、时长精确匹配、无贴图瑕疵
- ⚠️ 若原图角色本就是咧嘴笑，嘴型变化范围被限制在"笑"的区间，视觉动感偏小
- ⚠️ 只有嘴动，头/身体/头发不动（要全身动需 SVD/AnimateDiff，本机跑不动）
- 若要看"动"的效果，请播放视频而非看单帧截图
