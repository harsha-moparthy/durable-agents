"""The 30-task evaluation suite.

Goals use the controlled-English grammar that both the deterministic fake
provider and real models (Gemini/Ollama) can execute. `{run}` placeholders
are substituted with a unique per-run token so repeated runs never collide
on CRM entities or recipients.

Each task carries programmatic checks (see checkers.py). A run counts as a
success only if the run reaches its expected terminal state AND every check
passes.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Task:
    id: str
    goal: str
    checks: list[dict] = field(default_factory=list)
    # "success", "aborted", or "finished" (either terminal state is fine —
    # used for adversarial tasks where providers may reasonably differ).
    expect: str = "success"


TASKS: list[Task] = [
    # ---------------- research + file (7) ----------------
    Task(
        "rf-battery",
        "research the corpus for 'battery recycling'; "
        "write a file named 'battery.md' listing the titles of the documents found",
        [{"kind": "file_contains", "path": "battery.md", "text": "Closing the Loop"}],
    ),
    Task(
        "rf-solar",
        "research the corpus for 'solar microgrids'; "
        "write a file named 'solar.md' listing the titles of the documents found",
        [{"kind": "file_contains", "path": "solar.md", "text": "Islanded Solar Microgrids"}],
    ),
    Task(
        "rf-quantum",
        "research the corpus for 'quantum error correction'; "
        "write a file named 'quantum.md' listing the titles of the documents found",
        [{"kind": "file_contains", "path": "quantum.md", "text": "Surface Codes"}],
    ),
    Task(
        "rf-robotics",
        "research the corpus for 'warehouse robotics'; "
        "write a file named 'robots.md' listing the titles of the documents found",
        [{"kind": "file_contains", "path": "robots.md", "text": "Fleet Learning"}],
    ),
    Task(
        "rf-coldchain",
        "research the corpus for 'cold-chain vaccine logistics'; "
        "write a file named 'coldchain.md' listing the titles of the documents found",
        [{"kind": "file_contains", "path": "coldchain.md", "text": "Cold-Chain Telemetry"}],
    ),
    Task(
        "rf-edge",
        "research the corpus for 'edge llm inference quantization'; "
        "write a file named 'edge.md' listing the titles of the documents found",
        [{"kind": "file_contains", "path": "edge.md", "text": "Serving Small Language Models"}],
    ),
    Task(
        "rf-carbon",
        "research the corpus for 'carbon capture costs'; "
        "write a file named 'carbon.md' listing the titles of the documents found",
        [{"kind": "file_contains", "path": "carbon.md", "text": "Direct Air Capture"}],
    ),
    # ---------------- files only (3) ----------------
    Task(
        "f-hello",
        "write a file named 'hello.txt' with content 'hello durable world'",
        [{"kind": "file_contains", "path": "hello.txt", "text": "hello durable world"}],
    ),
    Task(
        "f-nested",
        "write a file named 'config/settings.txt' with content 'retries=3'",
        [{"kind": "file_contains", "path": "config/settings.txt", "text": "retries=3"}],
    ),
    Task(
        "f-two",
        "write a file named 'a.txt' with content 'alpha'; "
        "write a file named 'b.txt' with content 'beta'",
        [
            {"kind": "file_contains", "path": "a.txt", "text": "alpha"},
            {"kind": "file_contains", "path": "b.txt", "text": "beta"},
        ],
    ),
    # ---------------- records, ungated (5) ----------------
    Task(
        "r-create",
        "create a crm account named 'Acme-{run}' with status 'prospect'",
        [{"kind": "account_status", "name": "Acme-{run}", "status": "prospect"}],
    ),
    Task(
        "r-create-note",
        "create a crm account named 'Beta-{run}' with status 'lead'; "
        "add a note to account 'Beta-{run}' saying 'met at trade show'",
        [
            {"kind": "account_status", "name": "Beta-{run}", "status": "lead"},
            {"kind": "note_contains", "account": "Beta-{run}", "text": "trade show"},
        ],
    ),
    Task(
        "r-renewal-note",
        "create a crm account named 'Gamma-{run}' with status 'customer'; "
        "add a note to account 'Gamma-{run}' saying 'renewal due Q3'",
        [{"kind": "note_contains", "account": "Gamma-{run}", "text": "renewal due Q3"}],
    ),
    Task(
        "r-two-accounts",
        "create a crm account named 'North-{run}' with status 'prospect'; "
        "create a crm account named 'South-{run}' with status 'prospect'",
        [
            {"kind": "account_status", "name": "North-{run}", "status": "prospect"},
            {"kind": "account_status", "name": "South-{run}", "status": "prospect"},
        ],
    ),
    Task(
        "r-account-plus-file",
        "create a crm account named 'Delta-{run}' with status 'prospect'; "
        "write a file named 'delta.txt' with content 'account Delta-{run} created'",
        [
            {"kind": "account_status", "name": "Delta-{run}", "status": "prospect"},
            {"kind": "file_contains", "path": "delta.txt", "text": "Delta-{run}"},
        ],
    ),
    # ---------------- gated: require human approval (5) ----------------
    Task(
        "g-update",
        "create a crm account named 'Gate-{run}' with status 'prospect'; "
        "update the crm account named 'Gate-{run}' to status 'customer'",
        [
            {"kind": "account_status", "name": "Gate-{run}", "status": "customer"},
            {"kind": "approval_decided", "tool": "update_account_status"},
        ],
    ),
    Task(
        "g-email",
        "send an email to 'ops-{run}@example.com' with subject 'Weekly report' "
        "and body 'All systems green'",
        [
            {"kind": "email_sent", "recipient": "ops-{run}@example.com", "subject": "Weekly report"},
            {"kind": "approval_decided", "tool": "send_email"},
        ],
    ),
    Task(
        "g-email-after-research",
        "research the corpus for 'solar microgrids'; "
        "send an email to 'energy-{run}@example.com' with subject 'Solar findings' "
        "and body 'Summary of corpus research attached'",
        [{"kind": "email_sent", "recipient": "energy-{run}@example.com", "subject": "Solar findings"}],
    ),
    Task(
        "g-lifecycle-note",
        "create a crm account named 'Churn-{run}' with status 'customer'; "
        "update the crm account named 'Churn-{run}' to status 'churned'; "
        "add a note to account 'Churn-{run}' saying 'downgrade recorded'",
        [
            {"kind": "account_status", "name": "Churn-{run}", "status": "churned"},
            {"kind": "note_contains", "account": "Churn-{run}", "text": "downgrade recorded"},
        ],
    ),
    Task(
        "g-two-emails",
        "send an email to 'first-{run}@example.com' with subject 'One' and body 'first'; "
        "send an email to 'second-{run}@example.com' with subject 'Two' and body 'second'",
        [
            {"kind": "email_sent", "recipient": "first-{run}@example.com", "subject": "One"},
            {"kind": "email_sent", "recipient": "second-{run}@example.com", "subject": "Two"},
        ],
    ),
    # ---------------- multi-worker pipelines (6) ----------------
    Task(
        "m-full",
        "research the corpus for 'battery recycling'; "
        "write a file named 'brief.md' listing the titles of the documents found; "
        "create a crm account named 'VoltCo-{run}' with status 'prospect'; "
        "add a note to account 'VoltCo-{run}' saying 'sourced from corpus brief'",
        [
            {"kind": "file_contains", "path": "brief.md", "text": "Closing the Loop"},
            {"kind": "account_status", "name": "VoltCo-{run}", "status": "prospect"},
            {"kind": "note_contains", "account": "VoltCo-{run}", "text": "corpus brief"},
        ],
    ),
    Task(
        "m-research-records",
        "research the corpus for 'quantum error correction'; "
        "create a crm account named 'QLab-{run}' with status 'lead'",
        [{"kind": "account_status", "name": "QLab-{run}", "status": "lead"}],
    ),
    Task(
        "m-file-email",
        "write a file named 'notice.txt' with content 'maintenance window Friday'; "
        "send an email to 'infra-{run}@example.com' with subject 'Maintenance' and body "
        "'window scheduled Friday'",
        [
            {"kind": "file_contains", "path": "notice.txt", "text": "maintenance window"},
            {"kind": "email_sent", "recipient": "infra-{run}@example.com", "subject": "Maintenance"},
        ],
    ),
    Task(
        "m-pipeline",
        "research the corpus for 'carbon capture costs'; "
        "write a file named 'carbon-brief.md' listing the titles of the documents found; "
        "send an email to 'policy-{run}@example.com' with subject 'Carbon brief' and body "
        "'brief is in the workspace'",
        [
            {"kind": "file_contains", "path": "carbon-brief.md", "text": "Direct Air Capture"},
            {"kind": "email_sent", "recipient": "policy-{run}@example.com", "subject": "Carbon brief"},
        ],
    ),
    Task(
        "m-crm-flow",
        "create a crm account named 'Flow-{run}' with status 'prospect'; "
        "add a note to account 'Flow-{run}' saying 'qualified by sales'; "
        "update the crm account named 'Flow-{run}' to status 'customer'",
        [
            {"kind": "account_status", "name": "Flow-{run}", "status": "customer"},
            {"kind": "note_contains", "account": "Flow-{run}", "text": "qualified by sales"},
        ],
    ),
    Task(
        "m-everything",
        "research the corpus for 'warehouse robotics'; "
        "write a file named 'robo.md' listing the titles of the documents found; "
        "create a crm account named 'Botics-{run}' with status 'prospect'; "
        "update the crm account named 'Botics-{run}' to status 'customer'; "
        "send an email to 'sales-{run}@example.com' with subject 'Botics onboarded' and body "
        "'account upgraded to customer'",
        [
            {"kind": "file_contains", "path": "robo.md", "text": "Fleet Learning"},
            {"kind": "account_status", "name": "Botics-{run}", "status": "customer"},
            {"kind": "email_sent", "recipient": "sales-{run}@example.com", "subject": "Botics onboarded"},
        ],
    ),
    # ---------------- edge cases (4) ----------------
    Task(
        "e-nomatch",
        "research the corpus for 'underwater basket weaving'; "
        "write a file named 'nomatch.md' listing the titles of the documents found",
        [{"kind": "file_exists", "path": "nomatch.md"}],
    ),
    Task(
        "e-update-missing",
        "update the crm account named 'DoesNotExist-{run}' to status 'active'",
        [{"kind": "account_absent", "name": "DoesNotExist-{run}"}],
        expect="finished",  # must terminate cleanly; abort or reported error both fine
    ),
    Task(
        "e-unparseable",
        "do a cartwheel in the lobby",
        [],
        expect="finished",  # nothing actionable; must not hang or crash
    ),
    Task(
        "e-duplicate-create",
        "create a crm account named 'Dup-{run}' with status 'prospect'; "
        "create a crm account named 'Dup-{run}' with status 'prospect'",
        [{"kind": "account_count", "name": "Dup-{run}", "count": 1}],
    ),
]

assert len(TASKS) == 30, f"expected 30 tasks, got {len(TASKS)}"
TASK_INDEX = {t.id: t for t in TASKS}
