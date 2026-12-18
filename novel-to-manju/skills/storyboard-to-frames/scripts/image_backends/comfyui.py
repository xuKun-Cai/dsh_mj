"""Cross-platform backend: local ComfyUI / Automatic1111-compatible HTTP API.

Works on Windows and macOS. Requires a locally running ComfyUI/A1111 server
(default http://127.0.0.1:7860). No paid service.

Usage: set config.json backend="comfyui", comfyui_url="http://127.0.0.1:7860"
"""
import json
import time
import urllib.request
from pathlib import Path


def generate(prompt, out_path, opts):
    url = opts.get("comfyui_url", "http://127.0.0.1:7860").rstrip("/")
    out = Path(out_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    # Automatic1111-compatible txt2img endpoint
    payload = json.dumps({
        "prompt": prompt,
        "negative_prompt": opts.get("negative_prompt", "blurry, low quality, watermark, text artifacts"),
        "width": opts.get("width", 1024),
        "height": opts.get("height", 576),
        "steps": opts.get("steps", 20),
        "cfg_scale": opts.get("cfg_scale", 7.5),
        "sampler_name": opts.get("sampler", "DPM++ 2M Karras"),
        "save_images": False,
    }).encode("utf-8")
    req = urllib.request.Request(
        url + "/sdapi/v1/txt2img", data=payload,
        headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        raise RuntimeError(f"ComfyUI request failed ({e}). Is the local server running at {url}?")
    import base64
    images = data.get("images") or []
    if not images:
        raise RuntimeError("ComfyUI returned no images")
    raw = images[0]
    if "," in raw and raw.strip().startswith("data:"):
        raw = raw.split(",", 1)[1]
    out.write_bytes(base64.b64decode(raw))
    return {"path": str(out), "backend": "comfyui",
            "model": opts.get("model", "local"), "elapsed_s": round(time.time() - t0, 1)}
