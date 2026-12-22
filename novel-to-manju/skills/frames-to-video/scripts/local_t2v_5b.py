#!/usr/bin/env python3
"""Local T2V with FastMetal-5B-QAD — 720p, closer to Seedance quality.

Verified model: FastVideo/FastMetal-5B-QAD (ModelScope, ~5.3GB MLX INT8).
Official benchmark: 5s 720p clip in 151s, 9.3GB peak memory on Apple Silicon.

Usage:
    python3 local_t2v_5b.py "prompt" out.mp4 [--frames 81] [--portrait]
"""
import argparse
import subprocess
from pathlib import Path

HOME_DIR = Path("/Users/wz/Library/Application Support/dsh-desktop/harness")
TOOLS = HOME_DIR / "tools"
MODEL = HOME_DIR / "models/fastmetal5/models/FastVideo--FastMetal-5B-QAD/snapshots/master"
SCRIPT = TOOLS / "fastvideo-src/examples/inference/basic/mlx_wan22_generate.py"
PY = HOME_DIR / "dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3"
FAKE_HOME = HOME_DIR / ".home"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt")
    ap.add_argument("output")
    ap.add_argument("--frames", type=int, default=81, help="81≈5s at 24fps; must be 4n+1")
    ap.add_argument("--portrait", action="store_true", help="720x1280 like the reference clip")
    ap.add_argument("--steps", type=int, default=3)
    args = ap.parse_args()

    out = Path(args.output).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    # Reference video is 720x1280 portrait; 5B native is 1280x704 landscape.
    w, h = (704, 1280) if args.portrait else (1280, 704)
    cmd = [str(PY), str(SCRIPT),
           "--mlx-checkpoint", str(MODEL),
           "--text-encoder-root", str(MODEL),
           "--vae-root", str(MODEL) + "/vae",
           "--prompt", args.prompt,
           "--height", str(h), "--width", str(w),
           "--num-frames", str(args.frames),
           "--output-path", str(out)]
    env = {"HOME": str(FAKE_HOME), "PYTHONPATH": str(TOOLS / "fastvideo-src"),
           "MPLCONFIGDIR": "/tmp/mpl", "PATH": "/usr/bin:/bin:/opt/homebrew/bin"}
    r = subprocess.run(cmd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode != 0 or not out.exists():
        raise SystemExit(f"5B T2V failed:\n{r.stdout[-2000:]}")
    print(f"wrote {out} ({out.stat().st_size/1024:.0f}KB)")


if __name__ == "__main__":
    main()
