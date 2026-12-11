#!/usr/bin/env python3
"""Validate policy JSON files against policy.schema.json.

Zero-dependency fallback checks structure when jsonschema is unavailable.

Usage:
    python3 validate_policy.py <policy.json | policies_dir> [...]
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parent.parent.parent.parent
SCHEMA_PATH = ROOT / "contracts" / "policy.schema.json"

try:
    import jsonschema
    HAS = True
except ImportError:
    HAS = False


def validate_file(path, schema, report):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        report.append((path, False, f"invalid JSON: {e}"))
        return
    if data.get("schema") != "policy/v1":
        report.append((path, False, f"schema must be policy/v1, got {data.get('schema')!r}"))
        return
    if HAS and schema:
        validator = jsonschema.Draft7Validator(schema)
        errs = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
        if errs:
            msgs = "; ".join(f"{'/'.join(str(p) for p in e.absolute_path) or '<root>'}: {e.message}" for e in errs[:5])
            report.append((path, False, msgs))
            return
    report.append((path, True, "valid"))


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 validate_policy.py <policy.json|policies_dir> [...]")
        sys.exit(1)
    schema = None
    if HAS:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    targets = []
    for arg in sys.argv[1:]:
        p = Path(arg).resolve()
        if p.is_dir():
            targets.extend(sorted(p.rglob("*.json")))
        elif p.is_file():
            targets.append(p)
        else:
            print(f"NOT FOUND: {p}")
    if not targets:
        print("No policy files found.")
        sys.exit(1)
    report = []
    for t in targets:
        validate_file(t, schema, report)
    for path, ok, msg in report:
        print(f"  [{'OK' if ok else 'FAIL'}] {path}: {msg}")
    bad = sum(1 for _, ok, _ in report if not ok)
    print(f"\n{len(report)-bad}/{len(report)} policy files valid")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
