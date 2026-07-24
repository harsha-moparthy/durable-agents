"""Failure injection, bounded retries, escalation, and clean aborts."""

import uuid

from durable_agents import db, runner
from durable_agents.failures import should_inject_failure


def _tid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def test_injection_is_deterministic(monkeypatch):
    monkeypatch.setenv("FAILURE_INJECTION_RATE", "0.5")
    outcomes = [should_inject_failure("t1", "search_corpus", n) for n in range(20)]
    assert outcomes == [should_inject_failure("t1", "search_corpus", n) for n in range(20)]
    assert any(outcomes) and not all(outcomes)  # rate 0.5 mixes both


def test_injection_off_by_default():
    assert not any(should_inject_failure("t", "x", n) for n in range(50))


def test_total_failure_escalates_then_aborts(monkeypatch):
    """Rate 1.0: every attempt fails -> retries exhaust -> supervisor
    re-plans (bounded) -> clean abort. Nothing hangs, nothing crashes."""
    monkeypatch.setenv("FAILURE_INJECTION_RATE", "1.0")
    monkeypatch.setenv("MAX_TOOL_RETRIES", "1")
    monkeypatch.setenv("MAX_REPLANS", "1")
    tid = _tid("fail")
    result = runner.start("research the corpus for 'solar microgrids'", thread_id=tid)
    assert result["status"] == "aborted"

    kinds = {
        e["kind"]
        for e in db.fetch_all(
            "SELECT kind FROM run_events WHERE thread_id = %s", (tid,)
        )
    }
    assert {"tool_error", "retry", "escalation"} <= kinds
    run_row = db.fetch_one("SELECT status FROM runs WHERE thread_id = %s", (tid,))
    assert run_row["status"] == "aborted"
