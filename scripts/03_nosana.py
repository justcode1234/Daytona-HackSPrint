"""Smoke test: one chat call to a model served on Nosana GPUs."""
import sys
import time

import _bootstrap  # noqa: F401
from hacksprint import llm

prompt = " ".join(sys.argv[1:]) or "Reply with exactly: Nosana OK"
try:
    client = llm.nosana_client()
    model = llm.nosana_model(client)
    t = time.perf_counter()
    answer = llm.chat(client, model, prompt)
    print(f"[Nosana:{model}] {answer}\n({time.perf_counter() - t:.2f}s)")
except Exception as exc:
    sys.exit(f"[Nosana] FAILED: {type(exc).__name__}: {exc}")
