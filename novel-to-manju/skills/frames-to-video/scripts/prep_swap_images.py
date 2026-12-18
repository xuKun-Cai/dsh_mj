#!/usr/bin/env python3
"""Downscale swap images to a video-friendly resolution once, up front.

Cheso exports 5440x3060 (~27MB) PNGs. Feeding those directly to ffmpeg for
26 shots is slow. This script resizes each swap/*.png to a target resolution
(default 1280x720), center-cropping to the target aspect ratio first, and
writes to 05-frames/_prepped/<shot_id>.png. Re-run safe: skips unchanged.

Usage:
    python3 prep_swap_images.py <project_dir> [--width 1280] [--height 720]
"""
import argparse
from pathlib import Path

from PIL import Image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_dir")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    args = ap.parse_args()
    proj = Path(args.project_dir).resolve()
    src_dir = proj / "05-frames/swap"
    out_dir = proj / "05-frames/_prepped"
    out_dir.mkdir(exist_ok=True)
    files = sorted(src_dir.glob("shot-*.png"))
    if not files:
        raise SystemExit(f"No shot-*.png in {src_dir}")
    done = 0
    for f in files:
        out = out_dir / f.name
        if out.exists() and out.stat().st_mtime >= f.stat().st_mtime:
            continue
        img = Image.open(f).convert("RGB")
        sw, sh = img.size
        target = args.width / args.height
        if sw / sh > target:  # too wide -> crop sides
            nw = int(sh * target)
            x = (sw - nw) // 2
            img = img.crop((x, 0, x + nw, sh))
        else:  # too tall -> crop top/bottom
            nh = int(sw / target)
            y = (sh - nh) // 2
            img = img.crop((0, y, sw, y + nh))
        img.resize((args.width, args.height), Image.LANCZOS).save(out, optimize=True)
        done += 1
    print(f"Prepped {done} image(s) -> {out_dir} ({args.width}x{args.height})")
    print(f"Total available: {len(files)}")
    if len(files) < 26:
        missing = [f"shot-{i:03d}" for i in range(1, 27)
                   if not (src_dir / f"shot-{i:03d}.png").exists()]
        print(f"Missing {len(missing)}: {missing}")


if __name__ == "__main__":
    main()
