"""Approval gates: park durably, then approve or deny."""

import uuid

from durable_agents import db, runner


def _tid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


GOAL = "send an email to 'ops@example.com' with subject 'Hello' and body 'Welcome'"


def test_gated_tool_parks_run():
    tid = _tid("gate")
    result = runner.start(GOAL, thread_id=tid)
    assert result["status"] == "interrupted"
    assert result["pending"]["tool"] == "send_email"

    # Durably parked: pending approval row, no email sent.
    pending = db.fetch_one(
        "SELECT tool_name FROM approvals WHERE thread_id = %s AND decision IS NULL", (tid,)
    )
    assert pending and pending["tool_name"] == "send_email"
    assert db.fetch_all("SELECT * FROM email_outbox") == []


def test_approve_resumes_and_executes():
    tid = _tid("gate")
    runner.start(GOAL, thread_id=tid)
    result = runner.resume(tid, decision={"approved": True, "by": "tester"})
    assert result["status"] == "success"

    emails = db.fetch_all("SELECT recipient, subject FROM email_outbox")
    assert emails == [{"recipient": "ops@example.com", "subject": "Hello"}]
    decided = db.fetch_one("SELECT decision, decided_by FROM approvals WHERE thread_id = %s", (tid,))
    assert decided["decision"] == "approved" and decided["decided_by"] == "tester"


def test_deny_resumes_without_side_effect():
    tid = _tid("gate")
    runner.start(GOAL, thread_id=tid)
    result = runner.resume(tid, decision={"approved": False, "by": "tester"})
    # Run completes (the denial is reported, not retried).
    assert result["status"] == "success"
    assert db.fetch_all("SELECT * FROM email_outbox") == []
    decided = db.fetch_one("SELECT decision FROM approvals WHERE thread_id = %s", (tid,))
    assert decided["decision"] == "denied"
