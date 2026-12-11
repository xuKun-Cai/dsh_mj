#!/usr/bin/env python3
"""Build a frames.json manifest from storyboard.json (one entry per shot).

Zero dependency. The manifest preserves each shot's visual_prompt verbatim as
prompt_used (so appearance + personality-modulated expression + style keywords
are all kept for reproducibility). All entries start with status=pending.

Usage:
    python3 build_frame_manifest.py <project_dir>

Reads  <project_dir>/04-storyboard/storyboard.json
       <project_dir>/03-bible/bible.json (optional, for style_keywords)
Writes <project_dir>/05-frames/frames.json

Idempotent: re-running preserves status/image_path/notes of existing entries
matched by shot_id, and adds/removes entries to match the current storyboard.
"""
import argparse
import json
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="Build frames.json manifest from storyboard")
    ap.add_argument("project_dir", help="project directory")
    args = ap.parse_args()
    proj = Path(args.project_dir).resolve()

    sb_path = proj / "04-storyboard/storyboard.json"
    if not sb_path.exists():
        raise SystemExit(f"storyboard.json not found: {sb_path}")
    sb = json.loads(sb_path.read_text(encoding="utf-8"))

    keywords = []
    bible_path = proj / "03-bible/bible.json"
    if bible_path.exists():
        bible = json.loads(bible_path.read_text(encoding="utf-8"))
        keywords = (bible.get("style") or {}).get("keywords") or []

    out_dir = proj / "05-frames"
    out_path = out_dir / "frames.json"
    existing = {}
    if out_path.exists():
        old = json.loads(out_path.read_text(encoding="utf-8"))
        for fr in old.get("frames") or []:
            if fr.get("shot_id"):
                existing[fr["shot_id"]] = fr

    frames = []
    for sh in sb.get("shots") or []:
        sid = sh.get("id")
        if not sid:
            continue
        prev = existing.get(sid, {})
        frames.append({
            "shot_id": sid,
            "image_path": prev.get("image_path", f"05-frames/{sid}.png"),
            "prompt_used": sh.get("visual_prompt", ""),
            "seed": prev.get("seed", ""),
            "status": prev.get("status", "pending"),
            "notes": prev.get("notes", ""),
        })

    manifest = {
        "schema": "frames/v1",
        "version": "1.0.0",
        "project_id": sb.get("project_id", ""),
        "style_keywords": keywords,
        "frames": frames,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    pending = sum(1 for f in frames if f["status"] == "pending")
    print(f"Built {out_path}")
    print(f"Frames: {len(frames)}  (pending: {pending}, already generated: {len(frames)-pending})")
    print("Each prompt_used is a verbatim copy of the shot's visual_prompt.")


if __name__ == "__main__":
    main()
