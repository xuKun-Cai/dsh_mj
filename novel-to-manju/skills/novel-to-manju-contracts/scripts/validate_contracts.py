#!/usr/bin/env python3
"""Validate novel-to-manju contract JSON files against their JSON Schema.

Usage:
    python3 validate_contracts.py <contract.json> [<contract2.json> ...]

If jsonschema is not installed, falls back to checking the common fields
(schema / version / project_id) and prints an install hint.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
SKILL_DIR = HERE.parent.parent
WORKSPACE = SKILL_DIR.parent.parent  # .../novel-to-manju
CONTRACTS_DIR = WORKSPACE / "contracts"

SCHEMA_MAP = {
    "project": "project.schema.json",
    "novel": "novel.schema.json",
    "script": "script.schema.json",
    "bible": "bible.schema.json",
    "storyboard": "storyboard.schema.json",
    "frames": "frames.schema.json",
    "audio": "audio.schema.json",
    "final": "final.schema.json",
}

try:
    import jsonschema
    HAS_JSONSCHEMA = True
except ImportError:
    HAS_JSONSCHEMA = False


def validate_file(path: Path) -> bool:
    data = json.loads(path.read_text(encoding="utf-8"))
    schema_id = data.get("schema", "")
    kind = schema_id.split("/")[0] if "/" in schema_id else ""

    # Common-field fallback checks
    ok = True
    for field in ("schema", "version", "project_id"):
        if not data.get(field):
            print(f"  [FAIL] missing common field: {field}")
            ok = False

    if not HAS_JSONSCHEMA:
        print("  [WARN] jsonschema not installed; only common fields checked.")
        print("         install: python3 -m pip install jsonschema")
        if kind and kind not in SCHEMA_MAP:
            print(f"  [FAIL] unknown schema kind: {kind}")
            ok = False
        return ok

    schema_file = SCHEMA_MAP.get(kind)
    if not schema_file:
        print(f"  [FAIL] unknown schema kind: {schema_id}")
        return False

    schema = json.loads((CONTRACTS_DIR / schema_file).read_text(encoding="utf-8"))
    validator = jsonschema.Draft7Validator(schema)
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
    if errors:
        for e in errors:
            loc = "/".join(str(p) for p in e.absolute_path) or "<root>"
            print(f"  [FAIL] {loc}: {e.message}")
        return False
    print(f"  [OK] {path.name} conforms to {schema_id}")
    return True


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 validate_contracts.py <contract.json> [...]")
        sys.exit(1)
    all_ok = True
    for arg in sys.argv[1:]:
        path = Path(arg)
        print(f"Validating {path}:")
        if not path.exists():
            print(f"  [FAIL] file not found: {path}")
            all_ok = False
            continue
        try:
            if not validate_file(path):
                all_ok = False
        except json.JSONDecodeError as e:
            print(f"  [FAIL] invalid JSON: {e}")
            all_ok = False
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
