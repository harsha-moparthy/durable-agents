"""End-to-end run flow with the fake provider (no network, no LLM)."""

import uuid

from durable_agents import db, runner
from durable_agents.config import settings


def _tid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def test_multi_worker_run_succeeds():
    tid = _tid("flow")
    result = runner.start(
        "research the corpus for 'battery recycling'; "
        "write a file named 'findings.md'; "
        "create a crm account named 'VoltCycle' with status 'prospect'",
        thread_id=tid,
    )
    assert result["status"] == "success"
    assert [r["worker"] for r in result["results"]] == ["research", "files", "records"]
    assert all(r["ok"] for r in result["results"])

    # Side effects actually happened.
    account = db.fetch_one("SELECT status FROM crm_accounts WHERE name = 'VoltCycle'")
    assert account and account["status"] == "prospect"
    written = settings().workspace_dir / tid / "findings.md"
    assert written.exists()
    # The file content came from research context, so it names a corpus doc.
    assert "Cathode Recycling" in written.read_text()

    # Bookkeeping: run row final, events logged, cost ledger populated.
    run_row = db.fetch_one("SELECT status, finished_at FROM runs WHERE thread_id = %s", (tid,))
    assert run_row["status"] == "success" and run_row["finished_at"] is not None
    assert result["cost"]["llm_calls"] > 0


def test_checkpoint_resume_continues_where_it_stopped():
    """Simulate a crash: execute only the first super-steps, drop the graph,
    then resume from the checkpoint with a fresh graph instance."""
    from durable_agents.graph import build_graph
    from durable_agents.logging_store import start_run

    tid = _tid("resume")
    goal = (
        "research the corpus for 'solar microgrids'; "
        "create a crm account named 'SunGrid' with status 'lead'"
    )
    db.init_schema()
    start_run(tid, goal)
    config = {"configurable": {"thread_id": tid}, "recursion_limit": 80}

    graph = build_graph(runner.checkpointer())
    # Run only until the first worker result lands, then "crash".
    stream = graph.stream({"goal": goal, "results": [], "steps": 0, "replans": 0}, config)
    for steps_seen, _ in enumerate(stream, start=1):
        if steps_seen >= 2:  # supervisor + first worker
            break

    # Nothing recorded for clause 2 yet.
    assert db.fetch_one("SELECT 1 FROM crm_accounts WHERE name = 'SunGrid'") is None

    # Resume with a brand-new graph object (as a new process would).
    result = runner.resume(tid)
    assert result["status"] == "success"
    assert len(result["results"]) == 2
    account = db.fetch_one("SELECT status FROM crm_accounts WHERE name = 'SunGrid'")
    assert account and account["status"] == "lead"
