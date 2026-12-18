"""macOS backend: draw-things-cli (free, offline, Apple Silicon accelerated).

Official commands (verified from draw-things-community README):
    draw-things-cli generate --model <name> --prompt "<text>" [--output <path>]
    draw-things-cli models list
    draw-things-cli models ensure <name>
    draw-things-cli train lora ...
"""
import os
import shutil
import subprocess
import time
from pathlib import Path

CLI_CANDIDATES = [
    shutil.which("draw-things-cli"),
    str(Path.home() / "Library/Application Support/dsh-desktop/harness/tools/draw-things/draw-things-cli"),
    "/opt/homebrew/bin/draw-things-cli",
]


def cli_path():
    for p in CLI_CANDIDATES:
        if p and Path(p).exists():
            return p
    return None


def generate(prompt, out_path, opts):
    cli = cli_path()
    if not cli:
        raise RuntimeError("draw-things-cli not found. See docs/local-image-backend.md")
    out = Path(out_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [cli, "generate", "--model", opts["model"], "--prompt", prompt]
    if opts.get("width") and opts.get("height"):
        cmd += ["--width", str(opts["width"]), "--height", str(opts["height"])]
    if opts.get("steps"):
        cmd += ["--steps", str(opts["steps"])]
    # CLI output flag name may vary by version; --output is the documented one.
    if str(out):
        cmd += ["--output", str(out)]
    t0 = time.time()
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                       env={**os.environ, "DRAWTHINGS_CLI": "1"})
    elapsed = time.time() - t0
    if r.returncode != 0 or not out.exists():
        raise RuntimeError(f"draw-things-cli failed (exit {r.returncode}): {r.stdout[-800:]}")
    return {"path": str(out), "backend": "draw_things", "model": opts["model"], "elapsed_s": round(elapsed, 1)}
