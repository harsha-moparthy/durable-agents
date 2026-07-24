#!/usr/bin/env bash
# Crash-resume demonstration.
#
# Starts a 4-subtask run with slowed-down tools, kills the process with
# SIGKILL mid-run, proves work stopped partway, resumes from the Postgres
# checkpoint in a NEW process, and verifies:
#   1. the run completes successfully,
#   2. every side effect happened exactly once (no duplication from replay).
#
# Usage: demos/crash_resume.sh [kill_after_seconds]
set -uo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
PY=.venv/bin/python
CLI=.venv/bin/durable-agents
export MODEL_PROVIDER=fake
export SLOW_TOOL_SECONDS=1.5

KILL_AFTER="${1:-5}"
TS="$(date +%s)"
TID="crash-demo-$TS"
ACCT="FleetPick-$TS"
GOAL="research the corpus for 'warehouse robotics'; write a file named 'robots.md'; create a crm account named '$ACCT' with status 'prospect'; add a note to account '$ACCT' saying 'sourced from corpus research'"

echo "=== 1. start run $TID (tools slowed to ${SLOW_TOOL_SECONDS}s) ==="
"$CLI" run --thread-id "$TID" "$GOAL" > /tmp/crash_demo_run.log 2>&1 &
RUN_PID=$!
sleep "$KILL_AFTER"

echo "=== 2. kill -9 the process at t=${KILL_AFTER}s ==="
kill -9 "$RUN_PID" 2>/dev/null || true
wait "$RUN_PID" 2>/dev/null
echo "process $RUN_PID killed"

echo "=== 3. state at crash time ==="
"$PY" - "$TID" "$ACCT" <<'EOF'
import sys
from durable_agents import db, runner
tid, acct = sys.argv[1], sys.argv[2]
snap = runner.state_snapshot(tid)
results = snap.values.get("results", [])
print(f"checkpointed worker results so far: {len(results)}")
for r in results:
    print(f"  - [{r['worker']}] ok={r['ok']}: {r['output'][:70]}")
acc = db.fetch_one("SELECT 1 FROM crm_accounts WHERE name = %s", (acct,))
note = db.fetch_one("SELECT 1 FROM crm_notes WHERE account = %s", (acct,))
print(f"account created yet: {bool(acc)}; note created yet: {bool(note)}")
if len(results) >= 4:
    print("NOTE: run finished before the kill; use a smaller kill_after_seconds")
EOF

echo "=== 4. resume in a NEW process ==="
unset SLOW_TOOL_SECONDS
"$CLI" resume "$TID"

echo "=== 5. verify completion and exactly-once side effects ==="
"$PY" - "$TID" "$ACCT" <<'EOF'
import sys
from durable_agents import db
from durable_agents.config import settings
tid, acct = sys.argv[1], sys.argv[2]
run = db.fetch_one("SELECT status FROM runs WHERE thread_id = %s", (tid,))
accounts = db.fetch_all("SELECT 1 FROM crm_accounts WHERE name = %s", (acct,))
notes = db.fetch_all("SELECT 1 FROM crm_notes WHERE account = %s", (acct,))
f = settings().workspace_dir / tid / "robots.md"
replays = db.fetch_all(
    "SELECT 1 FROM run_events WHERE thread_id = %s AND kind = 'tool_replayed'", (tid,))
checks = {
    "run status == success": run and run["status"] == "success",
    "exactly one account row": len(accounts) == 1,
    "exactly one note row": len(notes) == 1,
    "file written": f.exists(),
}
for name, ok in checks.items():
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
print(f"  info: idempotent replays intercepted: {len(replays)}")
sys.exit(0 if all(checks.values()) else 1)
EOF
STATUS=$?
[ $STATUS -eq 0 ] && echo "=== CRASH-RESUME DEMO PASSED ===" || echo "=== DEMO FAILED ==="
exit $STATUS
