"""Qwen writes code -> Daytona runs it -> Nosana explains (optional step)."""
import re
import sys
import time

import _bootstrap  # noqa: F401
from hacksprint import config, llm, sandbox

question = " ".join(sys.argv[1:]) or "How many prime numbers are there below 10,000?"
try:
    t = time.perf_counter()
    raw = llm.chat(llm.qwen_client(), config.QWEN_MODEL, question,
                   system="Write ONE short Python 3 script that prints the answer. Standard library only. "
                          "Reply with only the code in a ```python block.")
    match = re.search(r"```(?:python)?\s*(.*?)```", raw, re.S)
    code = (match.group(1) if match else raw).strip()
    print(f"[Qwen] wrote code ({time.perf_counter() - t:.2f}s):\n{code}\n")

    t = time.perf_counter()
    result = sandbox.run_python(code)
    print(f"[Daytona] exit={result.exit_code} output: {result.output} ({time.perf_counter() - t:.2f}s)\n")

    if config.is_set("NOSANA_API_KEY"):
        t = time.perf_counter()
        client = llm.nosana_client()
        model = llm.nosana_model(client)
        explanation = llm.chat(client, model, f"Question: {question}\nProgram output: {result.output}\n"
                                              "Explain the answer in two friendly sentences.")
        print(f"[Nosana:{model}] {explanation} ({time.perf_counter() - t:.2f}s)")
    else:
        print("[Nosana] skipped: NOSANA_API_KEY not set.")
except Exception as exc:
    sys.exit(f"[combo] FAILED: {type(exc).__name__}: {exc}")
