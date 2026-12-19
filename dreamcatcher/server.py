"""Dream Catcher web server (stdlib only). Run: python -m dreamcatcher.server"""
from __future__ import annotations

import base64
import json
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from hacksprint import config, llm

from . import images, renderer, storyboard

WEB = Path(__file__).resolve().parent.parent / "web"
POOL = ThreadPoolExecutor(max_workers=8)


def interpret(dream: str) -> dict:
    if not config.is_set("NOSANA_API_KEY"):
        return {"text": None, "skipped": "NOSANA_API_KEY not set"}
    t = time.perf_counter()
    client = llm.nosana_client()
    model = llm.nosana_model(client)
    text = llm.chat(client, model, dream, system=(
        "You are a gentle dream interpreter. In 3 short sentences, explain what this dream might "
        "symbolise. Warm, poetic, no disclaimers."))
    return {"text": text, "model": model, "seconds": round(time.perf_counter() - t, 2)}


def catch_dream(dream: str) -> dict:
    # Leave time for the sandbox's finally block before Vercel stops the function.
    deadline = time.monotonic() + 260 if config.get("VERCEL") else None
    nosana_future = POOL.submit(interpret, dream)  # independent: runs alongside Qwen + Daytona
    timings = {}
    t = time.perf_counter()
    board = storyboard.create(dream)
    timings["qwen"] = round(time.perf_counter() - t, 2)
    t = time.perf_counter()
    paintings = images.paint_all(storyboard.image_prompts(board))
    timings["paint"] = round(time.perf_counter() - t, 2)
    if not any(paintings):
        raise RuntimeError("Qwen could not paint any scene; check QWEN_API_KEY / QWEN_IMAGE_MODEL")
    t = time.perf_counter()
    render_budget = int(deadline - time.monotonic()) if deadline else 240
    if render_budget < 45:
        raise TimeoutError("Not enough time left for a render")
    video = renderer.render(board, paintings, timeout_s=render_budget)
    timings["daytona"] = round(time.perf_counter() - t, 2)
    try:
        remaining = max(0, deadline - time.monotonic()) if deadline else 90
        interpretation = nosana_future.result(timeout=min(90, remaining))
    except Exception as exc:
        interpretation = {"text": None, "skipped": type(exc).__name__}
    if interpretation.get("seconds") is not None:
        timings["nosana"] = interpretation["seconds"]
    return {"storyboard": board, "interpretation": interpretation, "timings": timings,
            "painted": sum(1 for p in paintings if p),
            "thumbs": [base64.b64encode(p).decode() if p else None for p in paintings],
            "video_b64": base64.b64encode(video).decode()}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "private, no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj: dict) -> None:
        self._send(code, json.dumps(obj).encode(), "application/json")

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self._send(200, (WEB / "index.html").read_bytes(), "text/html; charset=utf-8")
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self) -> None:
        if urlsplit(self.path).path != "/api/dream":
            return self._json(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 <= length <= 20_000:
                return self._json(413, {"error": "Request too large."})
            data = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(data, dict) or not isinstance(data.get("text"), str):
                return self._json(400, {"error": "A dream description is required."})
            dream = data["text"].strip()
        except (ValueError, RecursionError):
            return self._json(400, {"error": "Invalid JSON body"})
        if not 10 <= len(dream) <= 1000:
            return self._json(400, {"error": "Describe your dream in 10-1000 characters."})
        try:
            self._json(200, catch_dream(dream))
        except config.MissingConfig:
            self._json(500, {"error": "A required service is not configured."})
        except Exception as exc:
            # Provider exceptions may contain credentials, signed URLs or dream text.
            print(f"Dream generation failed: {type(exc).__name__}")
            self._json(502, {"error": "Dream generation failed. Please try again."})


def main(port: int = 8000) -> None:
    print(f"Dream Catcher on http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
