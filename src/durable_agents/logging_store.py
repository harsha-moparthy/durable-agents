"""Run bookkeeping: runs table, event log, and report queries."""

from __future__ import annotations

from typing import Any

from . import db
from .llm import model_name
from .config import settings


def start_run(thread_id: str, goal: str, task_id: str | None = None) -> None:
    db.execute(
        "INSERT INTO runs (thread_id, goal, task_id, provider, model) VALUES (%s, %s, %s, %s, %s)"
        " ON CONFLICT (thread_id) DO NOTHING",
        (thread_id, goal, task_id, settings().model_provider, model_name()),
    )


def set_run_status(thread_id: str, status: str, final: bool = False) -> None:
    if final:
        db.execute(
            "UPDATE runs SET status = %s, finished_at = now() WHERE thread_id = %s",
            (status, thread_id),
        )
    else:
        db.execute("UPDATE runs SET status = %s WHERE thread_id = %s", (status, thread_id))


def log_event(thread_id: str, kind: str, node: str | None = None, **payload: Any) -> None:
    db.execute(
        "INSERT INTO run_events (thread_id, kind, node, payload) VALUES (%s, %s, %s, %s)",
        (thread_id, kind, node, db.jdump(payload)),
    )


def run_cost(thread_id: str) -> dict[str, Any]:
    row = db.fetch_one(
        "SELECT count(*) AS llm_calls, coalesce(sum(input_tokens),0) AS input_tokens,"
        " coalesce(sum(output_tokens),0) AS output_tokens, coalesce(sum(cost_usd),0) AS cost_usd"
        " FROM token_usage WHERE thread_id = %s",
        (thread_id,),
    )
    return dict(row or {})
