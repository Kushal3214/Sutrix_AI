"""Optional conventional SymPy computation, run only on explicit request.

This is NOT a Vedic sutra solution. The typed text is evaluated by a
sandboxed worker process (restricted AST, whitelisted names, CPU/memory
limits) that the parent kills on timeout. All failure modes come back as a
status, never as an exception or an invented answer.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

WORKER = Path(__file__).with_name("sympy_worker.py")
DEFAULT_TIMEOUT = 10.0

STATUSES = ("solved", "implicit", "unsupported", "parse_error", "timeout", "error")


@dataclass(frozen=True)
class FallbackResult:
    status: str
    result: str = ""
    latex: str = ""
    kind: str = ""
    notes: tuple[str, ...] = field(default_factory=tuple)

    @property
    def has_result(self) -> bool:
        return self.status in ("solved", "implicit") and bool(self.result)


def compute_with_sympy(text: str, timeout: float = DEFAULT_TIMEOUT) -> FallbackResult:
    if not isinstance(text, str) or not text.strip():
        return FallbackResult("parse_error", notes=("There is no input to compute.",))
    try:
        completed = subprocess.run(
            [sys.executable, str(WORKER)],
            input=json.dumps({"text": text}),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return FallbackResult(
            "timeout", notes=(f"SymPy did not finish within {timeout:g} seconds, so the computation was stopped.",)
        )
    except OSError as error:
        return FallbackResult("error", notes=(f"The SymPy worker could not be started ({type(error).__name__}).",))
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return FallbackResult("error", notes=("SymPy stopped without producing a result (it may have run out of time or memory).",))
    status = payload.get("status", "error")
    if status not in STATUSES:
        status = "error"
    notes = list(payload.get("notes", []))
    if payload.get("note"):
        notes.append(payload["note"])
    return FallbackResult(
        status,
        str(payload.get("result", "")),
        str(payload.get("latex", "")),
        str(payload.get("kind", "")),
        tuple(notes),
    )
