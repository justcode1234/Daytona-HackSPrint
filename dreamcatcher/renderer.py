"""Fixed (non-AI) renderer that runs INSIDE a Daytona sandbox and writes an MP4.

Each scene uses the Qwen-painted image with a slow camera move (Ken Burns), a mood
tint, drifting sparkles and a caption; scenes crossfade. A scene without an image
falls back to a procedural gradient so the video is always produced.
"""
from __future__ import annotations

import json

from hacksprint import sandbox

WORK_DIR = "/tmp"

RENDER_SCRIPT = r'''
import importlib, json, site, subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-warn-script-location",
                "numpy", "pillow", "imageio", "imageio-ffmpeg"], check=True)
site.addsitedir(site.getusersitepackages()); importlib.invalidate_caches()
import numpy as np, imageio.v2 as imageio
from PIL import Image, ImageDraw, ImageFont

DIR = "__DIR__"
SB = json.load(open(DIR + "/dream_storyboard.json"))
W, H, FPS, SEC, XF = 640, 360, 20, 3.2, 10   # XF = crossfade frames
OUT = DIR + "/dream.mp4"
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); xx /= W; yy /= H
VIGN = (1 - .5 * (np.hypot(xx - .5, yy - .5) * 1.5) ** 2)[..., None]
rng = np.random.default_rng(7); stars = rng.random((70, 3))
try:
    font = ImageFont.load_default(size=26); small = ImageFont.load_default(size=15)
except TypeError:
    font = small = ImageFont.load_default()

_cap_cache = {}
def cap_font(cap, d):
    """Largest caption font (26 -> 16 px) whose text fits inside the frame."""
    if cap not in _cap_cache:
        chosen = font
        for size in (26, 23, 20, 18, 16):
            try:
                f = ImageFont.load_default(size=size)
            except TypeError:
                break
            chosen = f
            if d.textlength(cap, font=f) <= W - 60:
                break
        _cap_cache[cap] = chosen
    return _cap_cache[cap]

def hex_rgb(h):
    h = h.lstrip("#"); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], np.float32)

def procedural(scene, t):
    c = [hex_rgb(h) for h in scene["colors"]]
    f = ((np.sin(xx * 5 + t) + np.cos(yy * 4 - t * .8) + 2) / 4)[..., None]
    return np.where(f < .5, c[0] + (c[1] - c[0]) * (f * 2), c[1] + (c[2] - c[1]) * (f * 2 - 1))

def camera(img, motion, p):
    """Crop window that moves over the source image; p in [0,1]."""
    SW, SH = img.size
    ease = p * p * (3 - 2 * p)
    if motion == "swirl":   zoom, cx, cy = 1.0 + .22 * ease, .5, .5
    elif motion == "pulse": zoom, cx, cy = 1.22 - .2 * ease, .5, .45
    elif motion == "rain":  zoom, cx, cy = 1.18, .5, .35 + .3 * ease
    else:                   zoom, cx, cy = 1.15, .35 + .3 * ease, .5
    cw, ch = SW / zoom, SH / zoom
    left = min(max(cx * SW - cw / 2, 0), SW - cw); top = min(max(cy * SH - ch / 2, 0), SH - ch)
    return np.asarray(img.resize((W, H), Image.BILINEAR, box=(left, top, left + cw, top + ch)), np.float32)

def frame(scene, img, t, p):
    base = camera(img, scene["motion"], p) if img is not None else procedural(scene, t)
    tint = hex_rgb(scene["colors"][1])
    out = np.clip((base * .9 + tint * .1) * VIGN, 0, 255).astype(np.uint8)
    pil = Image.fromarray(out); d = ImageDraw.Draw(pil, "RGBA")
    for sx, sy, ss in stars:
        a = int(200 * (.5 + .5 * np.sin(t * 3 + ss * 20)))
        x, y = sx * W, (sy * H - t * 10 * ss) % H; r = .8 + ss * 1.6
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 235, a))
    cap = scene["caption"]; cf = cap_font(cap, d); tw = d.textlength(cap, font=cf); x0 = (W - tw) / 2
    d.rounded_rectangle([x0 - 14, H * .8 - 8, x0 + tw + 14, H * .8 + 36], 18, fill=(10, 6, 30, 120))
    d.text((x0, H * .8), cap, font=cf, fill=(255, 255, 255, 255))
    d.text((14, 12), SB["title"], font=small, fill=(255, 255, 255, 220))
    return np.asarray(pil.convert("RGB"), np.float32)

frames, per = [], int(FPS * SEC)
for i, scene in enumerate(SB["scenes"]):
    img = Image.open(DIR + "/" + scene["image"]).convert("RGB") if scene.get("image") else None
    clip = [frame(scene, img, (i * per + k) / FPS, k / (per - 1)) for k in range(per)]
    if frames:  # crossfade with the tail of the previous scene
        for k in range(XF):
            a = (k + 1) / (XF + 1)
            frames[-XF + k] = frames[-XF + k] * (1 - a) + clip[k] * a
        clip = clip[XF:]
    frames.extend(clip)
for k in range(8):  # fade in / out
    frames[k] = frames[k] * (k / 8); frames[-1 - k] = frames[-1 - k] * (k / 8)
w = imageio.get_writer(OUT, fps=FPS, codec="libx264", quality=6, pixelformat="yuv420p")
for fr in frames: w.append_data(np.clip(fr, 0, 255).astype(np.uint8))
w.close()
data = open(OUT, "rb").read()
print("frames", len(frames), "bytes", len(data))
'''


def build_inputs(storyboard: dict, images: list[bytes | None], work_dir: str = WORK_DIR) -> dict[str, bytes]:
    """Files to upload into the sandbox: storyboard JSON + one JPEG per painted scene."""
    files: dict[str, bytes] = {}
    scenes = []
    for i, (scene, img) in enumerate(zip(storyboard["scenes"], images)):
        name = f"dream_scene_{i}.jpg" if img else None
        if img:
            files[f"{work_dir}/{name}"] = img
        scenes.append({"caption": scene["caption"], "colors": scene["colors"],
                       "motion": scene["motion"], "image": name})
    files[f"{work_dir}/dream_storyboard.json"] = json.dumps(
        {"title": storyboard["title"], "scenes": scenes}).encode()
    return files


def build_script(work_dir: str = WORK_DIR) -> str:
    return RENDER_SCRIPT.replace("__DIR__", work_dir)


def render(storyboard: dict, images: list[bytes | None], timeout_s: int = 240) -> bytes:
    assert len(images) == len(storyboard["scenes"]), "one image slot per scene"
    result, video = sandbox.run_python_with_files(
        build_script(), build_inputs(storyboard, images), f"{WORK_DIR}/dream.mp4", timeout_s=timeout_s)
    if result.exit_code != 0 or not video:
        raise RuntimeError(f"Daytona render failed (exit {result.exit_code}): {result.output[-800:]}")
    return video
