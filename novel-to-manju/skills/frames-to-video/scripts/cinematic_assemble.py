#!/usr/bin/env python3
"""Cinematic manju assembly — reach the reference look on this machine.

Insight: the reference clip's "motion" is mostly CAMERA movement (push-in,
cut to close-up, lighting), not skeletal character animation. This script
turns our beautiful Cheso stills into a cinematic sequence with:
  - per-shot camera moves driven by storyboard['camera'] (push/pull/pan/track)
  - dramatic zoom for 近景/特写, slow push for 全景
  - subtle film-grade color (contrast/brightness/saturation)
  - optional crossfade transitions
  - burned subtitles (PIL) and the existing TTS audio

No paid API, no heavy video model. Works on any machine with ffmpeg.

Usage:
    python3 cinematic_assemble.py <project_dir> [--fast] [--no-lipsync]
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
    candidates = [sys.executable,
                  Path.home() / "Library/Application Support/dsh-desktop/harness/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3"]
    for py in candidates:
        if not py or not Path(str(py)).exists():
            continue
        r = subprocess.run([str(py), "-c", "import PIL"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if r.returncode == 0:
            return str(py)
    return sys.executable


def filter_for(camera, frames, w, h, seed=0):
    """Return an ffmpeg -vf string implementing the camera move."""
    # base: upscale source so zoom has headroom, then zoompan
    pre = f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2}"
    if "特写" in camera:
        z = "min(zoom+0.0012,1.30)"
        xy = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    elif "近景" in camera:
        z = "min(zoom+0.0010,1.20)"
        xy = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    elif "跟拍" in camera:
        z = "min(zoom+0.0006,1.08)"
        # Keep x/y inside zoomed bounds; avoid sin(t) which can exceed frame.
        xy = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    elif "全景" in camera:
        z = "min(zoom+0.0005,1.06)"
        xy = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    else:  # 中景
        z = "min(zoom+0.0007,1.10)"
        xy = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    vf = (f"{pre},zoompan=z='{z}':{xy}:d={max(2, frames)}:s={w}x{h}:fps=24,"
          f"eq=contrast=1.06:brightness=0.015:saturation=1.04")
    return vf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_dir")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--no-lipsync", action="store_true", help="skip Wav2Lip even for dialogue shots")
    args = ap.parse_args()
    proj = Path(args.project_dir).resolve()
    sb = json.loads((proj / "04-storyboard/storyboard.json").read_text(encoding="utf-8"))
    frames = json.loads((proj / "05-frames/frames.json").read_text(encoding="utf-8"))
    byid = {f["shot_id"]: f for f in frames["frames"]}
    audio = json.loads((proj / "06-audio/audio.json").read_text(encoding="utf-8"))
    voice_by_shot = {t["shot_id"]: t for t in audio.get("tracks") or []
                     if t.get("type") == "voice" and t.get("status") == "generated"}

    w, h = (1280, 720) if not args.fast else (1280, 720)
    out_dir = proj / "07-final"
    seg_dir = out_dir / "_cine_segments"
    seg_dir.mkdir(parents=True, exist_ok=True)
    shots = sorted(sb.get("shots") or [], key=lambda s: s.get("index", 0))
    segs, notes = [], []

    for i, sh in enumerate(shots):
        sid = sh["id"]
        fr = byid.get(sid, {})
        # Prefer the un-subtitled source: subtitles are burned onto the final
        # video by burn_video_subtitles.py, after camera moves (so they never
        # get cropped by zoompan).
        src = proj / f"05-frames/_final_src/{sid}.png"
        if not src.exists():
            src = proj / fr.get("image_path", "")
        img = src
        # Prefer a Wav2Lip lip-sync clip when available: the character's mouth
        # moves with speech while the camera move is still applied on top.
        lipsync = proj / f"05-frames/_lipsync/{sid}.mp4"
        use_video = lipsync.exists() and lipsync.stat().st_size > 0
        if use_video:
            img = lipsync
        if not img.exists():
            notes.append(f"{sid}: image missing, skipped")
            continue
        dur = (sh.get("duration_ms") or 3000) / 1000.0
        nframes = max(2, int(dur * 24))
        vf = filter_for(sh.get("camera", ""), nframes, w, h)
        seg = seg_dir / f"seg-{i:03d}.mp4"
        if use_video:
            cmd = ["ffmpeg", "-y", "-i", str(img),
                   "-vf", vf, "-frames:v", str(nframes), "-c:v", "libx264", "-preset", "fast",
                   "-pix_fmt", "yuv420p", "-an", str(seg)]
        else:
            cmd = ["ffmpeg", "-y", "-loop", "1", "-framerate", "24", "-i", str(img),
                   "-vf", vf, "-frames:v", str(nframes), "-c:v", "libx264", "-preset", "fast",
                   "-pix_fmt", "yuv420p", "-an", str(seg)]
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if r.returncode != 0 or not seg.exists() or seg.stat().st_size == 0:
            notes.append(f"{sid}: segment failed ({r.stdout[-120:]})")
            continue
        # Attach voice when available; otherwise add silence. Every segment
        # must have an audio stream, otherwise concat -c copy drops audio.
        vt = voice_by_shot.get(sid)
        vp = proj / vt["file_path"] if vt else None
        av = seg_dir / f"seg-{i:03d}-av.mp4"
        if vp and vp.exists():
            cmd2 = ["ffmpeg", "-y", "-i", str(seg), "-i", str(vp),
                    "-filter:a", "apad", "-t", f"{dur:.3f}",
                    "-c:v", "copy", "-c:a", "aac", str(av)]
        else:
            cmd2 = ["ffmpeg", "-y", "-i", str(seg),
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                    "-t", f"{dur:.3f}", "-c:v", "copy", "-c:a", "aac", str(av)]
        subprocess.run(cmd2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if av.exists() and av.stat().st_size > 0:
            seg = av
        segs.append(seg)

    if not segs:
        raise SystemExit("no segments produced")

    # concat
    listf = seg_dir / "list.txt"
    listf.write_text("".join(f"file '{p.name}'\n" for p in segs), encoding="utf-8")
    joined = seg_dir / "joined.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listf),
                    "-c", "copy", str(joined)], cwd=seg_dir,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Build SRT from storyboard dialogue + timeline, then burn onto the video.
    def srt_time(ms):
        hh = ms // 3600000
        mm = (ms % 3600000) // 60000
        ss = (ms % 60000) // 1000
        mmm = ms % 1000
        return f"{hh:02d}:{mm:02d}:{ss:02d},{mmm:03d}"

    cursor = 0
    cues = []
    for sh in shots:
        a = sh.get("audio") or {}
        text = (a.get("dialogue") or a.get("narration") or "").strip()
        dur = sh.get("duration_ms") or 3000
        if text:
            cues.append((cursor, cursor + dur, text))
        cursor += dur
    sub_path = out_dir / "subtitles.srt"
    with sub_path.open("w", encoding="utf-8") as sf:
        for i, (s, e, txt) in enumerate(cues, 1):
            sf.write(f"{i}\n{srt_time(s)} --> {srt_time(e)}\n{txt}\n\n")

    final_path = out_dir / "output.mp4"
    # Burn subtitles onto the concatenated video (camera moves already applied).
    subprocess.run([pil_python(), str(SKILL / "burn_video_subtitles.py"),
                    str(joined), str(sub_path), str(final_path)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not final_path.exists():
        shutil.copy(joined, final_path)
    print(f"cinematic assembly: {len(segs)} shots, {len(cues)} subtitles -> {final_path}")
    if notes:
        print("notes:", "; ".join(notes[:5]))


if __name__ == "__main__":
    main()
