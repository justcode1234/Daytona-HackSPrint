"""Smoke test: one Qwen Cloud chat call."""
import sys
import time

import _bootstrap  # noqa: F401
from hacksprint import config, llm

prompt = " ".join(sys.argv[1:]) or "Reply with exactly: Qwen OK"
try:
    t = time.perf_counter()
    answer = llm.chat(llm.qwen_client(), config.QWEN_MODEL, prompt)
    print(f"[Qwen:{config.QWEN_MODEL}] {answer}\n({time.perf_counter() - t:.2f}s)")
except Exception as exc:  # report, don't traceback, in a smoke test
    sys.exit(f"[Qwen] FAILED: {type(exc).__name__}: {exc}")
