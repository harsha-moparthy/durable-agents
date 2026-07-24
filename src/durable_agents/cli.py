"""CLI: run goals, resume runs, and decide approvals.

    durable-agents run "Research the corpus for 'battery recycling'; ..."
    durable-agents resume <thread-id>
    durable-agents approvals list
    durable-agents approvals approve <thread-id> [--by NAME]
    durable-agents approvals deny <thread-id> [--by NAME]
    durable-agents show <thread-id>
"""

from __future__ import annotations

import json

import typer
from rich.console import Console
from rich.table import Table

from . import db, runner
from .logging_store import run_cost

app = typer.Typer(no_args_is_help=True, add_completion=False)
approvals_app = typer.Typer(no_args_is_help=True)
app.add_typer(approvals_app, name="approvals", help="List and decide pending approvals.")
console = Console()


def _print_outcome(result: dict) -> None:
    if result["status"] == "interrupted":
        console.print(f"[yellow]PAUSED[/] thread={result['thread_id']}")
        console.print(f"  waiting for approval: {json.dumps(result['pending'], default=str)}")
        console.print(
            f"  decide with: durable-agents approvals approve {result['thread_id']}"
        )
        return
    color = {"success": "green", "aborted": "red", "failed": "red"}.get(result["status"], "white")
    console.print(f"[{color}]{result['status'].upper()}[/] thread={result['thread_id']}")
    if result.get("summary"):
        console.print(f"  summary: {result['summary']}")
    cost = result.get("cost", {})
    if cost:
        console.print(
            f"  llm_calls={cost['llm_calls']} tokens={cost['input_tokens']}in/"
            f"{cost['output_tokens']}out cost=${float(cost['cost_usd']):.6f}"
        )


@app.command()
def run(goal: str, thread_id: str = typer.Option(None), task_id: str = typer.Option(None)) -> None:
    """Start a new run for GOAL."""
    _print_outcome(runner.start(goal, thread_id=thread_id, task_id=task_id))


@app.command()
def resume(thread_id: str) -> None:
    """Resume a run from its last checkpoint (crash recovery)."""
    _print_outcome(runner.resume(thread_id))


@app.command()
def show(thread_id: str) -> None:
    """Show run status, cost, and event log for a thread."""
    db.init_schema()
    run_row = db.fetch_one("SELECT * FROM runs WHERE thread_id = %s", (thread_id,))
    if run_row is None:
        console.print(f"[red]no run with thread_id {thread_id}[/]")
        raise typer.Exit(1)
    console.print(dict(run_row))
    console.print(run_cost(thread_id))
    table = Table("id", "ts", "kind", "node", "payload")
    for e in db.fetch_all(
        "SELECT id, ts, kind, node, payload FROM run_events WHERE thread_id = %s ORDER BY id",
        (thread_id,),
    ):
        table.add_row(
            str(e["id"]), e["ts"].strftime("%H:%M:%S"), e["kind"], e["node"] or "",
            json.dumps(e["payload"], default=str)[:110],
        )
    console.print(table)


@approvals_app.command("list")
def approvals_list() -> None:
    """List pending approvals."""
    db.init_schema()
    rows = db.fetch_all(
        "SELECT id, thread_id, tool_name, tool_args, requested_at FROM approvals"
        " WHERE decision IS NULL ORDER BY id"
    )
    if not rows:
        console.print("no pending approvals")
        return
    table = Table("thread_id", "tool", "args", "requested_at")
    for r in rows:
        table.add_row(
            r["thread_id"], r["tool_name"],
            json.dumps(r["tool_args"], default=str)[:80],
            r["requested_at"].strftime("%Y-%m-%d %H:%M:%S"),
        )
    console.print(table)


def _decide(thread_id: str, approved: bool, by: str) -> None:
    pending = db.fetch_one(
        "SELECT id FROM approvals WHERE thread_id = %s AND decision IS NULL", (thread_id,)
    )
    if pending is None:
        console.print(f"[red]no pending approval for thread {thread_id}[/]")
        raise typer.Exit(1)
    _print_outcome(runner.resume(thread_id, decision={"approved": approved, "by": by}))


@approvals_app.command()
def approve(thread_id: str, by: str = typer.Option("cli-user")) -> None:
    """Approve the pending action and resume the run."""
    _decide(thread_id, True, by)


@approvals_app.command()
def deny(thread_id: str, by: str = typer.Option("cli-user")) -> None:
    """Deny the pending action and resume the run (action is skipped)."""
    _decide(thread_id, False, by)


if __name__ == "__main__":
    app()
