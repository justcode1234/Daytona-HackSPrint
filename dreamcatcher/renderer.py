"""Fixed (non-AI) renderer that runs INSIDE a Daytona sandbox and writes an MP4."""
from __future__ import annotations

import base64
import json

from hacksprint import sandbox

OUT_PATH = "/tmp/dream.mp4"
B64_START, B64_END = "<<<MP4>>>", "<<<END>>>"

RENDER_SCRIPT = r'''
import base64, importlib, json, site, subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-script-location",
                "numpy", "pillow", "imageio", "imageio-ffmpeg"], check=True)
site.addsitedir(site.getusersitepackages()); importlib.invalidate_caches()
import numpy as np, imageio.v2 as imageio
from PIL import Image, ImageDraw, ImageFont

SB = json.loads(base64.b64decode("__STORYBOARD__").decode())
W, H, FPS, SEC = 512, 288, 12, 2.5
OUT = "__OUT__"
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
xx /= W; yy /= H
rng = np.random.default_rng(7)
stars = rng.random((90, 3))

def hex_rgb(h):
    h = h.lstrip("#"); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], np.float32)

try:
    font = ImageFont.load_default(size=24); small = ImageFont.load_default(size=14)
except TypeError:
    font = small = ImageFont.load_default()

def field(motion, t):
    if motion == "swirl":
        a = np.arctan2(yy - .5, xx - .5); r = np.hypot(xx - .5, yy - .5)
        return np.sin(6 * r * 3.14 - t * 2 + a * 3) * .5 + .5
    if motion == "pulse":
        r = np.hypot(xx - .5, yy - .5)
        return np.sin(r * 18 - t * 4) * .5 + .5
    if motion == "rain":
        return np.sin(yy * 14 + t * 5 + np.sin(xx * 9) * 2) * .5 + .5
    return (np.sin(xx * 5 + t) + np.cos(yy * 4 - t * .8) + 2) / 4

def frame(scene, t, alpha):
    c = [hex_rgb(h) for h in scene["colors"]]
    f = field(scene["motion"], t)[..., None]
    img = np.where(f < .5, c[0] + (c[1] - c[0]) * (f * 2), c[1] + (c[2] - c[1]) * (f * 2 - 1))
    vign = 1 - .55 * (np.hypot(xx - .5, yy - .5)[..., None] * 1.6) ** 2
    img = np.clip(img * vign, 0, 255).astype(np.uint8)
    pil = Image.fromarray(img); d = ImageDraw.Draw(pil)
    for sx, sy, ss in stars:
        tw = .5 + .5 * np.sin(t * 3 + ss * 20)
        x, y = sx * W, (sy * H + t * 6 * ss) % H; r = 1 + ss * 1.5
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(255 * tw)))
    cap = scene["caption"]; tw_ = d.textlength(cap, font=font)
    a = int(255 * alpha)
    d.text(((W - tw_) / 2 + 1, H * .78 + 1), cap, font=font, fill=(0, 0, 0))
    d.text(((W - tw_) / 2, H * .78), cap, font=font, fill=(255, 255, 255) if a > 128 else (200, 200, 220))
    d.text((12, 10), SB["title"], font=small, fill=(255, 255, 255))
    return np.asarray(pil)

frames, per = [], int(FPS * SEC)
for i, scene in enumerate(SB["scenes"]):
    for k in range(per):
        t = (i * per + k) / FPS
        alpha = min(1, k / 6, (per - k) / 6)
        fr = frame(scene, t, alpha).astype(np.float32)
        frames.append((fr * (0.25 + 0.75 * alpha)).astype(np.uint8))
w = imageio.get_writer(OUT, fps=FPS, codec="libx264", quality=6, pixelformat="yuv420p")
for fr in frames: w.append_data(fr)
w.close()
data = open(OUT, "rb").read()
print("frames", len(frames), "bytes", len(data))
print("<<<MP4>>>" + base64.b64encode(data).decode() + "<<<END>>>")
'''


def build_script(storyboard: dict) -> str:
    payload = base64.b64encode(json.dumps(storyboard).encode()).decode()
    return RENDER_SCRIPT.replace("__STORYBOARD__", payload).replace("__OUT__", OUT_PATH)


def extract_video(output: str) -> bytes:
    start, end = output.find(B64_START), output.find(B64_END)
    if start < 0 or end < 0:
        raise RuntimeError("renderer produced no video:\n" + output[-800:])
    return base64.b64decode(output[start + len(B64_START):end])


def render(storyboard: dict, timeout_s: int = 240) -> bytes:
    result = sandbox.run_python(build_script(storyboard), timeout_s=timeout_s)
    if result.exit_code != 0:
        raise RuntimeError(f"Daytona render failed (exit {result.exit_code}): {result.output[-800:]}")
    return extract_video(result.output)
