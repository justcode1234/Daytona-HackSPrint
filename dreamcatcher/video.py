"""Qwen Cloud Wan image-to-video: turn each painted scene into a real moving clip."""
from __future__ import annotations

import base64
import json
import time
import urllib.error
import urllib.request

from hacksprint import config

VIDEO_MODEL = config.get("QWEN_VIDEO_MODEL") or "wan2.2-i2v-flash"
API_BASE = config.get("QWEN_NATIVE_BASE_URL") or "https://dashscope-intl.aliyuncs.com/api/v1"
RESOLUTION = "480P"
DURATION_S = 5
POLL_S = 5
HTTP_TIMEOUT_S = 60
TERMINAL = {"SUCCEEDED", "FAILED", "CANCELED", "UNKNOWN"}
STAGGER_S = 1.0                    # gap between submissions (observed: 4 instant submits -> 429)
RETRY_DELAYS_S = (3, 5, 8, 12)     # backoff on HTTP 429 Throttling.RateQuota


def _request(url: str, body: dict | None = None, async_task: bool = False) -> dict:
    headers = {"Authorization": f"Bearer {config.need('QWEN_API_KEY')}"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    if async_task:
        headers["X-DashScope-Async"] = "enable"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if body else "GET")
    with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT_S) as resp:
        return json.load(resp)


def submit(first_frame_jpeg: bytes, prompt: str) -> str:
    """Start one image-to-video task; returns its task id (valid 24h, never re-submit)."""
    assert first_frame_jpeg, "first frame required"
    body = {
        "model": VIDEO_MODEL,
        "input": {"prompt": prompt[:800],
                  "img_url": "data:image/jpeg;base64," + base64.b64encode(first_frame_jpeg).decode()},
        "parameters": {"resolution": RESOLUTION, "duration": DURATION_S,
                       "prompt_extend": False, "watermark": False},
    }
    out = _request(f"{API_BASE}/services/aigc/video-generation/video-synthesis", body, async_task=True)
    return out["output"]["task_id"]


def _download(url: str) -> bytes:
    assert url.startswith("https://"), "unexpected video URL scheme"
    with urllib.request.urlopen(url, timeout=HTTP_TIMEOUT_S) as resp:
        return resp.read(50_000_000)


def wait_all(task_ids: list[str | None], deadline: float) -> list[bytes | None]:
    """Poll every task until done or `deadline` (time.monotonic()); unfinished -> None."""
    clips: list[bytes | None] = [None] * len(task_ids)
    pending = {i: tid for i, tid in enumerate(task_ids) if tid}
    while pending and time.monotonic() < deadline:
        for i, tid in list(pending.items()):
            try:
                out = _request(f"{API_BASE}/tasks/{tid}")["output"]
            except Exception as exc:  # transient poll error: try again next round
                print(f"[video] poll error scene {i}: {type(exc).__name__}", flush=True)
                continue
            status = out.get("task_status")
            if status not in TERMINAL:
                continue
            del pending[i]
            if status == "SUCCEEDED" and out.get("video_url"):
                try:
                    clips[i] = _download(out["video_url"])
                except Exception as exc:
                    print(f"[video] download failed scene {i}: {type(exc).__name__}", flush=True)
            else:
                print(f"[video] scene {i} {status}: {str(out.get('message', ''))[:120]}", flush=True)
        if pending:
            time.sleep(POLL_S)
    for i in pending:
        print(f"[video] scene {i} not finished before deadline; using still fallback", flush=True)
    return clips


def _submit_with_backoff(frame: bytes, prompt: str, deadline: float) -> str | None:
    """Submit one task; on HTTP 429 (Throttling.RateQuota) back off and retry, bounded by deadline."""
    for delay in RETRY_DELAYS_S:
        try:
            return submit(frame, prompt)
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or time.monotonic() + delay > deadline:
                print(f"[video] submit failed: HTTP {exc.code}", flush=True)
                return None
            print(f"[video] rate limited, retrying in {delay}s", flush=True)
            time.sleep(delay)
        except Exception as exc:
            print(f"[video] submit failed: {type(exc).__name__}", flush=True)
            return None
    return None


def animate_all(frames: list[bytes | None], prompts: list[str], deadline: float) -> list[bytes | None]:
    """Submit every scene (staggered to respect the rate limit), then wait for all in parallel."""
    task_ids: list[str | None] = []
    for i, (frame, prompt) in enumerate(zip(frames, prompts)):
        if i:
            time.sleep(STAGGER_S)
        task_ids.append(_submit_with_backoff(frame, prompt, deadline) if frame else None)
    return wait_all(task_ids, deadline)
