"""Qwen turns a dream description into a validated storyboard."""
from __future__ import annotations

import json
import re

from hacksprint import config, llm

MOTIONS = ("drift", "swirl", "pulse", "rain")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
FALLBACK_COLORS = ["#1b1446", "#6a3fb5", "#f2a7d8"]

SYSTEM = (
    "You are a dream cinematographer. Turn the user's dream into a storyboard of exactly 4 scenes that "
    "tell the dream as a short story. Stay faithful: every subject the dreamer mentions must appear. "
    "Reply with ONLY JSON: {\"title\": str, \"style\": str (one shared visual style, e.g. "
    "\"soft surreal digital painting, volumetric light\"), \"scenes\": [{"
    "\"caption\": str (max 8 words), "
    "\"image_prompt\": str (max 60 words, a literal visual description for an image model; always name the "
    "main subject explicitly, e.g. 'a pink pig with feathered wings', plus setting, lighting, camera angle), "
    "\"motion_prompt\": str (max 30 words, what physically MOVES during this 5-second shot, e.g. 'the pig "
    "flaps its wings and glides forward as clouds drift past, slow camera follow'), "
    "\"colors\": [3 hex colours like \"#aabbcc\" capturing the mood], "
    "\"motion\": one of " + json.dumps(list(MOTIONS)) + "}]}"
)


def _clean_scene(raw: dict) -> dict:
    caption = str(raw.get("caption", "")).strip()[:60] or "..."
    colors = [c for c in raw.get("colors", []) if isinstance(c, str) and HEX.match(c.strip())][:3]
    colors = [c.strip() for c in colors] + FALLBACK_COLORS[len(colors):]
    motion = raw.get("motion") if raw.get("motion") in MOTIONS else "drift"
    image_prompt = str(raw.get("image_prompt", "")).strip()[:600] or caption
    motion_prompt = str(raw.get("motion_prompt", "")).strip()[:300] or f"{caption}, gentle dreamlike motion"
    return {"caption": caption, "image_prompt": image_prompt, "motion_prompt": motion_prompt,
            "colors": colors, "motion": motion}


def parse(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("Qwen did not return JSON")
    data = json.loads(match.group(0))
    scenes = [s for s in data.get("scenes", []) if isinstance(s, dict)][:6]
    if not scenes:
        raise ValueError("storyboard has no scenes")
    style = str(data.get("style", "")).strip()[:150] or "dreamlike surreal digital painting, soft glow"
    return {"title": str(data.get("title", "Untitled dream")).strip()[:60], "style": style,
            "scenes": [_clean_scene(s) for s in scenes]}


def image_prompts(board: dict) -> list[str]:
    """Full prompt per scene: scene description + shared style for visual consistency."""
    return [f"{s['image_prompt']}. Style: {board['style']}, cinematic 16:9, no text" for s in board["scenes"]]


def motion_prompts(board: dict) -> list[str]:
    """Image-to-video prompt per scene: what moves, keeping the painted look."""
    return [f"{s['motion_prompt']}. Smooth cinematic motion, {board['style']}" for s in board["scenes"]]


def create(dream: str) -> dict:
    raw = llm.chat(llm.qwen_client(), config.QWEN_MODEL, dream, system=SYSTEM)
    return parse(raw)
