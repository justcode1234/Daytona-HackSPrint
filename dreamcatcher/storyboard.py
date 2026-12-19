"""Qwen turns a dream description into a validated storyboard."""
from __future__ import annotations

import json
import re

from hacksprint import config, llm

MOTIONS = ("drift", "swirl", "pulse", "rain")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
FALLBACK_COLORS = ["#1b1446", "#6a3fb5", "#f2a7d8"]

SYSTEM = (
    "You are a dream cinematographer. Turn the user's dream into a storyboard of exactly 4 scenes. "
    "Reply with ONLY JSON: {\"title\": str, \"scenes\": [{\"caption\": str (max 8 words), "
    "\"colors\": [3 hex colours like \"#aabbcc\" capturing the mood], "
    "\"motion\": one of " + json.dumps(list(MOTIONS)) + "}]}"
)


def _clean_scene(raw: dict) -> dict:
    caption = str(raw.get("caption", "")).strip()[:60] or "..."
    colors = [c for c in raw.get("colors", []) if isinstance(c, str) and HEX.match(c.strip())][:3]
    colors = [c.strip() for c in colors] + FALLBACK_COLORS[len(colors):]
    motion = raw.get("motion") if raw.get("motion") in MOTIONS else "drift"
    return {"caption": caption, "colors": colors, "motion": motion}


def parse(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("Qwen did not return JSON")
    data = json.loads(match.group(0))
    scenes = [s for s in data.get("scenes", []) if isinstance(s, dict)][:6]
    if not scenes:
        raise ValueError("storyboard has no scenes")
    return {"title": str(data.get("title", "Untitled dream")).strip()[:60],
            "scenes": [_clean_scene(s) for s in scenes]}


def create(dream: str) -> dict:
    raw = llm.chat(llm.qwen_client(), config.QWEN_MODEL, dream, system=SYSTEM)
    return parse(raw)
