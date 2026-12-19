"""Load .env and validate settings. Never prints secret values."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


class MissingConfig(RuntimeError):
    """Raised when a required environment variable is absent or a placeholder."""


def get(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def is_set(name: str) -> bool:
    value = get(name)
    return bool(value) and not value.startswith("paste-")


def need(name: str) -> str:
    if not is_set(name):
        raise MissingConfig(f"{name} is not set. Paste it into .env (see .env.example).")
    return get(name)


QWEN_BASE_URL = get("QWEN_BASE_URL") or "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
QWEN_MODEL = get("QWEN_MODEL") or "qwen-plus"
NOSANA_BASE_URL = get("NOSANA_BASE_URL") or "https://inference.nosana.com/v1"
