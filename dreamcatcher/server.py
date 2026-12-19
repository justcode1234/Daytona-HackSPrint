"""Dream Catcher web server (stdlib only). Run: python -m dreamcatcher.server"""
from __future__ import annotations

import base64
import json
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from hacksprint import config, llm

from . import renderer, storyboard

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
    nosana_future = POOL.submit(interpret, dream)  # independent: runs alongside Qwen + Daytona
    timings = {}
    t = time.perf_counter()
    board = storyboard.create(dream)
    timings["qwen"] = round(time.perf_counter() - t, 2)
    t = time.perf_counter()
    video = renderer.render(board)
    timings["daytona"] = round(time.perf_counter() - t, 2)
    try:
        interpretation = nosana_future.result(timeout=90)
    except Exception as exc:
        interpretation = {"text": None, "skipped": f"{type(exc).__name__}: {exc}"}
    if interpretation.get("seconds") is not None:
        timings["nosana"] = interpretation["seconds"]
    return {"storyboard": board, "interpretation": interpretation, "timings": timings,
            "video_b64": base64.b64encode(video).decode()}


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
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
        if self.path != "/api/dream":
            return self._json(404, {"error": "not found"})
        try:
            length = min(int(self.headers.get("Content-Length", 0)), 20_000)
            dream = str(json.loads(self.rfile.read(length) or b"{}").get("text", "")).strip()
        except (ValueError, json.JSONDecodeError):
            return self._json(400, {"error": "Invalid JSON body"})
        if not 10 <= len(dream) <= 1000:
            return self._json(400, {"error": "Describe your dream in 10-1000 characters."})
        try:
            self._json(200, catch_dream(dream))
        except config.MissingConfig as exc:
            self._json(500, {"error": str(exc)})
        except Exception as exc:
            self._json(502, {"error": f"{type(exc).__name__}: {str(exc)[:500]}"})


def main(port: int = 8000) -> None:
    print(f"Dream Catcher on http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
