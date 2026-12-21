#!/usr/bin/env python3
"""Lip-sync a Cheso portrait to its TTS audio with Wav2Lip (local, free).

Uses:
  - Wav2Lip weights: GYMaster/Wav2lip (wav2lip.pth), ModelScope
  - model code: tools/wav2lip/models/
  - face box: MediaPipe FaceLandmarker (instead of the original SFD detector)
  - mel features: pure numpy STFT + mel filterbank (no librosa/torchaudio)

The portrait is a still image; it is repeated as "video frames" and Wav2Lip
animates the mouth region to match the audio. Head/body stay still (that is
Wav2Lip's scope), but the lips move naturally with speech — a big step above
static slides.

Usage: python3 wav2lip_animate.py <image.png> <audio.mp3> <out.mp4> [--fps 25]
"""
import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
import torch
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

TOOLS = Path("/Users/wz/Library/Application Support/dsh-desktop/harness/tools/wav2lip")
MODEL = Path("/Users/wz/Library/Application Support/dsh-desktop/harness/models/wav2lip/wav2lip.pth")
LANDMARK = Path("/Users/wz/Library/Application Support/dsh-desktop/harness/tools/mediapipe/face_landmarker.task")
sys.path.insert(0, str(TOOLS))


def load_mel(wav_path):
    """16kHz mono -> 80-dim mel spectrogram, Wav2Lip conventions."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        w16 = tf.name
    try:
        subprocess.run(["ffmpeg", "-y", "-i", wav_path, "-ac", "1", "-ar", "16000", w16],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        import wave
        wf = wave.open(w16, "rb")
        raw = wf.readframes(wf.getnframes())
        y = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    finally:
        os.unlink(w16)
    n_fft, hop, n_mels = 800, 200, 80
    # frame signal
    if len(y) < n_fft:
        y = np.pad(y, (0, n_fft - len(y)))
    n_frames = 1 + (len(y) - n_fft) // hop
    frames = np.stack([y[i * hop:i * hop + n_fft] for i in range(n_frames)])
    window = np.hanning(n_fft)
    spec = np.abs(np.fft.rfft(frames * window, axis=1)).T  # (freq, frames)
    # mel filterbank (HTK formula)
    fmin, fmax = 0.0, 8000.0
    def hz2mel(hz): return 2595.0 * np.log10(1.0 + hz / 700.0)
    def mel2hz(m): return 700.0 * (10 ** (m / 2595.0) - 1.0)
    mel_pts = np.linspace(hz2mel(fmin), hz2mel(fmax), n_mels + 2)
    hz_pts = mel2hz(mel_pts)
    bins = np.floor((n_fft + 1) * hz_pts / 16000).astype(int)
    fb = np.zeros((n_mels, spec.shape[0]))
    for i in range(n_mels):
        for j in range(bins[i], bins[i + 1]):
            fb[i, j] = (j - bins[i]) / max(1, bins[i + 1] - bins[i])
        for j in range(bins[i + 1], bins[i + 2]):
            fb[i, j] = (bins[i + 2] - j) / max(1, bins[i + 2] - bins[i + 1])
    mel = np.dot(fb, spec)
    mel = np.log(np.maximum(mel, 1e-5))
    return mel  # (80, n_frames)


def face_box(img_bgr):
    opts = vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(LANDMARK)), num_faces=1)
    det = vision.FaceLandmarker.create_from_options(opts)
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    res = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not res.face_landmarks:
        return None
    h, w = img_bgr.shape[:2]
    lm = np.array([[p.x * w, p.y * h] for p in res.face_landmarks[0]])
    x0, y0 = lm.min(axis=0)
    x1, y1 = lm.max(axis=0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    s = max(x1 - x0, y1 - y0) * 1.25
    cx = np.clip(cx, s / 2, w - s / 2)
    cy = np.clip(cy, s / 2, h - s / 2)
    return int(cx - s / 2), int(cy - s / 2), int(s), int(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("audio")
    ap.add_argument("output")
    ap.add_argument("--fps", type=int, default=25)
    ap.add_argument("--batch", type=int, default=16)
    args = ap.parse_args()

    img = cv2.imread(args.image)
    if img is None:
        raise SystemExit("cannot read image")
    box = face_box(img)
    if box is None:
        raise SystemExit("no face detected")
    x, y, bw, bh = box
    print(f"face box: {box}", flush=True)

    mel = load_mel(args.audio)
    n_frames = mel.shape[1]
    print(f"mel frames: {n_frames}", flush=True)

    from models.wav2lip import Wav2Lip
    net = Wav2Lip()
    ck = torch.load(str(MODEL), map_location="cpu", weights_only=False)
    net.load_state_dict({k.replace("module.", ""): v for k, v in ck["state_dict"].items()})
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    net.to(device).eval()
    print(f"Wav2Lip ready on {device}", flush=True)

    face_crop = cv2.resize(img[y:y + bh, x:x + bw], (96, 96))
    cf = cv2.cvtColor(face_crop, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    # Wav2Lip input is 6 channels: [lower-half-masked face, original face]
    masked = cf.copy()
    masked[:32, :, :] = 0.0  # zero out upper 1/3 -> keep lower face (mouth region)
    face6 = np.concatenate([masked, cf], axis=2)  # (96, 96, 6)
    face_t = torch.tensor(face6[None, :, :, :]).permute(0, 3, 1, 2).float().to(device)  # (1,6,96,96)
    mel = mel.astype(np.float32)

    out = Path(args.output); out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".silent.mp4")
    # Mel frame rate = 16000/200 = 80 fps. Video fps is lower, so each video
    # frame samples a 16-step mel window centered at its time (windows overlap).
    mel_window = 16
    mel_fps = 80.0
    duration_s = n_frames / mel_fps
    n_out = max(1, int(duration_s * args.fps))
    fps = args.fps
    vw = cv2.VideoWriter(str(tmp), cv2.VideoWriter_fourcc(*"mp4v"), fps, (img.shape[1], img.shape[0]))
    for i in range(n_out):
        center = int(i * mel_fps / fps)
        s = center - mel_window // 2
        mel_chunk = mel[:, max(0, s):max(0, s) + mel_window]  # (80, <=16)
        if mel_chunk.shape[1] < mel_window:
            mel_chunk = np.pad(mel_chunk, ((0, 0), (0, mel_window - mel_chunk.shape[1])))
        # audio encoder is conv2d: (B, 1, 80, 16) for a single window
        mel_t = torch.tensor(mel_chunk[None, None, :, :]).float().to(device)
        with torch.no_grad():
            pred = net(mel_t, face_t)
        p = pred.squeeze(0).permute(1, 2, 0).cpu().numpy()
        p = (np.clip(p, 0, 1) * 255).astype(np.uint8)
        p = cv2.cvtColor(p, cv2.COLOR_RGB2BGR)
        frame = img.copy()
        # Only the lower 2/3 of Wav2Lip's 96x96 output is meaningful (mouth
        # region). Blend it back with a soft mask so the top seam disappears.
        pred_full = cv2.resize(p, (bw, bh))
        mask = np.zeros((bh, bw), dtype=np.float32)
        blend_start = int(bh * 0.30)
        mask[blend_start:, :] = 1.0
        # feather the top transition
        feather = int(bh * 0.10)
        for rr in range(feather):
            mask[blend_start + rr, :] = (rr + 1) / feather
        mask3 = mask[:, :, None]
        orig_crop = img[y:y + bh, x:x + bw].astype(np.float32)
        blended = (orig_crop * (1 - mask3) + pred_full.astype(np.float32) * mask3).astype(np.uint8)
        frame[y:y + bh, x:x + bw] = blended
        vw.write(frame)
    vw.release()
    subprocess.run(["ffmpeg", "-y", "-i", str(tmp), "-i", args.audio,
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(out)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tmp.unlink(missing_ok=True)
    print(f"wrote {out}", flush=True)


if __name__ == "__main__":
    main()
