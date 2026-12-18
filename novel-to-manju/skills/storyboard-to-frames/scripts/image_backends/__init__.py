"""Pluggable local image backend for the manju pipeline.

One interface for the whole pipeline:
    generate_image(prompt, out_path, options=None) -> dict

The concrete backend (macOS Draw Things CLI / cross-platform ComfyUI) is
selected by config.json. Upstream frame rendering never imports a specific
backend — switching machines only changes config, not the pipeline.

No paid third-party service. Backends run locally.
"""
import json
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent / "config.json"


def load_config():
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return {"backend": "draw_things", "model": "flux_2_klein_4b_q6p.ckpt",
            "width": 1024, "height": 576, "steps": 20}


def generate_image(prompt, out_path, options=None):
    """Generate one image locally. Returns {path, backend, model, elapsed_s}."""
    cfg = load_config()
    opts = {**cfg, **(options or {})}
    backend = opts.get("backend", "draw_things")
    if backend == "draw_things":
        from . import draw_things
        return draw_things.generate(prompt, out_path, opts)
    elif backend == "comfyui":
        from . import comfyui
        return comfyui.generate(prompt, out_path, opts)
    else:
        raise ValueError(f"Unknown image backend: {backend}")
