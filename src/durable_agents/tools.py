"""Worker tools: research corpus search, file writing, and CRM mutations.

Tools are pure business logic. Cross-cutting control — approval gates,
idempotency, failure injection, retries — lives in the execution wrapper in
`graph.py`, so no tool (and no prompt) can bypass it.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from typing import Annotated

from langchain_core.tools import BaseTool, InjectedToolArg, tool

from . import db
from .config import REPO_ROOT, settings

# --------------------------------------------------------------------------
# Research worker
# --------------------------------------------------------------------------


@lru_cache(maxsize=1)
def _corpus() -> list[dict]:
    return json.loads((REPO_ROOT / "data" / "corpus.json").read_text())


@tool
def search_corpus(query: str) -> str:
    """Search the internal research corpus. Returns the top 3 matching
    documents as JSON with id, title, topic, and text."""
    words = set(re.findall(r"[a-z]+", query.lower()))
    scored = []
    for doc in _corpus():
        hay = f"{doc['title']} {doc['topic']} {doc['text']}".lower()
        score = sum(hay.count(w) for w in words if len(w) > 2)
        scored.append((score, doc))
    scored.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    top = [d for s, d in scored[:3] if s > 0]
    if not top:
        return json.dumps({"matches": [], "note": "no documents matched"})
    return json.dumps({"matches": top})


# --------------------------------------------------------------------------
# Files worker (writes inside a per-thread workspace dir)
# --------------------------------------------------------------------------


def workspace_for(thread_id: str) -> Path:
    root = settings().workspace_dir / thread_id
    root.mkdir(parents=True, exist_ok=True)
    return root


def _safe_path(thread_id: str, path: str) -> Path:
    clean = Path(path.strip().lstrip("/"))
    if ".." in clean.parts:
        raise ValueError("path may not contain '..'")
    return workspace_for(thread_id) / clean


@tool
def write_file(path: str, content: str, thread_id: Annotated[str, InjectedToolArg] = "") -> str:
    """Write a text file into the task workspace. Overwrites if it exists."""
    target = _safe_path(thread_id, path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)
    return f"wrote {len(content)} bytes to {path}"


@tool
def read_file(path: str, thread_id: Annotated[str, InjectedToolArg] = "") -> str:
    """Read a text file from the task workspace."""
    target = _safe_path(thread_id, path)
    if not target.exists():
        return f"ERROR: file not found: {path}"
    return target.read_text()


# --------------------------------------------------------------------------
# Records worker (CRM mutations — gated/idempotent via the wrapper)
# --------------------------------------------------------------------------


@tool
def create_account(name: str, status: str = "prospect") -> str:
    """Create a CRM account with the given name and status."""
    db.execute(
        "INSERT INTO crm_accounts (name, status) VALUES (%s, %s)"
        " ON CONFLICT (name) DO NOTHING",
        (name, status),
    )
    row = db.fetch_one("SELECT id, name, status FROM crm_accounts WHERE name = %s", (name,))
    return f"account ready: id={row['id']} name={row['name']} status={row['status']}"


@tool
def update_account_status(name: str, status: str) -> str:
    """Update the status of an existing CRM account."""
    row = db.fetch_one("SELECT id FROM crm_accounts WHERE name = %s", (name,))
    if row is None:
        return f"ERROR: no account named {name!r}"
    db.execute(
        "UPDATE crm_accounts SET status = %s, updated_at = now() WHERE name = %s",
        (status, name),
    )
    return f"account {name} status set to {status}"


@tool
def add_note(account: str, body: str) -> str:
    """Attach a note to a CRM account."""
    db.execute("INSERT INTO crm_notes (account, body) VALUES (%s, %s)", (account, body))
    return f"note added to {account}"


@tool
def send_email(recipient: str, subject: str, body: str) -> str:
    """Send an email (lands in the durable outbox, not a real SMTP server)."""
    db.execute(
        "INSERT INTO email_outbox (recipient, subject, body) VALUES (%s, %s, %s)",
        (recipient, subject, body),
    )
    return f"email sent to {recipient} with subject {subject!r}"


# --------------------------------------------------------------------------
# Registry
# --------------------------------------------------------------------------

WORKER_TOOLS: dict[str, list[BaseTool]] = {
    "research": [search_corpus],
    "files": [write_file, read_file],
    "records": [create_account, update_account_status, add_note, send_email],
}

# Human approval required before these run. Enforced structurally in the
# execution wrapper — a model cannot talk its way past the gate.
GATED_TOOLS: frozenset[str] = frozenset({"send_email", "update_account_status"})

# Side-effecting tools protected by idempotency keys for safe crash-replay.
MUTATING_TOOLS: frozenset[str] = frozenset(
    {"create_account", "update_account_status", "add_note", "send_email"}
)

# Tools that receive the thread_id as a hidden argument (not model-visible).
THREAD_SCOPED_TOOLS: frozenset[str] = frozenset({"write_file", "read_file"})

WORKER_NAMES = tuple(WORKER_TOOLS)


def tool_by_name(name: str) -> BaseTool:
    for tools in WORKER_TOOLS.values():
        for t in tools:
            if t.name == name:
                return t
    raise KeyError(name)
