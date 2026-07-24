"""Idempotency: a replayed mutation must not double-execute."""

from durable_agents import db
from durable_agents.graph import execute_tool_call


def _call(tid: str) -> str:
    return execute_tool_call(
        tid,
        "records",
        {
            "name": "add_note",
            "args": {"account": "Acme", "body": "called once"},
            "id": "call_1",
        },
    )


def test_identical_mutation_replays_recorded_result():
    tid = "idem-test-1"
    first = _call(tid)
    second = _call(tid)  # simulates node re-execution after a crash

    notes = db.fetch_all("SELECT * FROM crm_notes WHERE account = 'Acme'")
    assert len(notes) == 1, "side effect must run exactly once"
    assert "note added to Acme" in first
    # Replay returns the recorded result (JSON-encoded from the key store).
    assert "note added to Acme" in second

    replays = db.fetch_all(
        "SELECT * FROM run_events WHERE thread_id = %s AND kind = 'tool_replayed'", (tid,)
    )
    assert len(replays) == 1


def test_different_threads_do_not_share_keys():
    _call("idem-thread-a")
    _call("idem-thread-b")
    notes = db.fetch_all("SELECT * FROM crm_notes WHERE account = 'Acme'")
    assert len(notes) == 2
