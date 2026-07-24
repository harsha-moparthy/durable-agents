#!/usr/bin/env bash
# Approval-gate demonstration.
#
# Run A: a gated action (send_email) parks the run durably; a separate
#        process approves it; the email is sent and the run completes.
# Run B: the same gated action is denied; the run completes WITHOUT the
#        side effect.
set -uo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
PY=.venv/bin/python
CLI=.venv/bin/durable-agents
export MODEL_PROVIDER=fake

TS="$(date +%s)"
TID_A="gate-approve-$TS"
TID_B="gate-deny-$TS"
RCPT="ops-$TS@example.com"

echo "=== Run A: start a run that needs approval ==="
"$CLI" run --thread-id "$TID_A" \
  "send an email to '$RCPT' with subject 'Quarterly summary' and body 'Numbers attached'"

echo "=== Run A: pending approvals (from a separate process) ==="
"$CLI" approvals list

echo "=== Run A: approve and resume ==="
"$CLI" approvals approve "$TID_A" --by demo-human

echo "=== Run B: same action, this time DENY ==="
"$CLI" run --thread-id "$TID_B" \
  "send an email to 'blocked-$RCPT' with subject 'Should not send' and body 'x'" > /dev/null
"$CLI" approvals deny "$TID_B" --by demo-human

echo "=== Verify outcomes ==="
"$PY" - "$TID_A" "$TID_B" "$RCPT" <<'EOF'
import sys
from durable_agents import db
tid_a, tid_b, rcpt = sys.argv[1], sys.argv[2], sys.argv[3]
sent = db.fetch_all("SELECT 1 FROM email_outbox WHERE recipient = %s", (rcpt,))
blocked = db.fetch_all("SELECT 1 FROM email_outbox WHERE recipient = %s", (f"blocked-{rcpt}",))
a = db.fetch_one("SELECT decision, decided_by FROM approvals WHERE thread_id = %s", (tid_a,))
b = db.fetch_one("SELECT decision FROM approvals WHERE thread_id = %s", (tid_b,))
ra = db.fetch_one("SELECT status FROM runs WHERE thread_id = %s", (tid_a,))
rb = db.fetch_one("SELECT status FROM runs WHERE thread_id = %s", (tid_b,))
checks = {
    "approved email sent exactly once": len(sent) == 1,
    "denied email never sent": len(blocked) == 0,
    "run A decision recorded as approved": a and a["decision"] == "approved",
    "run B decision recorded as denied": b and b["decision"] == "denied",
    "both runs completed": ra["status"] == "success" and rb["status"] == "success",
}
for name, ok in checks.items():
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
sys.exit(0 if all(checks.values()) else 1)
EOF
STATUS=$?
[ $STATUS -eq 0 ] && echo "=== APPROVAL-GATE DEMO PASSED ===" || echo "=== DEMO FAILED ==="
exit $STATUS
