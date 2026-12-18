#!/usr/bin/env python3
"""Burn subtitles into frames with PIL (no ffmpeg libass/subtitles filter needed).

Draws each shot's dialogue/narration as a clean bottom subtitle band with a
CJK font, into a COPY of the frame saved under 05-frames/_subtitled/. Updates
frames.json image_path to point at the subtitled copies so assemble_video.py
uses them. Idempotent and safe to re-run: always re-copies from the originals
tracked in notes['original_image_path'].

Usage:
    python3 burn_subtitles_local.py <project_dir>
"""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "/System/Library/Fonts/STHeiti Medium.ttc"


def wrap(d, text, font, maxw, maxlines=3):
    lines, cur = [], ""
    for ch in text:
        if d.textlength(cur + ch, font=font) > maxw and cur:
            lines.append(cur)
            cur = ch
            if len(lines) >= maxlines:
                break
        else:
            cur += ch
    if cur and len(lines) < maxlines:
        lines.append(cur)
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_dir")
    args = ap.parse_args()
    proj = Path(args.project_dir).resolve()
    sb = json.loads((proj / "04-storyboard/storyboard.json").read_text(encoding="utf-8"))
    fp = proj / "05-frames/frames.json"
    frames = json.loads(fp.read_text(encoding="utf-8"))
    byid = {f["shot_id"]: f for f in frames["frames"]}
    outdir = proj / "05-frames/_subtitled"
    outdir.mkdir(exist_ok=True)
    done = 0
    for sh in sb["shots"]:
        sid = sh["id"]
        fr = byid[sid]
        # Source of truth is the CURRENT image_path. Only when it already
        # points to a previously subtitled image do we fall back to the
        # remembered original — otherwise re-running after a swap would
        # silently burn subtitles onto stale pre-swap frames.
        ip = fr.get("image_path") or ""
        if "_subtitled/" in ip:
            orig = fr.get("notes_meta_original") or ip
        else:
            orig = ip
            fr["notes_meta_original"] = ip
        src = proj / orig
        if not src.exists():
            src = proj / ip
        img = Image.open(src).convert("RGB")
        w, h = img.size
        a = sh.get("audio") or {}
        text = (a.get("dialogue") or a.get("narration") or "").strip()
        speaker = (a.get("speaker") or "").strip()
        if text:
            fs = max(16, int(h * 0.052))
            font = ImageFont.truetype(FONT, fs)
            small = ImageFont.truetype(FONT, max(13, int(fs * 0.78)))
            overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(overlay)
            label = (speaker + "：" if speaker else "") + text
            lines = wrap(d, label, font, int(w * 0.88))
            bandh = fs * len(lines) + fs * 0.9
            d.rectangle([0, h - bandh, w, h], fill=(0, 0, 0, 165))
            y = h - bandh + int(fs * 0.25)
            for ln in lines:
                tw = d.textlength(ln, font=font)
                x = (w - tw) / 2
                # outline for readability
                for ox, oy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    d.text((x + ox, y + oy), ln, font=font, fill=(0, 0, 0, 255))
                d.text((x, y), ln, font=font, fill=(255, 248, 230, 255))
                y += int(fs * 1.15)
            img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        out = outdir / f"{sid}.png"
        img.save(out)
        fr["notes_meta_original"] = orig
        fr["image_path"] = f"05-frames/_subtitled/{sid}.png"
        done += 1
    fp.write_text(json.dumps(frames, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Burned subtitles into {done} frames")


if __name__ == "__main__":
    main()
