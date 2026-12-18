#!/usr/bin/env python3
"""Assemble a manju video from a user-managed image swap folder.

Design: the user downloads AI images (from Cheso or anywhere) into
<project>/05-frames/swap/<shot_id>.png, reviews them, and replaces any image
they dislike. This script copies those images into the frames pipeline,
burns clean subtitles with PIL, and calls assemble_video.py.

Missing images: if a shot has no swap image, the existing frame from
frames.json is used (so the video can still be built). The script reports
exactly which shots are using fallback frames.

Usage:
    python3 assemble_from_swap.py <project_dir> [--fast]
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
SKILL = HERE.parent


def pil_python():
    """Return a python interpreter that has PIL available.

    The subtitle burner needs PIL, which lives in the DSH bundled Python, not
    necessarily in sys.executable. Try a few known locations.
    """
    candidates = [
        sys.executable,
        Path.home() / "Library/Application Support/dsh-desktop/harness/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3",
    ]
    for py in candidates:
        if not py or not Path(str(py)).exists():
            continue
        try:
            r = subprocess.run([str(py), "-c", "import PIL"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if r.returncode == 0:
                return str(py)
        except Exception:
            pass
    return sys.executable


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_dir")
    ap.add_argument("--fast", action="store_true")
    args = ap.parse_args()
    proj = Path(args.project_dir).resolve()
    swap = proj / "05-frames/swap"

    # 1) read manifest
    man_path = swap / "MANIFEST.json"
    if not man_path.exists():
        raise SystemExit(f"MANIFEST.json not found in {swap}")
    manifest = json.loads(man_path.read_text(encoding="utf-8"))

    # 2) load frames.json current paths (fallback) and map by shot_id
    fp = proj / "05-frames/frames.json"
    frames = json.loads(fp.read_text(encoding="utf-8"))
    byid = {f["shot_id"]: f for f in frames["frames"]}

    used, fallback = [], []
    for row in manifest["frames"]:
        sid = row["shot_id"]
        src = proj / row["local_file"]
        # Prefer pre-downscaled images (_prepped) when available: originals are
        # 5440x3060 (~27MB) and make ffmpeg rescale extremely slowly.
        prepped = proj / f"05-frames/_prepped/{sid}.png"
        if prepped.exists():
            src = prepped
        dst = proj / f"05-frames/_final_src/{sid}.png"
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.exists():
            shutil.copy(src, dst)
            byid[sid]["image_path"] = f"05-frames/_final_src/{sid}.png"
            byid[sid]["notes"] = "user-provided swap image"
            byid[sid].pop("notes_meta_original", None)  # clear stale pre-swap source
            used.append(sid)
        else:
            # keep current frame as fallback
            fallback.append(sid)
    fp.write_text(json.dumps(frames, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Swap images used: {len(used)}  Fallback frames: {len(fallback)}")
    if fallback:
        print(f"  Fallback shots: {fallback[:8]}{' ...' if len(fallback)>8 else ''}")

    # 3) burn subtitles onto the chosen frames (PIL, no ffmpeg libass needed)
    burn = SKILL / "burn_subtitles_local.py"
    r = subprocess.run([pil_python(), str(burn), str(proj)],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        raise SystemExit("subtitle burn failed")

    # 4) assemble video
    asm = SKILL / "assemble_video.py"
    cmd = [sys.executable, str(asm), str(proj)]
    if args.fast:
        cmd.append("--fast")
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        raise SystemExit("assemble failed")

    # 5) mark final quality based on whether all swaps were provided
    qp = proj / "07-final/final.json"
    q = json.loads(qp.read_text(encoding="utf-8"))
    q["image_source"] = "user-managed swap folder" if not fallback else "mixed (swap + fallback)"
    q["swap_images_used"] = len(used)
    q["fallback_shots"] = fallback
    qp.write_text(json.dumps(q, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Done. {len(used)}/{len(used)+len(fallback)} shots use your images.")


if __name__ == "__main__":
    main()
