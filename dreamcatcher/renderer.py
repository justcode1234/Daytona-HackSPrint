"""Fixed (non-AI) renderer that runs INSIDE a Daytona sandbox and edits the dream film.

Each scene is a real Wan-generated clip when available (decoded, resampled, captioned);
otherwise it falls back to a slow camera move over the Qwen painting, or a procedural
gradient. Scenes crossfade and frames are streamed to the encoder to keep memory low.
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
W, H, FPS, SEC, XF = 768, 432, 24, 5.0, 12   # XF = crossfade frames
PER = int(FPS * SEC)
OUT = DIR + "/dream.mp4"
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); xx /= W; yy /= H
VIGN = (1 - .45 * (np.hypot(xx - .5, yy - .5) * 1.5) ** 2)[..., None]
rng = np.random.default_rng(7); stars = rng.random((60, 3))
try:
    font = ImageFont.load_default(size=28); small = ImageFont.load_default(size=16)
except TypeError:
    font = small = ImageFont.load_default()

_cap_cache = {}
def cap_font(cap, d):
    """Largest caption font (28 -> 16 px) whose text fits inside the frame."""
    if cap not in _cap_cache:
        chosen = font
        for size in (28, 25, 22, 19, 16):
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

def cover(img):
    """Resize a PIL image to fill W x H (centre crop)."""
    s = max(W / img.width, H / img.height); cw, ch = W / s, H / s
    left, top = (img.width - cw) / 2, (img.height - ch) / 2
    return img.resize((W, H), Image.BILINEAR, box=(left, top, left + cw, top + ch))

def procedural(scene, t):
    c = [hex_rgb(h) for h in scene["colors"]]
    f = ((np.sin(xx * 5 + t) + np.cos(yy * 4 - t * .8) + 2) / 4)[..., None]
    return np.where(f < .5, c[0] + (c[1] - c[0]) * (f * 2), c[1] + (c[2] - c[1]) * (f * 2 - 1))

def camera(img, motion, p):
    """Fallback for scenes without a clip: crop window moving over the painting."""
    SW, SH = img.size
    ease = p * p * (3 - 2 * p)
    if motion == "swirl":   zoom, cx, cy = 1.0 + .22 * ease, .5, .5
    elif motion == "pulse": zoom, cx, cy = 1.22 - .2 * ease, .5, .45
    elif motion == "rain":  zoom, cx, cy = 1.18, .5, .35 + .3 * ease
    else:                   zoom, cx, cy = 1.15, .35 + .3 * ease, .5
    cw, ch = SW / zoom, SH / zoom
    left = min(max(cx * SW - cw / 2, 0), SW - cw); top = min(max(cy * SH - ch / 2, 0), SH - ch)
    return np.asarray(img.resize((W, H), Image.BILINEAR, box=(left, top, left + cw, top + ch)), np.float32)

def clip_frames(path):
    """Decode a clip sequentially, resampled to exactly PER frames at FPS."""
    r = imageio.get_reader(path)
    src_fps = float(r.get_meta_data().get("fps") or 30)
    want, last = 0, None
    for j, fr in enumerate(r):
        last = fr
        while want < PER and want / FPS <= j / src_fps + 1e-6:
            yield np.asarray(cover(Image.fromarray(fr)), np.float32); want += 1
        if want >= PER:
            break
    r.close()
    if last is None:
        raise RuntimeError("empty clip: " + path)
    tail = np.asarray(cover(Image.fromarray(last)), np.float32)
    while want < PER:
        yield tail; want += 1

def overlay(scene, base, t, real):
    tint = hex_rgb(scene["colors"][1]); k = .05 if real else .1
    out = np.clip((base * (1 - k) + tint * k) * VIGN, 0, 255).astype(np.uint8)
    pil = Image.fromarray(out); d = ImageDraw.Draw(pil, "RGBA")
    for sx, sy, ss in stars:
        a = int(170 * (.5 + .5 * np.sin(t * 3 + ss * 20)))
        x, y = sx * W, (sy * H - t * 10 * ss) % H; r = .8 + ss * 1.5
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 235, a))
    cap = scene["caption"]; cf = cap_font(cap, d); tw = d.textlength(cap, font=cf); x0 = (W - tw) / 2
    d.rounded_rectangle([x0 - 14, H * .82 - 8, x0 + tw + 14, H * .82 + 38], 18, fill=(10, 6, 30, 120))
    d.text((x0, H * .82), cap, font=cf, fill=(255, 255, 255, 255))
    d.text((14, 12), SB["title"], font=small, fill=(255, 255, 255, 220))
    return np.asarray(pil.convert("RGB"), np.float32)

def scene_frames(i, scene):
    if scene.get("clip"):
        for k, base in enumerate(clip_frames(DIR + "/" + scene["clip"])):
            yield overlay(scene, base, (i * PER + k) / FPS, True)
        return
    img = Image.open(DIR + "/" + scene["image"]).convert("RGB") if scene.get("image") else None
    for k in range(PER):
        t = (i * PER + k) / FPS
        base = camera(img, scene["motion"], k / (PER - 1)) if img is not None else procedural(scene, t)
        yield overlay(scene, base, t, False)

n = len(SB["scenes"]); TOTAL = n * PER - (n - 1) * XF; FADE = 10
writer = imageio.get_writer(OUT, fps=FPS, codec="libx264", quality=6, pixelformat="yuv420p")
emitted = 0
def emit(fr):
    global emitted
    g = min(1.0, (emitted + 1) / FADE, (TOTAL - emitted) / FADE)
    writer.append_data(np.clip(fr * g, 0, 255).astype(np.uint8)); emitted += 1

tail = []
for i, scene in enumerate(SB["scenes"]):
    buf = []
    for k, fr in enumerate(scene_frames(i, scene)):
        if k < len(tail):  # crossfade previous scene's held tail into this scene's head
            a = (k + 1) / (len(tail) + 1); fr = tail[k] * (1 - a) + fr * a
        buf.append(fr)
        if len(buf) > XF:
            emit(buf.pop(0))
    if i == n - 1:
        for fr in buf: emit(fr)
    else:
        tail = buf
writer.close()
real = sum(1 for s in SB["scenes"] if s.get("clip"))
print("frames", emitted, "of", TOTAL, "real_clips", real, "bytes", len(open(OUT, "rb").read()))
'''


def build_inputs(storyboard: dict, images: list[bytes | None], clips: list[bytes | None] | None = None,
                 work_dir: str = WORK_DIR) -> dict[str, bytes]:
    """Files to upload into the sandbox: storyboard JSON + per-scene clip (preferred) or painting."""
    clips = clips or [None] * len(images)
    files: dict[str, bytes] = {}
    scenes = []
    for i, (scene, img, clip) in enumerate(zip(storyboard["scenes"], images, clips)):
        entry = {"caption": scene["caption"], "colors": scene["colors"], "motion": scene["motion"],
                 "image": None, "clip": None}
        if clip:
            entry["clip"] = f"dream_clip_{i}.mp4"
            files[f"{work_dir}/{entry['clip']}"] = clip
        if img:
            entry["image"] = f"dream_scene_{i}.jpg"
            files[f"{work_dir}/{entry['image']}"] = img
        scenes.append(entry)
    files[f"{work_dir}/dream_storyboard.json"] = json.dumps(
        {"title": storyboard["title"], "scenes": scenes}).encode()
    return files


def build_script(work_dir: str = WORK_DIR) -> str:
    return RENDER_SCRIPT.replace("__DIR__", work_dir)


def render(storyboard: dict, images: list[bytes | None], clips: list[bytes | None] | None = None,
           timeout_s: int = 240) -> bytes:
    assert len(images) == len(storyboard["scenes"]), "one image slot per scene"
    result, video = sandbox.run_python_with_files(
        build_script(), build_inputs(storyboard, images, clips), f"{WORK_DIR}/dream.mp4", timeout_s=timeout_s)
    if result.exit_code != 0 or not video:
        raise RuntimeError(f"Daytona render failed (exit {result.exit_code}): {result.output[-800:]}")
    return video
