#!/usr/bin/env python3
"""Resolve the effective policy for one stage by layering three sources.

Layers (later overrides earlier, deep-merged):
  1. BUILTIN   - code defaults (always present)
  2. PIPELINE  - global policy: <root>/policies/pipeline.json or <project>/policies/pipeline.json
  3. STAGE     - stage policy: <root>/policies/stages/<stage>.json or <project>/policies/stages/<stage>.json

A project's own policies/ dir takes precedence over the root policies/ dir.
Stage policy should contain only the fields to override (diff).

Usage:
    python3 resolve_policy.py <stage> [--project <project_dir>] [--explain]

Stages: novel, script, bible, storyboard, frames, audio, video.
Output: effective policy JSON to stdout; with --explain, a source trace to stderr.
"""
import argparse
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parent.parent.parent.parent  # .../novel-to-manju

BUILTIN = {
    "schema": "policy/v1",
    "version": "1.0.0",
    "creation": {
        "novel": {"chapter_count": 5, "style": "悬疑细腻", "synopsis_required": True},
        "script": {"dialogue_density": "medium", "externalize_thought": True, "max_chars_per_line": 80},
        "bible": {"personality_modulation_strength": "medium", "require_expression_profile": True,
                  "style_keywords_count": 5, "aspect_ratio": "16:9"},
        "storyboard": {"duration_ms": {"min": 2000, "max": 6000, "dialogue_ms_per_char": 230},
                       "camera_style": "电影感", "use_expression_profile": True},
        "frames": {"preserve_prompt_verbatim": True, "prefer_reference_image": False},
        "audio": {"bgm_volume": 0.2, "voice_emotion_modulation": True, "subtitle_required": True},
    },
    "execution": {
        "strictness": {"require_acceptance_between_stages": True, "fail_on_warning": False,
                       "allow_degradation": True},
        "tools": {"image_provider": "", "image_model": "", "tts_provider": "", "video_encoder": "ffmpeg"},
        "degradation": {"missing_image": "placeholder", "missing_audio": "silence"},
    },
}

VALID_STAGES = ["novel", "script", "bible", "storyboard", "frames", "audio", "video"]


def deep_merge(base, override, trace, source, path=""):
    """Recursively merge override into base; record source for each leaf."""
    for k, v in override.items():
        key_path = f"{path}.{k}" if path else k
        if k == "schema" or k == "version":
            base[k] = v
            trace[key_path] = source
        elif isinstance(v, dict) and isinstance(base.get(k), dict):
            deep_merge(base[k], v, trace, source, key_path)
        else:
            base[k] = copy.deepcopy(v)
            trace[key_path] = source
    return base


def load_json(path):
    if path and path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"WARN: invalid JSON in {path}: {e}", file=sys.stderr)
    return None


def main():
    ap = argparse.ArgumentParser(description="Resolve effective policy for a stage")
    ap.add_argument("stage", choices=VALID_STAGES)
    ap.add_argument("--project", help="project dir (its policies/ overrides root)")
    ap.add_argument("--explain", action="store_true", help="print source trace to stderr")
    args = ap.parse_args()

    trace = {}
    effective = copy.deepcopy(BUILTIN)
    # mark builtin sources
    def mark(obj, path=""):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else k
            if isinstance(v, dict):
                mark(v, p)
            else:
                trace[p] = "builtin"
    mark(effective)

    # candidate dirs: root first, then project (project wins)
    dirs = [ROOT / "policies"]
    if args.project:
        dirs.append(Path(args.project).resolve() / "policies")

    for d in dirs:
        pipeline = load_json(d / "pipeline.json")
        if pipeline:
            deep_merge(effective, pipeline, trace, f"pipeline:{d.parent / 'policies'}")
        stage = load_json(d / "stages" / f"{args.stage}.json")
        if stage:
            deep_merge(effective, stage, trace, f"stage:{d.parent / 'policies'}")
        # strip meta keys that are not part of effective policy
    effective.pop("name", None)
    effective.pop("description", None)

    if args.explain:
        print(f"Source trace for stage '{args.stage}':", file=sys.stderr)
        for k in sorted(trace):
            print(f"  {k} = {json.dumps(_get(effective, k), ensure_ascii=False)}  <- {trace[k]}", file=sys.stderr)
    json.dump(effective, sys.stdout, ensure_ascii=False, indent=2)
    print()


def _get(obj, path):
    cur = obj
    for part in path.split("."):
        if not isinstance(cur, dict):
            return None
        cur = cur.get(part)
    return cur


if __name__ == "__main__":
    main()
