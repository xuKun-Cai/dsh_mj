#!/usr/bin/env python3
"""Turn a static Cheso portrait into a short video clip with Stable Video Diffusion.

Local, free, offline. Model: AI-ModelScope/stable-video-diffusion-img2vid-xt
(svd_xt.safetensors, downloaded from ModelScope CDN). Runs on Apple Silicon MPS.

Usage:
    python3 svd_animate.py <image.png> <out.mp4> [--fps 7] [--frames 14] [--height 320]

Notes:
  - SVD-XT was trained for 25 frames at 7 fps, 576x1024. On 16GB unified memory
    we reduce height (e.g. 320/384) and frame count (14) to fit.
  - Output clips are short (~2s); concatenate/loop to match shot duration.
"""
import argparse
import subprocess
import time
from pathlib import Path

import torch
from diffusers import StableVideoDiffusionPipeline
from PIL import Image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("output")
    ap.add_argument("--model", default="/Users/wz/Library/Application Support/dsh-desktop/harness/models/svd_diffusers/models/AI-ModelScope--stable-video-diffusion-img2vid-xt/snapshots/master")
    ap.add_argument("--fps", type=int, default=7)
    ap.add_argument("--frames", type=int, default=14)
    ap.add_argument("--height", type=int, default=320)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    print(f"device={device} loading SVD from {args.model}", flush=True)
    t0 = time.time()
    pipe = StableVideoDiffusionPipeline.from_pretrained(
        args.model, dtype=torch.float16,
    )
    pipe.to(device)
    # Do NOT use attention/VAE slicing on MPS: it fragments work and stalls
    # the first denoise step for minutes. Unified memory handles whole tensors.
    print(f"model loaded in {time.time()-t0:.1f}s", flush=True)

    image = Image.open(args.image).convert("RGB")
    # resize to SVD-friendly dims (multiple of 8)
    w = int(image.width * args.height / image.height)
    w -= w % 8
    image = image.resize((w, args.height), Image.LANCZOS)
    print(f"input resized to {image.size}")

    generator = torch.manual_seed(args.seed)

    def progress(_pipe, _step, _timestep, callback_kwargs):
        print(f"  denoise step {_step}/25", flush=True)
        return callback_kwargs

    frames = pipe(
        image,
        decode_chunk_size=args.frames,
        num_frames=args.frames,
        generator=generator,
        motion_bucket_id=127,   # amount of motion
        noise_aug_strength=0.02,
        callback_on_step_end=progress,
    ).frames[0]

    out = Path(args.output); out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".silent.mp4")
    # save frames as lossless then encode
    for i, f in enumerate(frames):
        f.save(out.parent / f"_svd_{i:03d}.png")
    subprocess.run([
        "ffmpeg", "-y", "-framerate", str(args.fps),
        "-i", str(out.parent / "_svd_%03d.png"),
        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
        "-vf", f"scale=iw*2:ih*2", str(tmp),
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tmp.replace(out)
    for p in out.parent.glob("_svd_*.png"):
        p.unlink()
    print(f"wrote {out} ({len(frames)} frames, {time.time()-t0:.1f}s total)")


if __name__ == "__main__":
    main()
