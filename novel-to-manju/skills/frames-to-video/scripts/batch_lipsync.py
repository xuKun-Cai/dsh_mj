#!/usr/bin/env python3
"""Generate Wav2Lip lip-sync clips for every dialogue shot (local, free).

For each storyboard shot with dialogue and a generated voice track, run
wav2lip_animate.py on the character image + voice audio. Output clips go to
05-frames/_lipsync/<shot_id>.mp4 and are consumed by cinematic_assemble.py.

Usage: python3 batch_lipsync.py <project_dir>
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
SKILL = HERE.parent


def pil_python():
    candidates = [sys.executable,
                  Path.home() / "Library/Application Support/dsh-desktop/harness/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3"]
    for py in candidates:
        if not py or not Path(str(py)).exists():
            continue
        r = subprocess.run([str(py), "-c", "import PIL"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if r.returncode == 0:
            return str(py)
    return sys.executable


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_dir")
    ap.add_argument("--force", action="store_true", help="regenerate existing clips")
    args = ap.parse_args()
    proj = Path(args.project_dir).resolve()
    sb = json.loads((proj / "04-storyboard/storyboard.json").read_text(encoding="utf-8"))
    au = json.loads((proj / "06-audio/audio.json").read_text(encoding="utf-8"))
    voice = {t["shot_id"]: t for t in au.get("tracks") or []
             if t.get("type") == "voice" and t.get("status") == "generated"}
    outdir = proj / "05-frames/_lipsync"
    outdir.mkdir(parents=True, exist_ok=True)
    py = pil_python()
    script = SKILL / "wav2lip_animate.py"
    done, skipped, failed = 0, 0, 0
    for sh in sb["shots"]:
        sid = sh["id"]
        a = sh.get("audio") or {}
        if not a.get("dialogue") or sid not in voice:
            continue
        out = outdir / f"{sid}.mp4"
        if out.exists() and out.stat().st_size > 0 and not args.force:
            skipped += 1
            continue
        img = proj / f"05-frames/_final_src/{sid}.png"
        if not img.exists():
            img = proj / f"05-frames/swap/{sid}.png"
        vp = proj / voice[sid]["file_path"]
        if not img.exists() or not vp.exists():
            failed += 1
            continue
        cmd = [py, "-u", str(script), str(img), str(vp), str(out), "--fps", "24"]
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           env={**__import__("os").environ, "MPLCONFIGDIR": "/tmp/mpl"})
        if r.returncode == 0 and out.exists():
            done += 1
            print(f"  OK {sid}", flush=True)
        else:
            failed += 1
            print(f"  FAIL {sid}: {r.stdout[-200:]}", flush=True)
    print(f"lipsync: {done} generated, {skipped} existing, {failed} failed")


if __name__ == "__main__":
    main()
