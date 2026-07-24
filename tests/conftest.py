"""Test setup: fake provider, temp workspace, clean DB between tests.

Requires the local Postgres (scripts/pg_local.sh start) to be running.
"""

from __future__ import annotations

import os

import pytest

os.environ["MODEL_PROVIDER"] = "fake"
os.environ["FAILURE_INJECTION_RATE"] = "0.0"
os.environ["SLOW_TOOL_SECONDS"] = "0.0"

from durable_agents import db  # noqa: E402

APP_TABLES = [
    "crm_accounts",
    "crm_notes",
    "email_outbox",
    "idempotency_keys",
    "runs",
    "run_events",
    "token_usage",
    "approvals",
]
CHECKPOINT_TABLES = ["checkpoint_writes", "checkpoint_blobs", "checkpoints"]


@pytest.fixture(autouse=True)
def clean_state(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKSPACE_DIR", str(tmp_path / "workspace"))
    db.init_schema()
    for table in APP_TABLES:
        db.execute(f"TRUNCATE {table} CASCADE")
    for table in CHECKPOINT_TABLES:
        db.execute(f"DELETE FROM {table}")
    yield
