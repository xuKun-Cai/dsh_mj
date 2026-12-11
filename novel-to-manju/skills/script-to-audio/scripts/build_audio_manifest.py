#!/usr/bin/env python3
"""Build an audio.json manifest from storyboard.json + bible.json.

Zero dependency. Creates:
  - one voice track per dialogue shot (text=speaker's line, emotion carried over,
    notes carries the 'voice + emotion modulation' TTS instruction)
  - one voice track per narration shot
  - one sfx track per distinct sfx label declared in shots
  - one global bgm track

All tracks start status=pending. Idempotent: preserves status/file_path of
existing tracks matched by id.

Usage:
    python3 build_audio_manifest.py <project_dir>
"""
import argparse
import json
from pathlib import Path

# 情绪→声音调制参考（写入 notes 供 TTS 使用）
EMOTION_HINT = {
    "喜悦": "语速轻快、音调上扬、带笑意",
    "愤怒": "音量提高、咬字加重、语速快（内敛角色则压低音量）",
    "悲伤": "语速放慢、气息弱、句尾下沉",
    "沉重": "语速慢、停顿多、音量低",
    "紧张": "语速略快、气息浅、句尾微上扬",
    "坚定": "语速稳、咬字清晰、音量平稳有力",
    "冷静": "语速平稳、音调低、几乎无起伏",
    "平静": "语速自然、语调平稳",
    "惊讶": "句尾上扬、短促",
    "温柔": "语速放缓、音量柔和",
    "讽刺": "语调略带起伏、尾音微拖",
    "恐惧": "气息不稳、语速略快、声音发紧",
}

GENRE_BGM = {
    "都市悬疑": "低沉悬疑氛围，缓慢节奏，冷色调",
    "玄幻": "恢弘奇幻，弦乐与鼓点",
    "轻松日常": "轻快温暖，钢琴",
    "喜剧": "俏皮跳跃",
}


def main():
    ap = argparse.ArgumentParser(description="Build audio.json manifest from storyboard + bible")
    ap.add_argument("project_dir", help="project directory")
    args = ap.parse_args()
    proj = Path(args.project_dir).resolve()

    sb_path = proj / "04-storyboard/storyboard.json"
    if not sb_path.exists():
        raise SystemExit(f"storyboard.json not found: {sb_path}")
    sb = json.loads(sb_path.read_text(encoding="utf-8"))

    bible = {}
    bible_path = proj / "03-bible/bible.json"
    if bible_path.exists():
        bible = json.loads(bible_path.read_text(encoding="utf-8"))
    voices = {c["name"]: c.get("voice", "") for c in bible.get("characters") or [] if c.get("name")}
    baselines = {c["name"]: (c.get("expression_profile") or {}).get("baseline", "")
                 for c in bible.get("characters") or [] if c.get("name")}
    char_id_by_name = {c["name"]: c["id"] for c in bible.get("characters") or [] if c.get("name")}
    genre = ""
    # try project.json for genre
    pj = proj / "project.json"
    if pj.exists():
        genre = json.loads(pj.read_text(encoding="utf-8")).get("genre", "")

    out_dir = proj / "06-audio"
    out_path = out_dir / "audio.json"
    existing = {}
    if out_path.exists():
        old = json.loads(out_path.read_text(encoding="utf-8"))
        for t in old.get("tracks") or []:
            if t.get("id"):
                existing[t["id"]] = t

    tracks = []
    n = 0
    sfx_seen = set()

    def mk(tid, **kw):
        prev = existing.get(tid, {})
        track = {
            "id": tid,
            "type": kw["type"],
            "shot_id": kw.get("shot_id", ""),
            "character_id": kw.get("character_id", ""),
            "text": kw.get("text", ""),
            "emotion": kw.get("emotion", ""),
            "file_path": prev.get("file_path", f"06-audio/{tid}.mp3"),
            "duration_ms": prev.get("duration_ms", 0),
            "status": prev.get("status", "pending"),
            "notes": kw.get("notes", ""),
        }
        tracks.append(track)

    for sh in sb.get("shots") or []:
        sid = sh.get("id", "")
        a = sh.get("audio") or {}
        # dialogue -> voice track
        if a.get("dialogue"):
            n += 1
            speaker = a.get("speaker", "")
            emo = a.get("emotion", "")
            voice = voices.get(speaker, "")
            baseline = baselines.get(speaker, "")
            hint = EMOTION_HINT.get(emo, "按情绪自然表达")
            notes = f"声线：{voice or '默认'}；基调：{baseline or '自然'}；情绪「{emo}」→ {hint}"
            mk(f"aud-{n:03d}", type="voice", shot_id=sid,
               character_id=char_id_by_name.get(speaker, ""),
               text=a["dialogue"], emotion=emo, notes=notes)
        # narration -> voice track
        if a.get("narration"):
            n += 1
            mk(f"aud-{n:03d}", type="voice", shot_id=sid,
               text=a["narration"], emotion="", notes="旁白：中性叙述声线")
        # sfx -> one per label
        for label in a.get("sfx") or []:
            if label in sfx_seen:
                continue
            sfx_seen.add(label)
            n += 1
            mk(f"aud-{n:03d}", type="sfx", shot_id=sid, text=label,
               notes=f"环境音：{label}")

    # global bgm
    n += 1
    bgm_desc = GENRE_BGM.get(genre, "氛围背景乐")
    mk(f"aud-{n:03d}", type="bgm", shot_id="", text=bgm_desc, notes=f"BGM：{bgm_desc}")

    manifest = {
        "schema": "audio/v1",
        "version": "1.0.0",
        "project_id": sb.get("project_id", ""),
        "tracks": tracks,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    counts = {}
    for t in tracks:
        counts[t["type"]] = counts.get(t["type"], 0) + 1
    print(f"Built {out_path}")
    print(f"Tracks: {len(tracks)}  " + "  ".join(f"{k}={v}" for k, v in counts.items()))
    print("All status=pending; notes carry voice+emotion TTS instructions.")


if __name__ == "__main__":
    main()
