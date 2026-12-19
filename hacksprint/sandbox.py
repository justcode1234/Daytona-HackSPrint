"""Run untrusted Python inside a Daytona sandbox (never on the host)."""
from __future__ import annotations

import time
from dataclasses import dataclass

from . import config


@dataclass(frozen=True)
class RunResult:
    exit_code: int
    output: str


def daytona_client():
    from daytona import Daytona, DaytonaConfig

    kwargs = {"api_key": config.need("DAYTONA_API_KEY")}
    if config.get("DAYTONA_TARGET"):
        kwargs["target"] = config.get("DAYTONA_TARGET")
    return Daytona(DaytonaConfig(**kwargs))


def run_python(code: str, timeout_s: int = 60) -> RunResult:
    """Create a sandbox, run code, always delete the sandbox."""
    assert code.strip(), "code must be non-empty"
    daytona = daytona_client()
    sandbox = daytona.v0.create()
    try:
        response = sandbox.process.code_run(code, timeout=timeout_s)
        return RunResult(exit_code=int(getattr(response, "exit_code", 0) or 0),
                         output=str(response.result or "").strip())
    finally:
        daytona.v0.delete(sandbox)


def run_python_with_files(code: str, inputs: dict[str, bytes], output_path: str,
                          timeout_s: int = 240) -> tuple[RunResult, bytes | None]:
    """Upload input files, run code, download one output file; sandbox always deleted."""
    from daytona.v0 import CreateSandboxFromSnapshotParams

    assert code.strip(), "code must be non-empty"
    deadline = time.monotonic() + timeout_s

    def remaining(limit: int) -> int:
        seconds = int(deadline - time.monotonic())
        if seconds < 1:
            raise TimeoutError("Sandbox time budget exceeded")
        return min(seconds, limit)

    daytona = daytona_client()
    # Also clean up after an abrupt function shutdown that prevents finally running.
    params = CreateSandboxFromSnapshotParams(language="python", ephemeral=True, auto_stop_interval=5)
    sandbox = daytona.v0.create(params, timeout=remaining(60))
    try:
        for remote_path, data in inputs.items():
            sandbox.fs.upload_file(data, remote_path, timeout=remaining(30))
        response = sandbox.process.code_run(code, timeout=remaining(timeout_s))
        result = RunResult(exit_code=int(getattr(response, "exit_code", 0) or 0),
                           output=str(response.result or "").strip())
        output = sandbox.fs.download_file(output_path, remaining(30)) if result.exit_code == 0 else None
        return result, output
    finally:
        daytona.v0.delete(sandbox, timeout=20)
