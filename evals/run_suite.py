"""Run the evaluation suite: N runs per task, auto-approving gated actions.

    python -m evals.run_suite --runs 5                    # full suite
    python -m evals.run_suite --runs 1 --tasks rf-battery,g-email
    python -m evals.run_suite --provider gemini --runs 1 --sleep 15

Reports land in evals/results/<provider>-<timestamp>/ as report.md and
report.json. A run succeeds only if it reaches its expected terminal state
AND every programmatic check passes. Nondeterminism is handled by repeated
runs, never by rerunning failures.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

MAX_APPROVALS_PER_RUN = 8


def substitute(text: str, run_token: str) -> str:
    return text.replace("{run}", run_token)


def run_once(task, run_idx: int, sleep_between_calls: float = 0.0) -> dict:
    from durable_agents import runner

    from .checkers import check

    run_token = f"{task.id}-r{run_idx}-{uuid.uuid4().hex[:6]}"
    thread_id = f"eval-{run_token}"
    goal = substitute(task.goal, run_token)

    started = time.monotonic()
    result = runner.start(goal, thread_id=thread_id, task_id=task.id)
    approvals = 0
    while result["status"] == "interrupted" and approvals < MAX_APPROVALS_PER_RUN:
        approvals += 1
        result = runner.resume(
            thread_id, decision={"approved": True, "by": "eval-harness"}
        )
    wall_seconds = time.monotonic() - started

    status = result["status"]
    status_ok = status == task.expect or (
        task.expect == "finished" and status in ("success", "aborted")
    )
    check_results = [
        (ok, desc)
        for ok, desc in (
            check(thread_id, {k: substitute(v, run_token) if isinstance(v, str) else v
                              for k, v in spec.items()})
            for spec in task.checks
        )
    ]
    success = status_ok and all(ok for ok, _ in check_results)

    cost = result.get("cost") or {}
    return {
        "task": task.id,
        "run": run_idx,
        "thread_id": thread_id,
        "status": status,
        "status_ok": status_ok,
        "checks": [{"ok": ok, "desc": desc} for ok, desc in check_results],
        "success": success,
        "approvals": approvals,
        "wall_seconds": round(wall_seconds, 2),
        "llm_calls": int(cost.get("llm_calls", 0)),
        "input_tokens": int(cost.get("input_tokens", 0)),
        "output_tokens": int(cost.get("output_tokens", 0)),
        "cost_usd": float(cost.get("cost_usd", 0)),
    }


def render_report(provider: str, model: str, runs_per_task: int, rows: list[dict]) -> str:
    by_task: dict[str, list[dict]] = {}
    for r in rows:
        by_task.setdefault(r["task"], []).append(r)

    lines = [
        "# Durable Agents — Evaluation Report",
        "",
        f"- provider: **{provider}** (model: `{model}`)",
        f"- runs per task: **{runs_per_task}**",
        f"- generated: {datetime.now(UTC).isoformat(timespec='seconds')}",
        "- success rule: expected terminal state AND all programmatic checks pass",
        "",
        ("| task | success | statuses | approvals | mean llm calls | mean tokens (in/out) |"
         " mean cost/run | mean wall s |"),
        "|---|---|---|---|---|---|---|---|",
    ]
    total_success = total_runs = 0
    total_cost = 0.0
    for task_id, task_rows in by_task.items():
        n = len(task_rows)
        wins = sum(r["success"] for r in task_rows)
        total_success += wins
        total_runs += n
        total_cost += sum(r["cost_usd"] for r in task_rows)
        statuses = ",".join(sorted({r["status"] for r in task_rows}))
        approvals = sum(r["approvals"] for r in task_rows)
        def mean(key: str, rows_=task_rows) -> float:
            return statistics.mean(r[key] for r in rows_)
        lines.append(
            f"| {task_id} | {wins}/{n} | {statuses} | {approvals} | {mean('llm_calls'):.1f} "
            f"| {mean('input_tokens'):.0f}/{mean('output_tokens'):.0f} "
            f"| ${mean('cost_usd'):.6f} | {mean('wall_seconds'):.1f} |"
        )
    pct = 100 * total_success / max(total_runs, 1)
    lines += [
        "",
        (f"**Overall: {total_success}/{total_runs} runs succeeded ({pct:.1f}%). "
         f"Total list-price cost: ${total_cost:.4f}.**"),
        "",
        "Failures (if any):",
    ]
    failures = [r for r in rows if not r["success"]]
    if not failures:
        lines.append("- none")
    for r in failures:
        failed_checks = [c["desc"] for c in r["checks"] if not c["ok"]]
        reason = f"status={r['status']}" if not r["status_ok"] else f"checks: {failed_checks}"
        lines.append(f"- {r['task']} run {r['run']} ({r['thread_id']}): {reason}")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--tasks", type=str, default="", help="comma-separated task ids")
    parser.add_argument("--provider", type=str, default=os.environ.get("MODEL_PROVIDER", "fake"))
    parser.add_argument("--sleep", type=float, default=0.0, help="seconds between runs")
    args = parser.parse_args()

    os.environ["MODEL_PROVIDER"] = args.provider

    from durable_agents.llm import model_name

    from .tasks import TASK_INDEX, TASKS

    tasks = TASKS if not args.tasks else [TASK_INDEX[t] for t in args.tasks.split(",")]
    model = model_name()

    rows: list[dict] = []
    for task in tasks:
        for i in range(1, args.runs + 1):
            row = run_once(task, i)
            rows.append(row)
            mark = "ok " if row["success"] else "FAIL"
            print(
                f"[{mark}] {task.id} run {i}/{args.runs} status={row['status']} "
                f"llm_calls={row['llm_calls']} cost=${row['cost_usd']:.6f} "
                f"wall={row['wall_seconds']}s",
                flush=True,
            )
            if args.sleep:
                time.sleep(args.sleep)

    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    out_dir = Path(__file__).parent / "results" / f"{args.provider}-{stamp}"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.json").write_text(json.dumps(rows, indent=2))
    (out_dir / "report.md").write_text(render_report(args.provider, model, args.runs, rows))
    print(f"\nreport written to {out_dir}/report.md")


if __name__ == "__main__":
    main()
