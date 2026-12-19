"""Smoke test: run Python inside a Daytona sandbox."""
import sys
import time

import _bootstrap  # noqa: F401
from hacksprint import sandbox

CODE = 'import platform, sys\nprint("Hello from Daytona", platform.platform(), sys.version.split()[0])\nprint(sum(range(1_000_001)))'
try:
    t = time.perf_counter()
    result = sandbox.run_python(CODE)
    print(f"[Daytona] exit={result.exit_code}\n{result.output}\n({time.perf_counter() - t:.2f}s incl. create+delete)")
except Exception as exc:
    sys.exit(f"[Daytona] FAILED: {type(exc).__name__}: {exc}")
