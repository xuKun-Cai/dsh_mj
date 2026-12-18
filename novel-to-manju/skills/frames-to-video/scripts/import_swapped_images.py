#!/usr/bin/env python3
"""Import downloaded Cheso images into the swap folder automatically.

You download the Cheso images to ANY folder on your machine (in generation
order, or with any names). This script maps them to shot-001..shot-026 using
the MANIFEST.json order and copies/renames them into 05-frames/swap/.

No API, no token, no network — it just organizes files you already downloaded.

Usage:
    # 1) see what would happen (dry run)
    python3 import_swapped_images.py <project_dir> <download_folder> --dry-run
    # 2) actually import
    python3 import_swapped_images.py <project_dir> <download_folder>

Mapping rules (in priority order):
  1. Filename already matches a shot id (e.g. shot-003.png or shot_003_xxx.png):
     use that shot directly.
  2. Otherwise sort remaining images by file mtime (generation order) and
     assign them to the remaining shots in MANIFEST order.
  3. Prints a full mapping report so you can verify before composing.
"""
import argparse
import re
import shutil
from pathlib import Path

IMG_EXT = {".png", ".jpg", ".jpeg", ".webp"}


def shot_from_name(name):
    m = re.search(r"shot[-_ ]?0*(\d+)", name, re.I)
    return int(m.group(1)) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_dir")
    ap.add_argument("download_folder")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    proj = Path(args.project_dir).resolve()
    dl = Path(args.download_folder).resolve()
    swap = proj / "05-frames/swap"
    man = __import__("json").loads((swap / "MANIFEST.json").read_text(encoding="utf-8"))
    shots = [r["shot_id"] for r in man["frames"]]
    shot_nums = {int(re.search(r"(\d+)", s).group(1)): s for s in shots}

    files = sorted((p for p in dl.iterdir() if p.is_file() and p.suffix.lower() in IMG_EXT),
                   key=lambda p: p.stat().st_mtime)
    if not files:
        raise SystemExit(f"No images found in {dl}")

    assignment = {}
    used = set()
    # pass 1: explicit shot id in filename
    for f in files:
        n = shot_from_name(f.name)
        if n and n in shot_nums and shot_nums[n] not in assignment:
            assignment[shot_nums[n]] = f
            used.add(f)
    # pass 2: only files with NO shot id in the name are auto-assigned by
    # mtime. A file whose name declares a shot id that is already taken
    # (e.g. a "_v2" alternate) must NOT leak into an unrelated shot.
    unlabeled = [f for f in files if f not in used and shot_from_name(f.name) is None]
    skipped = [f.name for f in files if f not in used and shot_from_name(f.name) is not None]
    remaining_shots = [s for s in shots if s not in assignment]
    for shot, f in zip(remaining_shots, unlabeled):
        assignment[shot] = f
    if skipped:
        print(f"Skipped {len(skipped)} file(s) with a duplicate/ambiguous shot id: {skipped}")

    print(f"Found {len(files)} image(s) for {len(shots)} shots")
    print(f"{'SHOT':<12} {'SOURCE FILE'}")
    print("-" * 70)
    for s in shots:
        f = assignment.get(s)
        print(f"{s:<12} {f.name if f else '(none — will use fallback)'}")

    if args.dry_run:
        print("\nDry run only. Nothing copied.")
        return

    n = 0
    for s, f in assignment.items():
        if not f:
            continue
        dst = swap / f"{s}.png"
        if f.suffix.lower() == ".png":
            shutil.copy2(f, dst)
        else:
            # normalize to png via PIL if needed
            from PIL import Image
            Image.open(f).convert("RGB").save(dst)
        n += 1
    print(f"\nImported {n} image(s) into {swap}")
    print("Next: python3 skills/frames-to-video/scripts/assemble_from_swap.py <project_dir> --fast")


if __name__ == "__main__":
    main()
