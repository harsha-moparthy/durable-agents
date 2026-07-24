"""Deterministic fake chat model for offline testing of durability machinery.

It plays both roles in the graph, dispatching on role markers in the system
message:

- ROLE=supervisor: splits the goal into ';'-separated clauses, routes each
  clause to the right worker via the `route` tool, and calls `finish` when
  every clause has a result.
- ROLE=<worker>: parses its instruction clause with regexes and emits the
  corresponding tool call; after a successful ToolMessage it answers
  "DONE: ...". If the tool errored, it re-requests the same call (the graph
  enforces bounded retries).

The task goals in `evals/tasks/` are written in a controlled-English grammar
this model can parse; real models (Gemini/Ollama) read the same goals as
plain English. No randomness anywhere: identical inputs produce identical
outputs, which is what makes crash-resume tests reproducible.
"""

from __future__ import annotations

import json
import re
from typing import Any

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, SystemMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

# --------------------------------------------------------------------------
# Controlled-English clause parsing
# --------------------------------------------------------------------------

_PATTERNS: list[tuple[str, str, list[str]]] = [
    # (regex, tool_name, arg names in group order)
    (r"(?:research|search) the corpus for '([^']+)'", "search_corpus", ["query"]),
    (r"write a file named '([^']+)' with content '([^']+)'", "write_file", ["path", "content"]),
    (r"write a file named '([^']+)'", "write_file", ["path"]),  # content from context
    (
        r"create a crm account named '([^']+)' with status '([^']+)'",
        "create_account",
        ["name", "status"],
    ),
    (
        r"update the crm account named '([^']+)' to status '([^']+)'",
        "update_account_status",
        ["name", "status"],
    ),
    (r"add a note to account '([^']+)' saying '([^']+)'", "add_note", ["account", "body"]),
    (
        r"send an email to '([^']+)' with subject '([^']+)' and body '([^']+)'",
        "send_email",
        ["recipient", "subject", "body"],
    ),
]

# Order matters: specific action verbs before topical words like "corpus",
# which can appear inside note/email bodies.
_WORKER_KEYWORDS: list[tuple[str, str]] = [
    ("add a note", "records"),
    ("send an email", "records"),
    ("crm account", "records"),
    ("write a file", "files"),
    ("corpus", "research"),
]


def split_clauses(goal: str) -> list[str]:
    return [c.strip() for c in goal.split(";") if c.strip()]


def classify_clause(clause: str) -> str:
    lower = clause.lower()
    for keyword, worker in _WORKER_KEYWORDS:
        if keyword in lower:
            return worker
    return "research"


def parse_clause(clause: str) -> tuple[str, dict[str, str]] | None:
    lower = clause.lower()
    for pattern, tool, arg_names in _PATTERNS:
        m = re.search(pattern, lower)
        if m:
            # Re-extract from the original string to preserve case.
            m2 = re.search(pattern, clause, flags=re.IGNORECASE)
            groups = m2.groups() if m2 else m.groups()
            return tool, dict(zip(arg_names, groups))
    return None


# --------------------------------------------------------------------------
# The model
# --------------------------------------------------------------------------


def _text(msg: BaseMessage) -> str:
    return msg.content if isinstance(msg.content, str) else json.dumps(msg.content)


def _usage(n_in: int = 50, n_out: int = 20) -> dict[str, int]:
    return {"input_tokens": n_in, "output_tokens": n_out, "total_tokens": n_in + n_out}


class FakeAgentModel(BaseChatModel):
    """Rule-driven stand-in for a tool-calling LLM. Fully deterministic."""

    @property
    def _llm_type(self) -> str:
        return "fake-agent-model"

    def bind_tools(self, tools: Any, **kwargs: Any) -> Any:  # noqa: ANN401
        return self.bind(tools=tools, **kwargs)

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        system = next((m for m in messages if isinstance(m, SystemMessage)), None)
        role_match = re.search(r"ROLE=(\w+)", _text(system) if system else "")
        role = role_match.group(1) if role_match else "supervisor"

        if role == "supervisor":
            ai = self._supervise(messages)
        else:
            ai = self._work(messages)
        return ChatResult(generations=[ChatGeneration(message=ai)])

    # ---------------- supervisor ----------------

    def _supervise(self, messages: list[BaseMessage]) -> AIMessage:
        goal = ""
        results: list[str] = []
        failed_last = False
        for m in messages:
            text = _text(m)
            if text.startswith("GOAL:"):
                goal = text[len("GOAL:") :].strip()
            elif text.startswith("WORKER RESULT"):
                results.append(text)
                failed_last = False
            elif text.startswith("WORKER FAILED"):
                failed_last = True

        clauses = split_clauses(goal)
        done = len(results)
        call_id = f"call_{len(messages)}"

        if done >= len(clauses) and not failed_last:
            summary = " | ".join(r.splitlines()[0] for r in results) or "no work performed"
            return AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "finish",
                        "args": {"status": "success", "summary": summary},
                        "id": call_id,
                    }
                ],
                usage_metadata=_usage(),
            )

        clause = clauses[min(done, len(clauses) - 1)]
        return AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "route",
                    "args": {"worker": classify_clause(clause), "instruction": clause},
                    "id": call_id,
                }
            ],
            usage_metadata=_usage(),
        )

    # ---------------- workers ----------------

    def _work(self, messages: list[BaseMessage]) -> AIMessage:
        instruction = ""
        context = ""
        for m in messages:
            text = _text(m)
            if text.startswith("INSTRUCTION:"):
                body = text[len("INSTRUCTION:") :]
                if "\n\nCONTEXT:" in body:
                    instruction, context = body.split("\n\nCONTEXT:", 1)
                else:
                    instruction = body
                instruction = instruction.strip()
                context = context.strip()

        tool_messages = [m for m in messages if isinstance(m, ToolMessage)]
        call_id = f"call_{len(messages)}"

        if tool_messages:
            last = _text(tool_messages[-1])
            if not last.startswith("ERROR"):
                return AIMessage(content=f"DONE: {last[:500]}", usage_metadata=_usage())
            # Tool errored: deterministically re-request the same call.

        parsed = parse_clause(instruction)
        if parsed is None:
            return AIMessage(
                content="DONE: no actionable instruction found", usage_metadata=_usage()
            )
        tool, args = parsed
        if tool == "write_file" and "content" not in args:
            args["content"] = context or instruction
        return AIMessage(
            content="",
            tool_calls=[{"name": tool, "args": args, "id": call_id}],
            usage_metadata=_usage(),
        )
