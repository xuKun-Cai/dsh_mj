#!/usr/bin/env python3
"""Assemble a manju video from frames + audio using ffmpeg.

Produces 07-final/final.json, subtitles.srt and (when ffmpeg & images allow)
output.mp4. Timeline is derived strictly from storyboard shot durations.

Degradation policy:
  - missing image  -> solid-color placeholder frame (recorded in notes)
  - missing audio -> silent segment (recorded in notes)
  - no ffmpeg or --no-video -> manifest + srt only, no mp4

Usage:
    python3 assemble_video.py <project_dir> [--fast] [--no-video]
      --fast      low-res (640x360, ultrafast) for quick pipeline verification
      --no-video  skip ffmpeg; emit manifest + srt only
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

FFMPEG = shutil.which("ffmpeg")


def ms_to_srt_time(ms):
    h = ms // 3600000
    m = (ms % 3600000) // 60000
    s = (ms % 60000) // 1000
    milli = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{milli:03d}"


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return r.returncode == 0, r.stdout.strip()


def main():
    ap = argparse.ArgumentParser(description="Assemble manju video with ffmpeg")
    ap.add_argument("project_dir")
    ap.add_argument("--fast", action="store_true", help="low-res quick verification")
    ap.add_argument("--no-video", action="store_true", help="manifest + srt only")
    args = ap.parse_args()
    proj = Path(args.project_dir).resolve()

    sb_path = proj / "04-storyboard/storyboard.json"
    if not sb_path.exists():
        raise SystemExit(f"storyboard.json not found: {sb_path}")
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    frames_path = proj / "05-frames/frames.json"
    frames = {}
    if frames_path.exists():
        frames = {f.get("shot_id"): f for f in json.loads(frames_path.read_text()).get("frames") or []}
    audio_path = proj / "06-audio/audio.json"
    tracks = []
    if audio_path.exists():
        tracks = json.loads(audio_path.read_text()).get("tracks") or []
    bible = {}
    bp = proj / "03-bible/bible.json"
    if bp.exists():
        bible = json.loads(bp.read_text())
    ar = (bible.get("style") or {}).get("aspect_ratio", "16:9")
    W, H = (1280, 720) if args.fast else (1920, 1080)
    if ar == "9:16":
        W, H = (720, 1280) if args.fast else (1080, 1920)

    shots = sorted(sb.get("shots") or [], key=lambda s: s.get("index", 0))
    notes = []

    # ---- timeline ----
    timeline = []
    cur = 0
    for sh in shots:
        dur = int(sh.get("duration_ms") or 3000)
        timeline.append({"shot_id": sh.get("id"), "start_ms": cur, "end_ms": cur + dur})
        cur += dur
    total = cur

    # ---- subtitles ----
    srt_lines = []
    voice_by_shot = {}
    for t in tracks:
        if t.get("type") == "voice" and t.get("shot_id"):
            voice_by_shot[t["shot_id"]] = t
    sub_index = 0
    for sh, tl in zip(shots, timeline):
        a = sh.get("audio") or {}
        text = a.get("dialogue") or a.get("narration") or ""
        if text:
            sub_index += 1
            srt_lines.append(
                f"{sub_index}\n{ms_to_srt_time(tl['start_ms'])} --> {ms_to_srt_time(tl['end_ms'])}\n{text}\n"
            )
    out_dir = proj / "07-final"
    out_dir.mkdir(parents=True, exist_ok=True)
    srt_path = out_dir / "subtitles.srt"
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

    video_path = out_dir / "output.mp4"
    made_video = False

    if not args.no_video and FFMPEG:
        # ---- per-shot segments ----
        seg_files = []
        tmp_dir = out_dir / "_segments"
        tmp_dir.mkdir(exist_ok=True)
        fps = 24
        for i, (sh, tl) in enumerate(zip(shots, timeline)):
            sid = sh.get("id", f"shot-{i+1}")
            dur_s = (tl["end_ms"] - tl["start_ms"]) / 1000.0
            nframes = max(1, int(dur_s * fps))
            seg = tmp_dir / f"seg-{i:03d}.mp4"
            # image (or placeholder)
            fr = frames.get(sid, {})
            ip = proj / fr.get("image_path", "") if fr.get("image_path") else None
            if ip and ip.exists():
                vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                      f"zoompan=z='min(zoom+0.0006,1.06)':x='iw/2-(iw/zoom/2)':"
                      f"y='ih/2-(ih/zoom/2)':d={nframes}:s={W}x{H}:fps={fps}")
                cmd = [FFMPEG, "-y", "-loop", "1", "-framerate", str(fps), "-i", str(ip),
                       "-vf", vf, "-t", f"{dur_s:.3f}", "-c:v", "libx264",
                       "-preset", "ultrafast" if args.fast else "medium",
                       "-pix_fmt", "yuv420p", str(seg)]
            else:
                notes.append(f"{sid}: image missing, used solid-color placeholder")
                cmd = [FFMPEG, "-y", "-f", "lavfi", "-i", f"color=c=0x1F3550:s={W}x{H}:r={fps}:d={dur_s:.3f}",
                       "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(seg)]
            ok, log = run(cmd)
            if not ok:
                notes.append(f"{sid}: segment encode failed ({log[:120]})")
                continue
            # add voice if present
            vt = voice_by_shot.get(sid)
            if vt and vt.get("file_path"):
                apath = proj / vt["file_path"]
                if apath.exists():
                    av = tmp_dir / f"seg-{i:03d}-av.mp4"
                    ok2, log2 = run([FFMPEG, "-y", "-i", str(seg), "-i", str(apath),
                                     "-filter:a", "apad", "-t", f"{dur_s:.3f}",
                                     "-c:v", "copy", "-c:a", "aac", str(av)], cwd=proj)
                    if ok2:
                        seg = av
                    else:
                        notes.append(f"{sid}: voice mix failed ({log2[:100]})")
                else:
                    notes.append(f"{sid}: voice file missing, silent")
            seg_files.append(seg)

        if seg_files:
            # concat
            list_file = tmp_dir / "list.txt"
            list_file.write_text("".join(f"file '{p.name}'\n" for p in seg_files), encoding="utf-8")
            joined = tmp_dir / "joined.mp4"
            ok, log = run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
                           "-c", "copy", str(joined)], cwd=tmp_dir)
            if ok:
                # If frames were pre-subtitled with burn_subtitles_local.py, the
                # text is already in the picture — do NOT run the ffmpeg
                # subtitles filter (many builds lack libass) and never double it.
                pre_burned = bool(frames) and all(
                    "_subtitled/" in (f.get("image_path") or "") for f in frames.values()
                )
                if pre_burned:
                    shutil.copy(joined, video_path)
                    made_video = True
                else:
                    ok2, log2 = run([FFMPEG, "-y", "-i", str(joined),
                                     "-vf", f"subtitles={srt_path.name}",
                                     "-c:v", "libx264", "-preset", "ultrafast" if args.fast else "medium",
                                     "-c:a", "aac", str(video_path)], cwd=out_dir)
                    if ok2:
                        made_video = True
                    else:
                        notes.append(f"subtitle burn-in failed ({log2[:120]}); keeping joined without subtitles")
                        shutil.copy(joined, video_path)
                        made_video = True
            else:
                notes.append(f"concat failed ({log[:120]})")

    if not made_video:
        notes.append("mp4 not produced (ffmpeg missing, --no-video, or encode failure); "
                     "manifest+srt still valid")

    final = {
        "schema": "final/v1",
        "version": "1.0.0",
        "project_id": sb.get("project_id", ""),
        "video_path": "07-final/output.mp4" if made_video else "",
        "resolution": f"{W}x{H}",
        "fps": 24,
        "duration_ms": total,
        "subtitle_file": "07-final/subtitles.srt",
        "shot_timeline": timeline,
        "notes": " | ".join(notes) if notes else "",
    }
    (out_dir / "final.json").write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {out_dir/'final.json'}")
    print(f"Shots: {len(shots)}  Duration: {total}ms  Subtitles: {len(srt_lines)}")
    print(f"Video: {video_path if made_video else 'NOT produced (see notes)'}")
    if notes:
        print(f"Notes: {len(notes)} degradation item(s)")


if __name__ == "__main__":
    main()
