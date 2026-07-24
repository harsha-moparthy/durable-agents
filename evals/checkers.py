"""Programmatic success checkers. No LLM judges anywhere.

Every checker inspects ground truth directly: the Postgres CRM tables, the
email outbox, the approvals log, or the per-thread workspace files.
"""

from __future__ import annotations

from durable_agents import db
from durable_agents.config import settings


def _ws_file(thread_id: str, path: str):
    return settings().workspace_dir / thread_id / path


def check(thread_id: str, spec: dict) -> tuple[bool, str]:
    kind = spec["kind"]

    if kind == "file_exists":
        ok = _ws_file(thread_id, spec["path"]).exists()
        return ok, f"file_exists {spec['path']}"

    if kind == "file_contains":
        f = _ws_file(thread_id, spec["path"])
        ok = f.exists() and spec["text"].lower() in f.read_text().lower()
        return ok, f"file_contains {spec['path']} ~ {spec['text']!r}"

    if kind == "account_status":
        row = db.fetch_one(
            "SELECT status FROM crm_accounts WHERE name = %s", (spec["name"],)
        )
        ok = row is not None and row["status"] == spec["status"]
        return ok, f"account {spec['name']} status == {spec['status']}"

    if kind == "account_absent":
        row = db.fetch_one("SELECT 1 FROM crm_accounts WHERE name = %s", (spec["name"],))
        return row is None, f"account {spec['name']} absent"

    if kind == "account_count":
        rows = db.fetch_all("SELECT 1 FROM crm_accounts WHERE name = %s", (spec["name"],))
        ok = len(rows) == spec["count"]
        return ok, f"account {spec['name']} count == {spec['count']}"

    if kind == "note_contains":
        rows = db.fetch_all("SELECT body FROM crm_notes WHERE account = %s", (spec["account"],))
        ok = any(spec["text"].lower() in r["body"].lower() for r in rows)
        return ok, f"note on {spec['account']} ~ {spec['text']!r}"

    if kind == "email_sent":
        rows = db.fetch_all(
            "SELECT subject FROM email_outbox WHERE recipient = %s", (spec["recipient"],)
        )
        ok = len(rows) == 1 and spec["subject"].lower() in rows[0]["subject"].lower()
        return ok, f"exactly one email to {spec['recipient']} ~ {spec['subject']!r}"

    if kind == "approval_decided":
        row = db.fetch_one(
            "SELECT 1 FROM approvals WHERE thread_id = %s AND tool_name = %s"
            " AND decision IS NOT NULL",
            (thread_id, spec["tool"]),
        )
        return row is not None, f"approval decided for {spec['tool']}"

    raise ValueError(f"unknown checker kind: {kind}")
