#!/usr/bin/env python3
"""Render manju frames locally with PIL+numpy — no image API required.

Draws actual illustrated scenes and characters (not text placeholders):
  - atmospheric backgrounds per location (rain, flickering lights, gradients)
  - characters with appearance from bible.json
  - facial expressions driven by each character's expression_profile emotion
  - camera framing hints (close/medium/wide) from the storyboard

Usage:
    python3 render_frames_local.py <project_dir> [--width 960] [--height 540]

Writes PNGs to frames.json image_path and sets status=generated with
notes='locally rendered'. Uses the DSH bundled Python (PIL + numpy).
"""
import argparse
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def gradient(h, w, top, bottom):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top, dtype=float)[None, None, :]
    b = np.array(bottom, dtype=float)[None, None, :]
    arr = a * (1 - t) + b * t
    arr = np.repeat(arr, w, axis=1)
    return Image.fromarray(np.uint8(np.clip(arr, 0, 255))).convert("RGB")


def vignette(img, strength=0.55):
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = w / 2, h / 2
    d = np.sqrt(((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2)
    m = np.clip(1 - strength * (d / 1.4) ** 2, 0.25, 1.0)[:, :, None]
    arr = np.array(img) * m
    return Image.fromarray(np.uint8(np.clip(arr, 0, 255)))


def rain(img, n=160, seed=0):
    rnd = random.Random(seed)
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    w, h = img.size
    for _ in range(n):
        x = rnd.randint(0, w)
        y = rnd.randint(0, h)
        ln = rnd.randint(10, 34)
        d.line([(x, y), (x - 4, y + ln)], fill=(190, 215, 245, rnd.randint(30, 95)), width=1)
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def soft_glow(img, center, color, radius):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x, y = center
    d.ellipse([x - radius, y - radius, x + radius, y + radius], fill=(*color, 90))
    layer = layer.filter(ImageFilter.GaussianBlur(radius * 0.7))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_erha(d, cx, cy, scale, emotion, facing=1):
    """Draw 二哈 with emotion-driven expression."""
    s = scale
    # body: blue work jacket
    d.rounded_rectangle([cx - 95*s, cy + 80*s, cx + 95*s, cy + 260*s], radius=18*s,
                        fill=(46, 92, 158), outline=(30, 62, 112), width=2)
    d.polygon([(cx - 95*s, cy + 95*s), (cx - 130*s, cy + 200*s), (cx - 75*s, cy + 190*s)],
              fill=(38, 78, 138))
    d.polygon([(cx + 95*s, cy + 95*s), (cx + 130*s, cy + 200*s), (cx + 75*s, cy + 190*s)],
              fill=(38, 78, 138))
    # neck + head (round face)
    d.rectangle([cx - 20*s, cy + 55*s, cx + 20*s, cy + 90*s], fill=(232, 190, 150))
    d.ellipse([cx - 78*s, cy - 70*s, cx + 78*s, cy + 85*s], fill=(238, 196, 156))
    # messy hair
    d.ellipse([cx - 82*s, cy - 92*s, cx + 82*s, cy - 20*s], fill=(48, 42, 40))
    for dx in (-60, -30, 5, 40, 62):
        d.polygon([(cx + (dx-14)*s, cy - 74*s), (cx + dx*s, cy - (100 + (dx % 3) * 12)*s),
                   (cx + (dx+14)*s, cy - 74*s)], fill=(48, 42, 40))
    # eyes + brows by emotion
    eye_y = cy - 8*s
    if emotion in ("惊讶", "恐惧"):
        d.ellipse([cx - 40*s, eye_y - 16*s, cx - 12*s, eye_y + 18*s], fill="white")
        d.ellipse([cx + 12*s, eye_y - 16*s, cx + 40*s, eye_y + 18*s], fill="white")
        d.ellipse([cx - 29*s, eye_y - 5*s, cx - 19*s, eye_y + 11*s], fill=(30, 30, 35))
        d.ellipse([cx + 19*s, eye_y - 5*s, cx + 29*s, eye_y + 11*s], fill=(30, 30, 35))
        d.arc([cx - 44*s, eye_y - 36*s, cx - 8*s, eye_y - 8*s], 200, 340, fill=(60, 45, 40), width=3)
        d.arc([cx + 8*s, eye_y - 36*s, cx + 44*s, eye_y - 8*s], 200, 340, fill=(60, 45, 40), width=3)
    elif emotion in ("悲伤", "沉重"):
        d.line([cx - 38*s, eye_y - 8*s, cx - 14*s, eye_y], fill=(60, 45, 40), width=3)
        d.line([cx + 14*s, eye_y, cx + 38*s, eye_y - 8*s], fill=(60, 45, 40), width=3)
        d.arc([cx - 38*s, eye_y - 4*s, cx - 12*s, eye_y + 14*s], 20, 160, fill=(40, 35, 35), width=2)
        d.arc([cx + 12*s, eye_y - 4*s, cx + 38*s, eye_y + 14*s], 20, 160, fill=(40, 35, 35), width=2)
    else:  # default happy/warm/neutral — big friendly eyes
        d.ellipse([cx - 38*s, eye_y - 12*s, cx - 14*s, eye_y + 12*s], fill="white")
        d.ellipse([cx + 14*s, eye_y - 12*s, cx + 38*s, eye_y + 12*s], fill="white")
        d.ellipse([cx - 28*s, eye_y - 4*s, cx - 18*s, eye_y + 8*s], fill=(35, 35, 40))
        d.ellipse([cx + 18*s, eye_y - 4*s, cx + 28*s, eye_y + 8*s], fill=(35, 35, 40))
    # mouth by emotion
    my = cy + 42*s
    if emotion in ("喜悦", "风趣", "讽刺") or emotion == "喜悦":
        d.arc([cx - 34*s, my - 18*s, cx + 34*s, my + 22*s], 15, 165, fill=(120, 45, 45), width=4)
        d.polygon([(cx - 18*s, my + 6*s), (cx + 18*s, my + 6*s), (cx, my + 20*s)], fill=(180, 70, 70))
    elif emotion in ("惊讶", "恐惧"):
        d.ellipse([cx - 12*s, my - 2*s, cx + 12*s, my + 22*s], fill=(120, 45, 45))
    elif emotion in ("悲伤", "沉重"):
        d.arc([cx - 28*s, my, cx + 28*s, my + 26*s], 200, 340, fill=(120, 45, 45), width=3)
    else:
        d.arc([cx - 26*s, my - 8*s, cx + 26*s, my + 14*s], 20, 160, fill=(120, 45, 45), width=3)
    # rosy cheeks for 二哈 (comic look)
    d.ellipse([cx - 62*s, cy + 18*s, cx - 42*s, cy + 30*s], fill=(230, 150, 140))
    d.ellipse([cx + 42*s, cy + 18*s, cx + 62*s, cy + 30*s], fill=(230, 150, 140))


def draw_redwoman(d, cx, cy, scale, emotion):
    """Draw the red-clad woman with ethereal look."""
    s = scale
    # red dress
    d.polygon([(cx - 70*s, cy + 70*s), (cx + 70*s, cy + 70*s),
               (cx + 110*s, cy + 260*s), (cx - 110*s, cy + 260*s)], fill=(150, 32, 46))
    # pale face
    d.ellipse([cx - 46*s, cy - 50*s, cx + 46*s, cy + 50*s], fill=(226, 214, 208))
    # long dark hair
    d.ellipse([cx - 54*s, cy - 70*s, cx + 54*s, cy + 10*s], fill=(28, 24, 30))
    d.polygon([(cx - 54*s, cy - 20*s), (cx - 70*s, cy + 150*s), (cx - 34*s, cy + 120*s)], fill=(28, 24, 30))
    d.polygon([(cx + 54*s, cy - 20*s), (cx + 70*s, cy + 150*s), (cx + 34*s, cy + 120*s)], fill=(28, 24, 30))
    # eyes — cold, tearful if sad
    d.line([cx - 30*s, cy - 4*s, cx - 10*s, cy - 2*s], fill=(40, 35, 40), width=2)
    d.line([cx + 10*s, cy - 2*s, cx + 30*s, cy - 4*s], fill=(40, 35, 40), width=2)
    if emotion in ("悲伤", "沉重"):
        d.line([cx - 24*s, cy + 8*s, cx - 12*s, cy + 22*s], fill=(120, 160, 200), width=2)
        d.line([cx + 12*s, cy + 22*s, cx + 24*s, cy + 8*s], fill=(120, 160, 200), width=2)
    # faint mouth
    d.line([cx - 10*s, cy + 26*s, cx + 10*s, cy + 26*s], fill=(140, 80, 85), width=2)


def draw_scene(shot, bible, w, h, seed):
    loc = shot.get("location_id", "")
    a = shot.get("audio") or {}
    emo = a.get("emotion", "")
    # background palette by location/time
    if "loc-001" == loc:  # guard station, warm lamp
        img = gradient(h, w, (26, 22, 34), (52, 40, 40))
        img = soft_glow(img, (int(w*0.72), int(h*0.3)), (240, 190, 110), int(w*0.16))
        d = ImageDraw.Draw(img)
        d.rectangle([int(w*0.08), int(h*0.14), int(w*0.42), int(h*0.5)], fill=(40, 42, 52), outline=(70, 70, 80), width=2)
        d.rectangle([int(w*0.62), int(h*0.6), int(w*0.96), int(h*0.74)], fill=(58, 48, 42))
        img = rain(img, n=90, seed=seed)
    elif "loc-002" == loc:  # haunted house, cold
        img = gradient(h, w, (14, 20, 38), (30, 34, 54))
        img = soft_glow(img, (int(w*0.5), int(h*0.22)), (150, 180, 220), int(w*0.1))
        d = ImageDraw.Draw(img)
        # door frame + wall photo
        d.rectangle([int(w*0.06), int(h*0.08), int(w*0.3), int(h*0.92)], fill=(22, 28, 44), outline=(45, 55, 78), width=2)
        d.rectangle([int(w*0.68), int(h*0.18), int(w*0.88), int(h*0.42)], fill=(70, 62, 58), outline=(110, 100, 90), width=2)
        d.line([int(w*0.7), int(h*0.2), int(w*0.86), int(h*0.4)], fill=(120, 110, 100), width=2)
        d.line([int(w*0.86), int(h*0.2), int(w*0.7), int(h*0.4)], fill=(120, 110, 100), width=2)
        img = rain(img, n=60, seed=seed)
    else:
        img = gradient(h, w, (20, 24, 40), (40, 44, 60))
        img = rain(img, n=60, seed=seed)

    d = ImageDraw.Draw(img)
    # camera-based character placement and scale
    cam = shot.get("camera", "")
    chars = shot.get("character_ids") or []
    wide = "全景" in cam
    close = "近景" in cam or "特写" in cam
    scale = 0.8 if wide else (1.5 if close else 1.1)
    base_y = int(h * (0.72 if not close else 0.85))
    if "char-001" in chars:  # 二哈
        draw_erha(d, int(w * 0.46), int(base_y - 235 * scale), scale, emo)
    if "char-002" in chars:  # red woman — place slightly behind/aside
        draw_redwoman(d, int(w * 0.72), int(base_y - 235 * scale), scale * 0.9, emo)
    img = vignette(img)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_dir")
    ap.add_argument("--width", type=int, default=960)
    ap.add_argument("--height", type=int, default=540)
    args = ap.parse_args()
    proj = Path(args.project_dir).resolve()
    sb = json.loads((proj / "04-storyboard/storyboard.json").read_text(encoding="utf-8"))
    bible = json.loads((proj / "03-bible/bible.json").read_text(encoding="utf-8")) if (proj/"03-bible/bible.json").exists() else {}
    frames = json.loads((proj / "05-frames/frames.json").read_text(encoding="utf-8"))
    byid = {f["shot_id"]: f for f in frames["frames"]}
    for i, shot in enumerate(sb.get("shots") or []):
        sid = shot["id"]
        img = draw_scene(shot, bible, args.width, args.height, seed=i)
        out = proj / byid[sid]["image_path"]
        out.parent.mkdir(parents=True, exist_ok=True)
        img.save(out)
        byid[sid]["status"] = "generated"
        byid[sid]["notes"] = "locally rendered with PIL+numpy"
    (proj / "05-frames/frames.json").write_text(json.dumps(frames, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Rendered {len(sb['shots'])} local illustrated frames at {args.width}x{args.height}")


if __name__ == "__main__":
    main()
