"""Failure injection and classification.

Injection is deterministic: whether a given (thread, tool, attempt) fails is
a pure function of those values plus the configured rate. Replays after a
crash therefore see identical injection decisions, which keeps crash-resume
tests reproducible while still exercising the retry/escalation machinery.
"""

from __future__ import annotations

import hashlib

from .config import settings


class InjectedFailure(RuntimeError):
    """A simulated transient tool failure (for M4 experiments and tests)."""


def should_inject_failure(thread_id: str, tool_name: str, attempt: int) -> bool:
    rate = settings().failure_injection_rate
    if rate <= 0:
        return False
    digest = hashlib.sha256(f"{thread_id}:{tool_name}:{attempt}".encode()).digest()
    return (int.from_bytes(digest[:4], "big") / 2**32) < rate
