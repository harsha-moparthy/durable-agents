"""Run lifecycle: start, resume-after-crash, resume-with-approval."""

from __future__ import annotations

import uuid
from typing import Any

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import Command

from . import db
from .graph import build_graph
from .logging_store import log_event, run_cost, set_run_status, start_run

RECURSION_LIMIT = 80

_checkpointer: PostgresSaver | None = None


def checkpointer() -> PostgresSaver:
    global _checkpointer
    if _checkpointer is None:
        _checkpointer = PostgresSaver(db.raw_connection())
        _checkpointer.setup()
    return _checkpointer


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}, "recursion_limit": RECURSION_LIMIT}


def _finalize(thread_id: str, result: dict[str, Any]) -> dict[str, Any]:
    if "__interrupt__" in result:
        set_run_status(thread_id, "interrupted")
        payload = result["__interrupt__"][0].value
        log_event(thread_id, "status", None, status="interrupted", pending=payload)
        return {"thread_id": thread_id, "status": "interrupted", "pending": payload}
    status = result.get("status", "failed")
    set_run_status(thread_id, status, final=True)
    return {
        "thread_id": thread_id,
        "status": status,
        "summary": result.get("summary", ""),
        "results": result.get("results", []),
        "cost": run_cost(thread_id),
    }


def start(goal: str, thread_id: str | None = None, task_id: str | None = None) -> dict[str, Any]:
    """Start a new run. Returns final state or pending-approval info."""
    thread_id = thread_id or f"run-{uuid.uuid4().hex[:12]}"
    db.init_schema()
    start_run(thread_id, goal, task_id)
    graph = build_graph(checkpointer())
    result = graph.invoke(
        {"goal": goal, "results": [], "steps": 0, "replans": 0},
        _config(thread_id),
    )
    return _finalize(thread_id, result)


def resume(thread_id: str, decision: dict[str, Any] | None = None) -> dict[str, Any]:
    """Resume a parked or crashed run.

    With `decision`, answers a pending approval interrupt. Without it,
    continues from the last checkpoint (crash recovery).
    """
    db.init_schema()
    graph = build_graph(checkpointer())
    log_event(thread_id, "resume", None, with_decision=decision is not None)
    payload = Command(resume=decision) if decision is not None else None
    result = graph.invoke(payload, _config(thread_id))
    return _finalize(thread_id, result)


def state_snapshot(thread_id: str) -> Any:
    """Current checkpointed state (for inspection/demos)."""
    graph = build_graph(checkpointer())
    return graph.get_state(_config(thread_id))
