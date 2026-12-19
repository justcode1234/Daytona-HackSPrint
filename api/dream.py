"""Vercel WSGI endpoint for the Dream Catcher web app."""
import json
from http import HTTPStatus

from dreamcatcher.server import dream_request


def app(environ, start_response):
    if environ["REQUEST_METHOD"] == "POST":
        status, result = dream_request(environ["wsgi.input"], environ.get("CONTENT_LENGTH", "0"))
    else:
        status, result = 405, {"error": "Use POST to generate a dream."}
    body = json.dumps(result, separators=(",", ":")).encode()
    headers = [
        ("Content-Type", "application/json"),
        ("Cache-Control", "private, no-store"),
        ("Content-Length", str(len(body))),
    ]
    if status == 405:
        headers.append(("Allow", "POST"))
    start_response(f"{status} {HTTPStatus(status).phrase}", headers)
    return [body]
