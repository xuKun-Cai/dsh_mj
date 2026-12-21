#!/usr/bin/env python3
"""Burn subtitles onto a final video with PIL (no ffmpeg libass/drawtext).

Reads subtitles.srt and draws each cue onto the corresponding video frames.
Uses a CJK font. Zero paid dependencies.

Usage: python3 burn_video_subtitles.py <input.mp4> <subtitles.srt> <output.mp4>
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = "/System/Library/Fonts/STHeiti Medium.ttc"


def parse_srt(path):
    text = Path(path).read_text(encoding="utf-8")
    blocks = re.split(r"\n\s*\n", text.strip())
    cues = []
    for b in blocks:
        lines = b.splitlines()
        if len(lines) < 3:
            continue
        m = re.match(r"(\d+):(\d+):(\d+),(\d+)\s*-->\s*(\d+):(\d+):(\d+),(\d+)", lines[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        txt = " ".join(lines[2:]).strip()
        cues.append((start, end, txt))
    return cues


def wrap(draw, text, font, maxw, maxlines=2):
    lines, cur = [], ""
    for ch in text:
        if draw.textlength(cur + ch, font=font) > maxw and cur:
            lines.append(cur); cur = ch
            if len(lines) >= maxlines: break
        else:
            cur += ch
    if cur and len(lines) < maxlines:
        lines.append(cur)
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("srt")
    ap.add_argument("output")
    args = ap.parse_args()

    cues = parse_srt(args.srt)
    cap = cv2.VideoCapture(args.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    tmp = Path(args.output).with_suffix(".silent.mp4")
    vw = cv2.VideoWriter(str(tmp), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    i = 0
    font_size = max(18, int(h * 0.045))
    font = ImageFont.truetype(FONT, font_size)
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        t = i / fps
        active = next((txt for s, e, txt in cues if s <= t <= e), "")
        if active:
            pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).convert("RGBA")
            overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            d = ImageDraw.Draw(overlay)
            lines = wrap(d, active, font, int(w * 0.88))
            band = font_size * len(lines) + int(font_size * 0.8)
            d.rectangle([0, h - band, w, h], fill=(0, 0, 0, 170))
            y = h - band + int(font_size * 0.2)
            for ln in lines:
                tw = d.textlength(ln, font=font)
                x = (w - tw) / 2
                for ox, oy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    d.text((x + ox, y + oy), ln, font=font, fill=(0, 0, 0, 255))
                d.text((x, y), ln, font=font, fill=(255, 248, 230, 255))
                y += int(font_size * 1.15)
            pil = Image.alpha_composite(pil, overlay).convert("RGB")
            frame = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
        vw.write(frame)
        i += 1
    cap.release(); vw.release()

    # mux audio from original
    subprocess.run(["ffmpeg", "-y", "-i", str(tmp), "-i", args.video,
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-map", "0:v:0", "-map", "1:a:0?", "-shortest",
                    str(args.output)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tmp.unlink(missing_ok=True)
    print(f"burned {len(cues)} subtitle cues into {i} frames -> {args.output}")


if __name__ == "__main__":
    main()
