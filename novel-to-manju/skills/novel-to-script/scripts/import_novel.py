#!/usr/bin/env python3
"""Import an external novel (.txt/.md) into a normalized novel.json contract.

Zero dependency. Handles Chinese web novels heuristically:
  - chapter detection (第X章 / 第X节 / 数字. / 章节 标题 / Markdown # headings)
  - paragraph splitting
  - dialogue detection via Chinese/English quotes; assigns speaker heuristically
    from the preceding narration ("XX说/道/问/答") when identifiable

Usage:
    python3 import_novel.py <input.txt|md> <project_dir> \
        [--title "书名"] [--author "作者"] [--genre 都市] [--project-id my-story]

Writes <project_dir>/01-novel/novel.json (creates dirs). Prints a short summary.
The imported novel.json is a starting point: the LLM adapts it into script.json
using the adaptation guide. Speakers left as "" should be filled during adaptation.
"""
import argparse
import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path

TZ = timezone(timedelta(hours=8))

CHAPTER_PATTERNS = [
    r"^\s*第\s*[0-9一二三四五六七八九十百千万零〇]+\s*[章节回卷部篇]\s*[：:、.\s]?\s*(.*)$",
    r"^\s*Chapter\s+\d+\b[：:.\s]?(.*)$",
    r"^\s*\d+[.、]\s*\S{1,40}$",
    r"^\s*#{1,3}\s+(?!#)(.*)$",  # markdown headings
]

SPEAKER_PATTERNS = [
    r"([^\s，。！？、；：\n]{1,12})\s*(?:说道|说|问道|问|答道|答|喊道|喊|低声道|轻声道|冷笑道|笑道|自言自语道)\s*[:：]?\s*[\"“]"
]

OPEN_Q = "“\"「『"
CLOSE_Q = "”\"」』"


def is_chapter(line: str):
    for pat in CHAPTER_PATTERNS:
        m = re.match(pat, line)
        if m:
            return (m.group(1) or "").strip() or line.strip()
    return None


def split_dialogue(text: str):
    """Return list of (type, speaker, text) segments for a paragraph."""
    segments = []
    buf = ""
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in OPEN_Q:
            if buf.strip():
                segments.append(("narration", "", buf.strip()))
                buf = ""
            close = CLOSE_Q[OPEN_Q.index(ch)] if OPEN_Q.index(ch) < len(CLOSE_Q) else ch
            j = text.find(close, i + 1)
            if j == -1:
                j = n - 1
                inner = text[i + 1:]
                i = n
            else:
                inner = text[i + 1:j]
                i = j + 1
            segments.append(("dialogue", "", inner.strip()))
            continue
        buf += ch
        i += 1
    if buf.strip():
        segments.append(("narration", "", buf.strip()))
    return segments


def infer_speaker(prev_narration: str):
    for pat in SPEAKER_PATTERNS:
        m = re.search(pat, prev_narration)
        if m:
            name = m.group(1).strip("的了着，。")
            if 1 <= len(name) <= 12:
                return name
    return ""


def parse(text: str):
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    chapters = []
    cur = None
    para_buf = []

    def flush():
        if cur is None or not para_buf:
            return
        prev = ""
        for para in para_buf:
            para = para.strip()
            if not para:
                continue
            segs = split_dialogue(para)
            for typ, speaker, seg in segs:
                if typ == "dialogue" and not speaker:
                    speaker = infer_speaker(prev)
                    # also look at same paragraph narration before the quote
                    if not speaker:
                        for t, s, x in segs:
                            if t == "narration":
                                speaker = infer_speaker(x)
                                if speaker:
                                    break
                cur["paragraphs"].append(
                    {"type": typ, "text": seg, **({"speaker": speaker} if typ == "dialogue" and speaker else {})}
                )
                prev = seg
        para_buf.clear()

    for line in lines:
        title = is_chapter(line)
        if title:
            flush()
            cur = {"id": f"ch-{len(chapters)+1:03d}", "index": len(chapters) + 1, "title": title, "paragraphs": []}
            chapters.append(cur)
        else:
            if cur is None:
                if line.strip():
                    # preamble before first chapter: treat as synopsis-ish narration in ch-001
                    cur = {"id": "ch-001", "index": 1, "title": "开篇", "paragraphs": []}
                    chapters.append(cur)
            para_buf.append(line)
    flush()
    return chapters


def main():
    ap = argparse.ArgumentParser(description="Import external novel text into novel.json")
    ap.add_argument("input", help="input .txt or .md file")
    ap.add_argument("project_dir", help="target project directory")
    ap.add_argument("--title", default="", help="book title (default: input filename stem)")
    ap.add_argument("--author", default="", help="author")
    ap.add_argument("--genre", default="", help="genre")
    ap.add_argument("--project-id", default="", help="project id (default: derived from filename)")
    args = ap.parse_args()

    src = Path(args.input).resolve()
    if not src.exists():
        raise SystemExit(f"Input not found: {src}")
    proj = Path(args.project_dir).resolve()
    stem = src.stem
    project_id = args.project_id or re.sub(r"[^a-z0-9-]+", "-", stem.lower()).strip("-") or "imported-novel"
    chapters = parse(src.read_text(encoding="utf-8", errors="replace"))

    # collect distinct speakers
    speakers = []
    for ch in chapters:
        for p in ch["paragraphs"]:
            sp = p.get("speaker")
            if sp and sp not in speakers:
                speakers.append(sp)

    now = datetime.now(TZ).isoformat()
    novel = {
        "schema": "novel/v1",
        "version": "1.0.0",
        "project_id": project_id,
        "title": args.title or stem,
        "synopsis": "",
        "metadata": {
            "genre": args.genre,
            "tags": [],
            "author": args.author,
            "source_file": src.name,
        },
        "characters": [
            {"id": f"char-{i+1:03d}", "name": name, "role": "", "description": ""}
            for i, name in enumerate(speakers)
        ],
        "chapters": chapters,
    }

    out_dir = proj / "01-novel"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "novel.json"
    out.write_text(json.dumps(novel, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Imported: {src}")
    print(f"Output:   {out}")
    print(f"Chapters: {len(chapters)}")
    print(f"Speakers detected: {len(speakers)} -> {', '.join(speakers) if speakers else '(none)'}")
    print("Note: speakers are heuristic; adapt step should verify/fill them.")


if __name__ == "__main__":
    main()
