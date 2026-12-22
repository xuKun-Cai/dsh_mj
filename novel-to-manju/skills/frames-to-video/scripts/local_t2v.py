#!/usr/bin/env python3
"""Local text-to-video with FastMetal-1.3B-QAD (Apple Silicon MLX, free).

Verified on M1 Pro 16GB: ~200s for 21 frames at 480p, 2.76GB peak memory.
This is a T2V model; for image-to-video use i2v_generate.py.

Usage:
    python3 local_t2v.py "a cinematic shot..." out.mp4 [--frames 21] [--seconds 5]

Quality note: FastMetal-1.3B is the fastest local option. For closer-to-Seedance
quality use the 5B checkpoint (needs ~9GB memory, slower), swap MODEL below.
"""
import argparse
import subprocess
import sys
from pathlib import Path

HOME_DIR = Path("/Users/wz/Library/Application Support/dsh-desktop/harness")
TOOLS = HOME_DIR / "tools"
MODEL = HOME_DIR / "models/fastmetal/models/FastVideo--FastMetal-1.3B-QAD/snapshots/master"
SCRIPT = TOOLS / "mlx_wan_prompt_to_video.py"
PY = HOME_DIR / "dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3"
FAKE_HOME = HOME_DIR / ".home"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt")
    ap.add_argument("output")
    ap.add_argument("--frames", type=int, default=21, help="must be 4n+1; 21≈1.3s, 81≈5s")
    ap.add_argument("--width", type=int, default=832)
    ap.add_argument("--height", type=int, default=480)
    ap.add_argument("--steps", type=int, default=3)
    ap.add_argument("--decode-backend", choices=["wan-vae", "taehv"], default="wan-vae")
    args = ap.parse_args()

    out = Path(args.output).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(PY), str(SCRIPT),
           "--model-root", str(MODEL), "--mlx-checkpoint", str(MODEL),
           "--prompt", args.prompt,
           "--height", str(args.height), "--width", str(args.width),
           "--num-frames", str(args.frames), "--num-inference-steps", str(args.steps),
           "--decode-backend", args.decode_backend,
           "--output-path", str(out)]
    env = {"HOME": str(FAKE_HOME), "PYTHONPATH": str(TOOLS / "fastvideo-src"),
           "MPLCONFIGDIR": "/tmp/mpl", "PATH": "/usr/bin:/bin:/opt/homebrew/bin"}
    r = subprocess.run(cmd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode != 0 or not out.exists():
        raise SystemExit(f"T2V failed:\n{r.stdout[-1500:]}")
    print(f"wrote {out} ({out.stat().st_size/1024:.0f}KB)")


if __name__ == "__main__":
    main()
