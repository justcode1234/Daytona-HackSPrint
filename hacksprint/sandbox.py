"""Run untrusted Python inside a Daytona sandbox (never on the host)."""
from __future__ import annotations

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
