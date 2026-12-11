#!/usr/bin/env python3
"""Acceptance checker for a novel-to-manju project.

Zero-dependency. Verifies that the contracts produced by the pipeline are
structurally sound and internally consistent — i.e. "can this project be
handed to the next module / shipped?" It is the developer-friendly way to
judge output quality without domain expertise.

Usage:
    python3 acceptance_check.py <project_dir>
    python3 acceptance_check.py <project_dir> --stages script,bible,storyboard

Exit code 0 = all checks pass; 1 = at least one failure.

Checks performed:
  1. Presence   — expected contract files exist for the stages under test.
  2. Validity   — each file is parseable JSON with schema/version/project_id.
  3. Consistency— cross-contract id references point to real entities:
                    script.scenes -> bible.locations (location_id)
                    script/scene.beats + characters -> bible.characters
                    storyboard.shots -> script.scenes (scene_id)
                    storyboard.shots.beat_ids -> script beats
                    frames.frames -> storyboard.shots (shot_id)
                    audio.tracks  -> storyboard.shots (shot_id)
                    final.shot_timeline -> storyboard.shots (shot_id)
  4. Completeness — required semantic fields are non-empty (e.g. visual_prompt,
                    character ids, durations, dialogue text).
  5. Project id  — all contracts share the same project_id as project.json.
"""
import argparse
import json
import sys
from pathlib import Path

STAGE_FILES = {
    "project": "project.json",
    "novel": "01-novel/novel.json",
    "script": "02-script/script.json",
    "bible": "03-bible/bible.json",
    "storyboard": "04-storyboard/storyboard.json",
    "frames": "05-frames/frames.json",
    "audio": "06-audio/audio.json",
    "final": "07-final/final.json",
}

SCHEMA_OF = {
    "project": "project/v1",
    "novel": "novel/v1",
    "script": "script/v1",
    "bible": "bible/v1",
    "storyboard": "storyboard/v1",
    "frames": "frames/v1",
    "audio": "audio/v1",
    "final": "final/v1",
}


class Report:
    def __init__(self):
        self.passed = []
        self.failed = []
        self.warnings = []

    def ok(self, msg):
        self.passed.append(msg)

    def fail(self, msg):
        self.failed.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)

    def summary(self):
        total = len(self.passed) + len(self.failed)
        return f"{len(self.passed)}/{total} checks passed, {len(self.failed)} failed, {len(self.warnings)} warnings"


def load(proj, stage, report):
    path = proj / STAGE_FILES[stage]
    if not path.exists():
        report.fail(f"[{stage}] missing file: {STAGE_FILES[stage]}")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        report.fail(f"[{stage}] invalid JSON: {e}")
        return None
    report.ok(f"[{stage}] file present and valid JSON")
    # top-level common fields
    for field in ("schema", "version", "project_id"):
        if not data.get(field):
            report.fail(f"[{stage}] missing common field '{field}'")
    if data.get("schema") != SCHEMA_OF[stage]:
        report.fail(f"[{stage}] schema mismatch: got {data.get('schema')!r}, expected {SCHEMA_OF[stage]!r}")
    return data


def ids_of(items, key="id"):
    return {i[key] for i in (items or []) if isinstance(i, dict) and i.get(key)}


def check_presence_and_validity(proj, stages, report):
    data = {}
    for s in stages:
        d = load(proj, s, report)
        if d is not None:
            data[s] = d
    # project_id consistency
    if "project" in data and data["project"].get("project_id"):
        base = data["project"]["project_id"]
        for s, d in data.items():
            if s != "project" and d.get("project_id") and d["project_id"] != base:
                report.fail(f"[{s}] project_id '{d['project_id']}' != project.json '{base}'")
        if len(data) > 1:
            report.ok("[project] all loaded contracts share consistent project_id")
    return data


def check_novel(data, report):
    n = data.get("novel")
    if not n:
        return
    chapters = n.get("chapters") or []
    if not chapters:
        report.fail("[novel] no chapters")
    else:
        report.ok(f"[novel] {len(chapters)} chapter(s)")
        for ch in chapters:
            if not ch.get("paragraphs"):
                report.fail(f"[novel] chapter {ch.get('id')} has no paragraphs")


def check_script(data, report):
    s = data.get("script")
    if not s:
        return set(), set()
    scenes = s.get("scenes") or []
    if not scenes:
        report.fail("[script] no scenes")
        return set(), set()
    report.ok(f"[script] {len(scenes)} scene(s)")
    beat_ids, char_ids = set(), set()
    for sc in scenes:
        for key in ("id", "heading", "location", "time"):
            if not sc.get(key):
                report.fail(f"[script] scene {sc.get('id')} missing '{key}'")
        beats = sc.get("beats") or []
        if not beats:
            report.fail(f"[script] scene {sc.get('id')} has no beats")
        for b in beats:
            if not b.get("id"):
                report.fail("[script] a beat is missing 'id'")
            else:
                beat_ids.add(b["id"])
            if b.get("character_id"):
                char_ids.add(b["character_id"])
            if b.get("type") == "dialogue" and not b.get("text"):
                report.fail(f"[script] dialogue beat {b.get('id')} has no text")
    return beat_ids, char_ids


def check_bible(data, report):
    b = data.get("bible")
    if not b:
        return set(), set()
    chars = b.get("characters") or []
    locs = b.get("locations") or []
    if not chars:
        report.fail("[bible] no characters")
    else:
        report.ok(f"[bible] {len(chars)} character(s), {len(locs)} location(s)")
    for c in chars:
        for key in ("id", "name", "appearance", "personality"):
            if not c.get(key):
                report.fail(f"[bible] character {c.get('id')} missing '{key}'")
    for l in locs:
        if not l.get("id") or not l.get("name"):
            report.fail(f"[bible] a location is missing id/name")
    style = b.get("style") or {}
    if not style.get("keywords"):
        report.warn("[bible] style.keywords empty — image style consistency may suffer")
    return ids_of(chars), ids_of(locs)


def check_cross_script_bible(data, script_chars, bible_chars, bible_locs, report):
    s = data.get("script")
    if not s or not data.get("bible"):
        return
    for sc in s.get("scenes") or []:
        lid = sc.get("location_id")
        if lid and bible_locs and lid not in bible_locs:
            report.fail(f"[script] scene {sc.get('id')} location_id '{lid}' not in bible.locations")
    if bible_chars:
        for cid in script_chars:
            if cid not in bible_chars:
                report.fail(f"[script] character_id '{cid}' not in bible.characters")


def _emotions_by_char(script):
    """Return {character_id: set(emotions)} from dialogue beats."""
    out = {}
    for sc in (script or {}).get("scenes") or []:
        for b in sc.get("beats") or []:
            if b.get("type") == "dialogue" and b.get("character_id") and b.get("emotion"):
                out.setdefault(b["character_id"], set()).add(b["emotion"])
    return out


def check_expression_profile(data, report):
    """Verify personality-driven expression control is wired end to end.

    Checks:
      - every character with dialogue has an expression_profile with the 3 parts
      - expression_map covers all emotions that character uses in dialogue
      - for each dialogue shot, visual_prompt contains a feature phrase from
        that character's expression_map[emotion] (guards against raw emotion words)
    """
    script = data.get("script")
    bible = data.get("bible")
    if not script or not bible:
        return
    chars = {c.get("id"): c for c in (bible.get("characters") or []) if c.get("id")}
    emo_by_char = _emotions_by_char(script)
    if not emo_by_char:
        return

    checked = 0
    for cid, emotions in emo_by_char.items():
        c = chars.get(cid)
        if not c:
            continue  # reported by check_cross_script_bible
        prof = c.get("expression_profile")
        if not prof:
            report.fail(f"[bible] character {cid} ({c.get('name')}) missing expression_profile "
                        f"(personality-driven expression control)")
            continue
        for key in ("baseline", "expression_map", "motion_style"):
            if not prof.get(key):
                report.fail(f"[bible] character {cid} expression_profile missing '{key}'")
        emap = prof.get("expression_map") or {}
        for emo in emotions:
            if emo not in emap or not emap[emo]:
                report.fail(f"[bible] character {cid} expression_map missing emotion '{emo}' "
                            f"(used in script dialogue)")
        checked += 1
    if checked:
        report.ok(f"[bible] {checked} character(s) have expression_profile covering dialogue emotions")

    # Verify storyboard dialogue shots actually use the mapped expression
    sb = data.get("storyboard")
    if not sb:
        return
    profile_checked = 0
    for sh in sb.get("shots") or []:
        a = sh.get("audio") or {}
        speaker = a.get("speaker")
        emo = a.get("emotion")
        if not speaker or not emo:
            continue
        # map speaker name -> character id via bible
        cid = next((k for k, c in chars.items() if c.get("name") == speaker), None)
        if not cid:
            continue
        prof = (chars[cid].get("expression_profile") or {})
        phrase = (prof.get("expression_map") or {}).get(emo, "")
        # use first comma-separated feature phrase as anchor
        import re
        anchor = re.split(r"[,，]", phrase)[0].strip()[:10]
        vp = sh.get("visual_prompt") or ""
        if anchor and anchor not in vp:
            report.fail(f"[storyboard] shot {sh.get('id')} ({speaker}/{emo}) visual_prompt does not use "
                        f"expression_map feature '{anchor}' — personality modulation missing")
        else:
            profile_checked += 1
    if profile_checked:
        report.ok(f"[storyboard] {profile_checked} dialogue shot(s) use character-specific expressions")


def check_storyboard(data, script_beat_ids, report):
    sb = data.get("storyboard")
    if not sb:
        return set()
    shots = sb.get("shots") or []
    if not shots:
        report.fail("[storyboard] no shots")
        return set()
    report.ok(f"[storyboard] {len(shots)} shot(s)")
    scene_ids = ids_of((data.get("script") or {}).get("scenes") or [])
    shot_ids = set()
    for sh in shots:
        sid = sh.get("id")
        if not sid:
            report.fail("[storyboard] a shot is missing 'id'")
        else:
            shot_ids.add(sid)
        if not sh.get("visual_prompt"):
            report.fail(f"[storyboard] shot {sid} missing visual_prompt")
        if not sh.get("duration_ms"):
            report.fail(f"[storyboard] shot {sid} missing duration_ms")
        if scene_ids and sh.get("scene_id") not in scene_ids:
            report.fail(f"[storyboard] shot {sid} scene_id '{sh.get('scene_id')}' not in script.scenes")
        for bid in sh.get("beat_ids") or []:
            if script_beat_ids and bid not in script_beat_ids:
                report.fail(f"[storyboard] shot {sid} beat_id '{bid}' not in script beats")
    return shot_ids


def check_frames(data, shot_ids, report, proj=None):
    f = data.get("frames")
    if not f or not shot_ids:
        return
    frames = f.get("frames") or []
    if not frames:
        report.fail("[frames] no frames")
        return
    report.ok(f"[frames] {len(frames)} frame entry/entries")
    seen = set()
    generated = 0
    for fr in frames:
        sid = fr.get("shot_id")
        if sid not in shot_ids:
            report.fail(f"[frames] shot_id '{sid}' not in storyboard.shots")
        seen.add(sid)
        ip = fr.get("image_path")
        if not ip:
            report.fail(f"[frames] frame {sid} missing image_path")
        st = fr.get("status")
        if st == "generated":
            generated += 1
            if proj and ip:
                fp = proj / ip
                if not fp.exists():
                    report.fail(f"[frames] frame {sid} status=generated but file missing: {ip}")
            elif not proj and ip:
                report.warn(f"[frames] cannot verify file existence for {sid} (no project path)")
    # coverage: every shot must have a frame
    missing = shot_ids - seen
    if missing:
        report.fail(f"[frames] missing frames for shots: {sorted(missing)}")
    elif len(frames) == len(shot_ids):
        report.ok("[frames] covers every storyboard shot (one-to-one)")
    if generated:
        report.ok(f"[frames] {generated} frame(s) marked generated")


def check_audio(data, shot_ids, report, proj=None):
    a = data.get("audio")
    if not a or not shot_ids:
        return
    tracks = a.get("tracks") or []
    if not tracks:
        report.fail("[audio] no tracks")
        return
    report.ok(f"[audio] {len(tracks)} track(s)")
    gen = 0
    for t in tracks:
        tid = t.get("id", "?")
        if not t.get("id") or not t.get("type") or not t.get("file_path"):
            report.fail(f"[audio] a track is missing id/type/file_path")
        sid = t.get("shot_id")
        if sid and sid not in shot_ids:
            report.fail(f"[audio] track {tid} shot_id '{sid}' not in storyboard.shots")
        if t.get("type") == "voice" and not t.get("text"):
            report.fail(f"[audio] voice track {tid} has no text")
        if t.get("status") == "generated":
            gen += 1
            if proj and t.get("file_path") and not (proj / t["file_path"]).exists():
                report.fail(f"[audio] track {tid} status=generated but file missing: {t['file_path']}")

    # Every dialogue shot must have a voice track carrying its emotion
    sb = data.get("storyboard") or {}
    dialogues = {}
    for sh in sb.get("shots") or []:
        au = sh.get("audio") or {}
        if au.get("dialogue"):
            dialogues[sh.get("id")] = au.get("emotion", "")
    voice_by_shot = {t.get("shot_id"): t for t in tracks if t.get("type") == "voice"}
    for sid, emo in dialogues.items():
        vt = voice_by_shot.get(sid)
        if not vt:
            report.fail(f"[audio] dialogue shot {sid} has no voice track")
        elif emo and vt.get("emotion") != emo:
            report.fail(f"[audio] voice track for {sid} emotion '{vt.get('emotion')}' != shot emotion '{emo}'")
    if dialogues:
        covered = sum(1 for sid in dialogues if sid in voice_by_shot)
        report.ok(f"[audio] {covered}/{len(dialogues)} dialogue shot(s) have a voice track")
    if gen:
        report.ok(f"[audio] {gen} track(s) marked generated")


def check_final(data, shot_ids, report):
    fin = data.get("final")
    if not fin or not shot_ids:
        return
    if not fin.get("video_path"):
        report.fail("[final] missing video_path")
    if not fin.get("duration_ms"):
        report.fail("[final] missing duration_ms")
    timeline = fin.get("shot_timeline") or []
    if not timeline:
        report.fail("[final] empty shot_timeline")
    else:
        report.ok(f"[final] {len(timeline)} timeline entry/entries")
    for e in timeline:
        sid = e.get("shot_id")
        if sid not in shot_ids:
            report.fail(f"[final] timeline shot_id '{sid}' not in storyboard.shots")
        if e.get("start_ms") is None or e.get("end_ms") is None:
            report.fail(f"[final] timeline entry {sid} missing start/end")
        elif e["end_ms"] <= e["start_ms"]:
            report.fail(f"[final] timeline entry {sid} end_ms <= start_ms")


def check_final_quality(data, report, proj=None):
    """Quality gate: a finished manju must use real AI frames and real voice.

    Placeholder frames / pending voice tracks are fine for pipeline smoke tests,
    but must never pass as a deliverable final. This guard prevents a degraded
    draft from being reported as a finished comic drama.
    """
    fin = data.get("final")
    if not fin:
        return
    fr = data.get("frames") or {}
    placeholders = [f.get("shot_id") for f in (fr.get("frames") or [])
                    if "placeholder" in (f.get("notes") or "").lower()]
    if placeholders:
        report.fail(f"[final/quality] {len(placeholders)} frame(s) are PLACEHOLDER, not real AI images: "
                    f"{placeholders[:5]} — not a valid deliverable")
    au = data.get("audio") or {}
    pending_voice = [t.get("id") for t in (au.get("tracks") or [])
                     if t.get("type") == "voice" and t.get("status") in (None, "", "pending")]
    if pending_voice:
        report.fail(f"[final/quality] {len(pending_voice)} voice track(s) not synthesized: "
                    f"{pending_voice[:5]} — final must have real voice to be a deliverable")
    if (fin.get("quality") or "").startswith("REJECTED"):
        report.fail("[final/quality] final.json explicitly marked REJECTED")
    if not placeholders and not pending_voice:
        report.ok("[final/quality] real frames and voice present")


def main():
    ap = argparse.ArgumentParser(description="Acceptance checker for a novel-to-manju project")
    ap.add_argument("project_dir", help="Path to the project directory")
    ap.add_argument("--stages", help="Comma-separated stages to check (default: all present)", default="")
    args = ap.parse_args()

    proj = Path(args.project_dir).resolve()
    report = Report()
    if not proj.is_dir():
        print(f"ERROR: not a directory: {proj}")
        sys.exit(1)

    if args.stages:
        stages = [s.strip() for s in args.stages.split(",") if s.strip()]
        unknown = [s for s in stages if s not in STAGE_FILES]
        if unknown:
            print(f"ERROR: unknown stages: {unknown}. Valid: {list(STAGE_FILES)}")
            sys.exit(1)
    else:
        stages = [s for s in STAGE_FILES if (proj / STAGE_FILES[s]).exists()]
    if not stages:
        print(f"ERROR: no contract files found under {proj}")
        sys.exit(1)

    print(f"Acceptance check: {proj}")
    print(f"Stages: {', '.join(stages)}")
    print("-" * 60)

    data = check_presence_and_validity(proj, stages, report)
    check_novel(data, report)
    script_beats, script_chars = check_script(data, report)
    bible_chars, bible_locs = check_bible(data, report)
    check_cross_script_bible(data, script_chars, bible_chars, bible_locs, report)
    check_expression_profile(data, report)
    shot_ids = check_storyboard(data, script_beats, report)
    check_frames(data, shot_ids, report, proj=proj)
    check_audio(data, shot_ids, report, proj=proj)
    check_final(data, shot_ids, report)
    check_final_quality(data, report, proj=proj)

    for msg in report.passed:
        print(f"  PASS  {msg}")
    for msg in report.warnings:
        print(f"  WARN  {msg}")
    for msg in report.failed:
        print(f"  FAIL  {msg}")
    print("-" * 60)
    print(report.summary())
    sys.exit(1 if report.failed else 0)


if __name__ == "__main__":
    main()
