"""The supervisor/worker state graph.

Control-flow guarantees live here, not in prompts:

- Every supervisor->worker super-step is checkpointed (durability).
- Gated tools structurally interrupt for human approval before executing.
- Mutating tools are wrapped in idempotency keys so a crash-replay never
  double-executes a side effect.
- Tool failures get bounded retries, then escalate to the supervisor, which
  may re-plan (bounded) or abort cleanly.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.errors import GraphInterrupt
from langgraph.graph import END, StateGraph
from langgraph.types import Command, interrupt
from pydantic import BaseModel, Field

from . import db
from .config import settings
from .failures import InjectedFailure, should_inject_failure
from .llm import get_chat_model, message_text, record_usage
from .logging_store import log_event
from .tools import (
    GATED_TOOLS,
    MUTATING_TOOLS,
    THREAD_SCOPED_TOOLS,
    WORKER_TOOLS,
    tool_by_name,
)

MAX_TOOL_ITERS = 6  # LLM<->tool round-trips per worker invocation


class RunState(TypedDict, total=False):
    goal: str
    results: list[dict]          # {worker, instruction, output, ok}
    current: dict | None         # {worker, instruction} being executed
    replans: int
    steps: int
    status: str
    summary: str


class Route(BaseModel):
    """Send the next single subtask to a worker."""

    worker: Literal["research", "files", "records"] = Field(
        description="research: search the corpus. files: write/read workspace files. "
        "records: CRM accounts, notes, emails."
    )
    instruction: str = Field(description="One clear subtask for the worker.")


class Finish(BaseModel):
    """Finish the run when every subtask has a result (or work is impossible)."""

    status: Literal["success", "aborted"]
    summary: str


class WorkerFailure(RuntimeError):
    """A worker tool exhausted its retries; escalate to the supervisor."""


SUPERVISOR_PROMPT = """ROLE=supervisor
You coordinate three workers to accomplish the user's goal:
- research: searches the internal document corpus.
- files: writes and reads files in the task workspace.
- records: manages CRM accounts, notes, and sends emails.

Rules:
- Split the goal into subtasks and dispatch them ONE at a time with `Route`.
- Goals often separate subtasks with ';'. Dispatch them in order.
- After every subtask has a WORKER RESULT, call `Finish` with status=success
  and a short summary. Do not re-dispatch work that already succeeded.
- If a worker FAILED, you may re-dispatch that subtask (possibly rephrased)
  or, if it keeps failing, call `Finish` with status=aborted and say why.
- Always call exactly one tool.
"""

WORKER_PROMPTS = {
    "research": "ROLE=research\nYou search the internal corpus. Use `search_corpus`, "
    "then answer with a concise summary of what you found (titles matter). ",
    "files": "ROLE=files\nYou manage workspace files. Use `write_file`/`read_file`. "
    "When asked to write findings or titles, include them verbatim in the file content. ",
    "records": "ROLE=records\nYou manage the CRM. Use the exact tool matching the "
    "instruction. Some actions require human approval; that is handled outside "
    "your control — just call the tool. ",
}
WORKER_SUFFIX = (
    "When the tool result answers the instruction, reply with a short 'DONE: ...' "
    "summary and no further tool calls. If a tool result starts with ERROR, you may "
    "retry once with corrected arguments, then report the error."
)


def _thread_id(config: RunnableConfig) -> str:
    return config["configurable"]["thread_id"]


# --------------------------------------------------------------------------
# Tool execution wrapper: idempotency -> approval gate -> inject -> retry
# --------------------------------------------------------------------------


def execute_tool_call(thread_id: str, worker: str, tool_call: dict) -> str:
    name = tool_call["name"]
    args: dict[str, Any] = dict(tool_call["args"] or {})
    if name in THREAD_SCOPED_TOOLS:
        args["thread_id"] = thread_id

    canonical = json.dumps(args, sort_keys=True, default=str)
    idem_key = hashlib.sha256(f"{thread_id}|{name}|{canonical}".encode()).hexdigest()

    # 1. Idempotency: if this exact mutation already ran in this thread
    #    (e.g. we crashed after the side effect), return the recorded result.
    if name in MUTATING_TOOLS:
        row = db.fetch_one("SELECT result FROM idempotency_keys WHERE key = %s", (idem_key,))
        if row is not None:
            log_event(thread_id, "tool_replayed", worker, tool=name, key=idem_key)
            return str(row["result"])

    # 2. Approval gate: park durably until a human decides. Structural — the
    #    side effect below is unreachable without an approved decision.
    if name in GATED_TOOLS:
        pending = db.fetch_one(
            "SELECT id FROM approvals WHERE thread_id = %s AND tool_name = %s"
            " AND decision IS NULL",
            (thread_id, name),
        )
        if pending is None:
            db.execute(
                "INSERT INTO approvals (thread_id, tool_name, tool_args) VALUES (%s, %s, %s)",
                (thread_id, name, db.jdump(args)),
            )
        log_event(thread_id, "interrupt", worker, tool=name, args=args)
        decision = interrupt(
            {"kind": "approval", "tool": name, "args": args, "worker": worker}
        )
        db.execute(
            "UPDATE approvals SET decision = %s, decided_by = %s, decided_at = now()"
            " WHERE thread_id = %s AND tool_name = %s AND decision IS NULL",
            (
                "approved" if decision.get("approved") else "denied",
                decision.get("by", "unknown"),
                thread_id,
                name,
            ),
        )
        log_event(thread_id, "approval", worker, tool=name, decision=decision)
        if not decision.get("approved"):
            return f"DENIED: a human rejected {name}; the action was NOT performed."

    # 3. Execute with deterministic failure injection and bounded retries.
    if settings().slow_tool_seconds > 0:
        import time

        time.sleep(settings().slow_tool_seconds)
    max_retries = settings().max_tool_retries
    attempt = 0
    while True:
        attempt += 1
        try:
            if should_inject_failure(thread_id, name, attempt):
                raise InjectedFailure(f"injected transient failure (attempt {attempt})")
            result = str(tool_by_name(name).invoke(args))
        except GraphInterrupt:
            raise  # never swallow the interrupt signal
        except Exception as exc:  # noqa: BLE001 — tool boundary
            log_event(
                thread_id, "tool_error", worker,
                tool=name, attempt=attempt, error=str(exc),
            )
            if attempt > max_retries:
                raise WorkerFailure(
                    f"{name} failed after {attempt} attempts: {exc}"
                ) from exc
            log_event(thread_id, "retry", worker, tool=name, next_attempt=attempt + 1)
            continue
        if name in MUTATING_TOOLS:
            db.execute(
                "INSERT INTO idempotency_keys (key, tool_name, result) VALUES (%s, %s, %s)"
                " ON CONFLICT (key) DO NOTHING",
                (idem_key, name, db.jdump(result)),
            )
        log_event(thread_id, "tool_result", worker, tool=name, result=result[:1000])
        return result


# --------------------------------------------------------------------------
# Nodes
# --------------------------------------------------------------------------


def supervisor_node(state: RunState, config: RunnableConfig) -> Command:
    thread_id = _thread_id(config)
    results = state.get("results", [])
    steps = state.get("steps", 0)
    replans = state.get("replans", 0)
    s = settings()

    # Hard guards against runaway loops — enforced in code, not prompts.
    if steps >= s.max_steps or replans > s.max_replans:
        reason = "step budget exhausted" if steps >= s.max_steps else "re-plan budget exhausted"
        log_event(thread_id, "status", "supervisor", status="aborted", reason=reason)
        return Command(goto=END, update={"status": "aborted", "summary": reason})

    messages: list[BaseMessage] = [
        SystemMessage(SUPERVISOR_PROMPT),
        HumanMessage(f"GOAL: {state['goal']}"),
    ]
    for r in results:
        tag = "WORKER RESULT" if r["ok"] else "WORKER FAILED"
        messages.append(HumanMessage(f"{tag} ({r['worker']}): {r['output']}"))

    model = get_chat_model()
    bind_kwargs: dict[str, Any] = {}
    if s.model_provider == "gemini":
        bind_kwargs["tool_choice"] = "any"
    ai: AIMessage = model.bind_tools([Route, Finish], **bind_kwargs).invoke(messages)
    record_usage(thread_id, "supervisor", ai)
    log_event(
        thread_id, "llm_call", "supervisor",
        tool_calls=[{"name": t["name"], "args": t["args"]} for t in ai.tool_calls],
        content=message_text(ai)[:500],
    )

    tool_call = ai.tool_calls[0] if ai.tool_calls else None
    name = (tool_call["name"] if tool_call else "finish").lower()

    if name == "finish" or tool_call is None:
        args = tool_call["args"] if tool_call else {}
        status = args.get("status", "success")
        summary = args.get("summary", message_text(ai))
        log_event(thread_id, "status", "supervisor", status=status)
        return Command(goto=END, update={"status": status, "summary": summary})

    args = tool_call["args"]
    new_replans = replans + 1 if (results and not results[-1]["ok"]) else replans
    return Command(
        goto="worker",
        update={
            "current": {"worker": args["worker"], "instruction": args["instruction"]},
            "steps": steps + 1,
            "replans": new_replans,
        },
    )


def worker_node(state: RunState, config: RunnableConfig) -> Command:
    thread_id = _thread_id(config)
    current = state["current"] or {}
    worker = current["worker"]
    instruction = current["instruction"]
    prior = state.get("results", [])

    context = "\n".join(
        f"{i + 1}. [{r['worker']}] {r['output'][:800]}" for i, r in enumerate(prior)
    ) or "(none)"
    messages: list[BaseMessage] = [
        SystemMessage(WORKER_PROMPTS[worker] + WORKER_SUFFIX),
        HumanMessage(f"INSTRUCTION: {instruction}\n\nCONTEXT:\n{context}"),
    ]

    model = get_chat_model().bind_tools(WORKER_TOOLS[worker])
    ok, output = True, ""
    try:
        for _ in range(MAX_TOOL_ITERS):
            ai: AIMessage = model.invoke(messages)
            record_usage(thread_id, worker, ai)
            log_event(
                thread_id, "llm_call", worker,
                tool_calls=[{"name": t["name"], "args": t["args"]} for t in ai.tool_calls],
                content=message_text(ai)[:500],
            )
            messages.append(ai)
            if not ai.tool_calls:
                output = message_text(ai)
                break
            allowed = {t.name for t in WORKER_TOOLS[worker]}
            for tc in ai.tool_calls:
                log_event(thread_id, "tool_call", worker, tool=tc["name"], args=tc["args"])
                if tc["name"] not in allowed:
                    # Structural containment: a worker can only run its own tools.
                    result = f"ERROR: tool {tc['name']!r} is not available to the {worker} worker"
                    log_event(thread_id, "tool_error", worker, tool=tc["name"], error=result)
                else:
                    result = execute_tool_call(thread_id, worker, tc)
                messages.append(ToolMessage(content=result, tool_call_id=tc["id"]))
        else:
            ok, output = False, f"worker exceeded {MAX_TOOL_ITERS} tool iterations"
    except GraphInterrupt:
        raise
    except WorkerFailure as exc:
        ok, output = False, str(exc)
        log_event(thread_id, "escalation", worker, error=str(exc))

    entry = {"worker": worker, "instruction": instruction, "output": output, "ok": ok}
    return Command(
        goto="supervisor",
        update={"results": prior + [entry], "current": None},
    )


def build_graph(checkpointer: Any = None):
    g = StateGraph(RunState)
    g.add_node("supervisor", supervisor_node)
    g.add_node("worker", worker_node)
    g.set_entry_point("supervisor")
    return g.compile(checkpointer=checkpointer)
