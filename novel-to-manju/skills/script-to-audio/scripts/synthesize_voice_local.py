#!/usr/bin/env python3
"""Synthesize voice tracks locally with macOS `say` (no API/TTS service needed).

Maps each bible character to a system Chinese voice and each emotion to a
speech rate, then renders every voice track to its file_path. Converts AIFF
to WAV via ffmpeg for broad compatibility.

Usage:
    python3 synthesize_voice_local.py <project_dir>

Requires: macOS `say`, ffmpeg on PATH.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

# system voices (zh_CN available on macOS); pick by character name as a proxy for voice identity
VOICE_BY_NAME = {
    # Use locale-qualified voice names: Eddy has many language variants, and a
    # bare "Eddy" may pick a non-Chinese one that renders Chinese text silent.
    "二哈": "Eddy (中文（中国大陆）)",        # male-ish, lively
    "红衣女人": "Tingting",                    # single zh_CN voice
}
DEFAULT_VOICE = "Tingting"
RATE_BY_EMOTION = {
    "喜悦": 210, "讽刺": 200, "惊讶": 215, "紧张": 200,
    "平静": 175, "冷静": 165, "温柔": 160, "坚定": 180,
    "沉重": 150, "悲伤": 145, "恐惧": 195,
}

def run(cmd):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_dir")
    args = ap.parse_args()
    proj = Path(args.project_dir).resolve()
    bp = proj / "03-bible/bible.json"
    names = {}
    if bp.exists():
        bible = json.loads(bp.read_text(encoding="utf-8"))
        names = {c["id"]: c["name"] for c in bible.get("characters") or []}
    ap_path = proj / "06-audio/audio.json"
    data = json.loads(ap_path.read_text(encoding="utf-8"))
    ok, fail = 0, 0
    for t in data.get("tracks") or []:
        if t.get("type") != "voice" or not t.get("text"):
            continue
        name = names.get(t.get("character_id"), "") or ("旁白" if not t.get("character_id") else "")
        voice = VOICE_BY_NAME.get(name, DEFAULT_VOICE)
        rate = RATE_BY_EMOTION.get(t.get("emotion", ""), 180)
        if name == "旁白":
            voice, rate = "Tingting", 165
        out = proj / t["file_path"]
        out.parent.mkdir(parents=True, exist_ok=True)
        aiff = out.with_suffix(".aiff")
        r1 = run(["say", "-v", voice, "-r", str(rate), "-o", str(aiff), t["text"]])
        if r1.returncode != 0:
            print(f"FAIL say {t['id']}: {r1.stdout.strip()[:120]}")
            fail += 1
            continue
        # Guard against silent output: a non-Chinese voice can produce a valid
        # but near-zero-length AIFF for Chinese text. Fall back to Tingting.
        probe = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=nw=1:nk=1", str(aiff)])
        try:
            dur = float(probe.stdout.strip())
        except ValueError:
            dur = 0.0
        if dur < 0.1:
            fallback = "Tingting"
            print(f"WARN {t['id']}: voice '{voice}' produced {dur:.3f}s; retrying with {fallback}")
            r1 = run(["say", "-v", fallback, "-r", str(rate), "-o", str(aiff), t["text"]])
            if r1.returncode != 0:
                fail += 1
                continue
        r2 = run(["ffmpeg", "-y", "-i", str(aiff), "-ar", "44100", str(out)])
        aiff.unlink(missing_ok=True)
        if r2.returncode != 0 or not out.exists():
            print(f"FAIL convert {t['id']}: {r2.stdout.strip()[:120]}")
            fail += 1
            continue
        t["status"] = "generated"
        ok += 1
    ap_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Synthesized {ok} voice track(s), {fail} failed")
    if fail:
        sys.exit(1)

if __name__ == "__main__":
    main()
