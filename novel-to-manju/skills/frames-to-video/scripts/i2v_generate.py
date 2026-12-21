#!/usr/bin/env python3
"""Image-to-video generation with a local MLX model (Apple Silicon, free).

This is the "effects-first" path: turn each Cheso still into a genuinely
moving clip with a local video diffusion model. Model: Wan2.2 TI2V-5B MLX
(downloaded from ModelScope to models/wan22_mlx).

Usage:
    python3 i2v_generate.py <image.png> <prompt> <out.mp4> [--frames 81] [--steps 30]
    python3 i2v_generate.py --batch <project_dir>   # all shots via storyboard

The --batch mode reads storyboard + manifest, builds a motion prompt from each
shot's camera/emotion, and writes clips to 05-frames/_i2v/<shot_id>.mp4.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

MODEL = Path("/Users/wz/Library/Application Support/dsh-desktop/harness/models/wan22_mlx")

MOTION_PROMPT = {
    "全景": "slow cinematic push-in, gentle camera movement, natural lighting flicker",
    "中景": "subtle camera dolly, character slight head movement, natural expression shift",
    "近景": "slow dramatic push-in, subtle facial expression change, eye blink, cinematic light",
    "特写": "slow zoom into face, micro expressions, natural eye movement, film grain",
    "中景跟拍": "gentle tracking shot, slight camera sway, natural body movement",
}


def build_prompt(shot, bible=None):
    a = shot.get("audio") or {}
    emo = a.get("emotion", "")
    base = MOTION_PROMPT.get(shot.get("camera", ""), "subtle natural motion, cinematic camera")
    emo_map = {"喜悦": "warm gentle smile", "悲伤": "subtle sorrowful expression",
               "惊讶": "eyes widen slightly", "坚定": "determined look",
               "愤怒": "tense expression", "温柔": "soft calm expression"}
    if emo in emo_map:
        base += ", " + emo_map[emo]
    return ("A cinematic live-action shot. The same person, same face, same clothing as the "
            f"reference image. {base}. Preserve identity and scene exactly. Photorealistic, "
            "35mm film, shallow depth of field, stable motion.")


def gen_one(image, prompt, out, frames=81, steps=30, w=832, h=480):
    src = Path("/Users/wz/Library/Application Support/dsh-desktop/harness/tools/mlx-video-src")
    env = {**__import__("os").environ, "PYTHONPATH": str(src)}
    cmd = [sys.executable, "-m", "mlx_video.models.wan_2.generate",
           "--model-dir", str(MODEL), "--image", str(image), "--prompt", prompt,
           "--width", str(w), "--height", str(h), "--num-frames", str(frames),
           "--steps", str(steps), "--seed", "42", "--output-path", str(out)]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    if r.returncode != 0 or not Path(out).exists():
        raise RuntimeError(f"I2V failed: {r.stdout[-500:]}")


def batch(project):
    proj = Path(project).resolve()
    sb = json.loads((proj / "04-storyboard/storyboard.json").read_text(encoding="utf-8"))
    outdir = proj / "05-frames/_i2v"
    outdir.mkdir(parents=True, exist_ok=True)
    for sh in sb["shots"]:
        sid = sh["id"]
        out = outdir / f"{sid}.mp4"
        if out.exists() and out.stat().st_size > 0:
            continue
        img = proj / f"05-frames/_final_src/{sid}.png"
        if not img.exists():
            continue
        prompt = build_prompt(sh)
        print(f"{sid}: {prompt[:70]}...", flush=True)
        try:
            gen_one(img, prompt, out)
        except Exception as e:
            print(f"  FAIL {sid}: {e}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image", nargs="?")
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("output", nargs="?")
    ap.add_argument("--batch", metavar="PROJECT")
    ap.add_argument("--frames", type=int, default=81)
    ap.add_argument("--steps", type=int, default=30)
    args = ap.parse_args()
    if args.batch:
        batch(args.batch)
    elif args.image and args.prompt and args.output:
        gen_one(args.image, args.prompt, args.output, args.frames, args.steps)
        print(f"wrote {args.output}")
    else:
        ap.error("provide image/prompt/output or --batch PROJECT")


if __name__ == "__main__":
    main()
