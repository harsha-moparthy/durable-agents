# Durable Agents

**A supervisor/worker multi-agent system on LangGraph with crash-proof state, human approval gates, and a statistically honest evaluation suite.**

> Suggested GitHub repo name: `durable-agents`

---

## Why this project exists

Companies now chain multiple AI agents together to do real work — one agent plans, others execute. Two things break this in production:

1. **Agents crash mid-task.** A process restart, a deploy, an OOM — and the run is gone, along with any partial work. Demos survive one happy path; production needs *resumability*.
2. **Some actions are too risky to run unattended.** Sending an email, mutating a customer record, issuing a refund — these need a human to say *yes* before they happen, and the system must pause indefinitely and resume cleanly afterwards.

Most multi-agent examples online ignore both problems. This project treats them as the whole point: the engineering goal is a system that is **resumable and controllable**, not a demo that works once.

## What it does

- A **supervisor agent** decomposes a user goal into subtasks and routes them to **worker agents**, each equipped with tools (research/search, file writing, and mutations against a stand-in CRM database).
- Every step of every run is **checkpointed to Postgres**. Kill the process with `kill -9` at any point, restart it with the same thread ID, and the run resumes at the exact step it died on — no lost work, no duplicated side effects.
- Designated **risky tools** (anything that mutates state or "sends" something) are wrapped in **approval gates**: the graph interrupts, the pending action is parked durably in Postgres, and a human approves or denies it — seconds or days later — before the run continues.
- **Worker failures are expected, not exceptional.** Tools fail (including deliberately injected failures); workers get bounded retries; repeated failure escalates to the supervisor, which re-plans or re-routes.
- Every run is **fully logged**: messages, tool inputs/outputs, token counts, and cost per run.
- A **30-task evaluation suite** with programmatic success checkers runs each task 5 times and reports success rates with per-task cost — because a single run of a nondeterministic system proves nothing.

## Success criteria (from the project spec)

| # | Criterion | Evidence |
|---|-----------|----------|
| 1 | Mid-run process kill resumes to the exact step | Scripted crash-resume demonstration (`kill -9` at randomized points) |
| 2 | Human-approval interrupts work end-to-end | Approval-gate demo: interrupt → durable park → approve/deny → resume |
| 3 | Worker failure detection with retries and escalation | Injected-failure runs with logged retry/escalation traces |
| 4 | Statistically meaningful quality report | 30-task suite × 5 runs: success-rate table with confidence and cost per task |

## Architecture

```
                       ┌─────────────────────────────┐
 user goal ──────────▶ │         Supervisor          │
                       │  (plan, route, re-plan on   │
                       │      worker escalation)     │
                       └──────┬──────────┬───────────┘
                              │          │
                 ┌────────────┘          └────────────┐
                 ▼                                    ▼
        ┌────────────────┐                  ┌──────────────────┐
        │ Research Worker │                 │  Records Worker  │
        │ (search tools,  │                 │ (CRM mutations — │
        │  read-only)     │                 │  APPROVAL-GATED) │
        └────────────────┘                  └──────────────────┘
                 │                                    │
                 ▼                                    ▼
        ┌─────────────────────────────────────────────────────┐
        │            LangGraph runtime + PostgresSaver         │
        │   every super-step checkpointed; interrupts parked   │
        └─────────────────────────────────────────────────────┘
                              │
                              ▼
        ┌─────────────────────────────────────────────────────┐
        │   Postgres: checkpoints · run logs · token/cost      │
        │             ledger · approval queue                  │
        └─────────────────────────────────────────────────────┘
```

Key design decisions:

- **Checkpointing is LangGraph's native `PostgresSaver`**, one checkpoint per super-step, keyed by `thread_id`. Resume = re-invoke with the same `thread_id`.
- **Idempotent side effects.** A resumed step must not double-execute a mutation. Mutating tools take client-generated idempotency keys recorded in the same Postgres instance, so replay after a crash is safe. This is the subtle part and gets its own write-up.
- **Approval gates use `interrupt()`** before risky tool nodes. Enforcement lives in the graph structure, not in the prompt — a model cannot talk its way past a gate.
- **Failure policy is explicit**: N retries with backoff per worker tool call, then escalation to the supervisor with the failure context, which may re-plan, re-route, or abort with a clean terminal state.

## Tech stack

| Component | Choice | Notes |
|-----------|--------|-------|
| Agent framework | LangGraph (Python) | State graph, checkpointing, interrupts |
| Checkpointer | `langgraph-checkpoint-postgres` | Durable state, survives process death |
| Database | Postgres 16 (Docker) | Checkpoints, logs, cost ledger, approval queue, stand-in CRM |
| LLM (default) | Gemini Flash via `langchain-google-genai` | Free-tier API key; solid tool calling |
| LLM (local dev) | Ollama (`qwen3` / `llama3.1`) | Free, offline, fast iteration loop |
| Approval UX | Small FastAPI service + CLI | List pending interrupts, approve/deny, resume |
| Evaluation | Custom harness | 30 tasks × 5 runs, programmatic checkers, cost accounting |

The model is switchable via a single `MODEL_PROVIDER` env var — the durability and control machinery is model-agnostic by design.

## Repository layout (planned)

```
durable-agents/
├── README.md
├── pyproject.toml
├── docker-compose.yml          # Postgres 16
├── .env.example
├── src/durable_agents/
│   ├── graph.py                # supervisor/worker state graph
│   ├── supervisor.py           # planning, routing, escalation handling
│   ├── workers/
│   │   ├── research.py         # read-only tools
│   │   ├── files.py            # file-writing tools
│   │   └── records.py          # CRM mutations (approval-gated, idempotent)
│   ├── checkpointing.py        # PostgresSaver wiring, thread management
│   ├── approvals.py            # interrupt handling, approval queue
│   ├── idempotency.py          # idempotency-key store for mutating tools
│   ├── failures.py             # retry/escalation policy, failure injection
│   ├── logging_store.py        # run logs, token & cost ledger
│   └── llm.py                  # provider switch (gemini | ollama)
├── approval_ui/                # FastAPI approve/deny service + CLI
├── evals/
│   ├── tasks/                  # 30 task definitions + checkers
│   ├── run_suite.py            # n=5 runs per task, report generation
│   └── checkers.py             # programmatic success verification
├── demos/
│   ├── crash_resume.sh         # kill -9 at random point, resume, verify
│   └── approval_gate.sh        # end-to-end interrupt/approve demo
└── tests/
```

## Quickstart (once scaffolded)

```bash
# 1. Postgres
docker compose up -d

# 2. Environment
cp .env.example .env            # add your GOOGLE_API_KEY (or use ollama)

# 3. Install
uv sync                         # or: pip install -e .

# 4. Run a goal
python -m durable_agents run "Research topic X and file a summary record"

# 5. Kill it mid-run, then resume
python -m durable_agents resume <thread-id>

# 6. Approve pending actions
python -m durable_agents approvals list
python -m durable_agents approvals approve <interrupt-id>

# 7. Full evaluation suite
python -m evals.run_suite --runs 5
```

## Deliverables

1. **Crash-resume demonstration** — scripted, reproducible, with randomized kill points.
2. **Approval-gate demonstration** — end-to-end, including a multi-hour park between interrupt and approval.
3. **Success-rate table** — 30 tasks × 5 runs with per-task success rate, token usage, and dollar cost.
4. **Write-up** — the idempotency design for safe replay, and the failure taxonomy observed during the suite.

## Roadmap

- [ ] M1 — Skeleton graph: supervisor + 2 workers, mock tools, in-memory checkpointer
- [ ] M2 — Postgres checkpointing + crash-resume demo + idempotency keys
- [ ] M3 — Approval gates (`interrupt()`) + approval service/CLI
- [ ] M4 — Failure injection, retry/escalation policy
- [ ] M5 — 30-task suite, run logging, cost ledger, final report

## Honesty note

Every number reported by this project (success rates, costs, resume behavior) is produced by scripts in this repository that anyone can re-run. Nondeterminism is handled by repeated runs, not by cherry-picking good ones.
