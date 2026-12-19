"""Qwen Cloud text-to-image: paint each storyboard scene."""
from __future__ import annotations

import io
import json
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

from hacksprint import config

IMAGE_MODEL = config.get("QWEN_IMAGE_MODEL") or "qwen-image-2.1-turbo"
API_URL = (config.get("QWEN_IMAGE_URL")
           or "https://dashscope-intl.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation")
SIZES = ("1664*928", "1328*1328")  # 16:9 first, square fallback
OUT_W, OUT_H = 960, 540
TIMEOUT_S = 90


def _post(body: dict) -> dict:
    req = urllib.request.Request(API_URL, data=json.dumps(body).encode(), method="POST", headers={
        "Authorization": f"Bearer {config.need('QWEN_API_KEY')}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
        return json.load(resp)


def _fetch(url: str) -> bytes:
    assert url.startswith("https://"), "unexpected image URL scheme"
    with urllib.request.urlopen(url, timeout=TIMEOUT_S) as resp:
        return resp.read(20_000_000)


def _to_jpeg(raw: bytes) -> bytes:
    """Cover-crop to 16:9 and compress, so it is small enough to ship into the sandbox."""
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    scale = max(OUT_W / img.width, OUT_H / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    left, top = (img.width - OUT_W) // 2, (img.height - OUT_H) // 2
    buf = io.BytesIO()
    img.crop((left, top, left + OUT_W, top + OUT_H)).save(buf, "JPEG", quality=85)
    return buf.getvalue()


def paint(prompt: str) -> bytes:
    """Generate one image for a prompt; returns a 960x540 JPEG."""
    assert prompt.strip(), "image prompt must be non-empty"
    last_error: Exception | None = None
    for size in SIZES:
        body = {"model": IMAGE_MODEL,
                "input": {"messages": [{"role": "user", "content": [{"text": prompt[:800]}]}]},
                "parameters": {"size": size, "prompt_extend": False, "watermark": False}}
        try:
            content = _post(body)["output"]["choices"][0]["message"]["content"]
            url = next(c["image"] for c in content if "image" in c)
            return _to_jpeg(_fetch(url))
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code != 400:  # only retry with another size on a bad-request
                break
    raise RuntimeError(f"Qwen image generation failed: {last_error}")


def paint_all(prompts: list[str]) -> list[bytes | None]:
    """Paint all scenes in parallel; a failed scene becomes None (renderer falls back)."""
    def safe(p: str) -> bytes | None:
        try:
            return paint(p)
        except Exception as exc:  # one bad scene should not kill the video
            print(f"[images] scene failed: {type(exc).__name__}")
            return None
    with ThreadPoolExecutor(max_workers=len(prompts) or 1) as pool:
        return list(pool.map(safe, prompts))
