#!/usr/bin/env bash
# Project-local Postgres without Docker (macOS, Homebrew postgresql@16).
# Data lives in ./pgdata inside the repo; server listens on 127.0.0.1:5433.
# Usage: scripts/pg_local.sh {start|stop|status|init}
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PGDATA="$REPO_ROOT/pgdata"
PGBIN="$(brew --prefix postgresql@16)/bin"
PORT=5433
LOG="$PGDATA/server.log"

init() {
  if [ -d "$PGDATA" ]; then
    echo "pgdata already exists at $PGDATA"
    return 0
  fi
  "$PGBIN/initdb" -D "$PGDATA" -U durable --auth=trust >/dev/null
  echo "initialized $PGDATA"
}

start() {
  init
  if "$PGBIN/pg_ctl" -D "$PGDATA" status >/dev/null 2>&1; then
    echo "already running"
  else
    "$PGBIN/pg_ctl" -D "$PGDATA" -l "$LOG" -o "-p $PORT -c listen_addresses=127.0.0.1" start
  fi
  # Create the database if missing.
  "$PGBIN/psql" -h 127.0.0.1 -p "$PORT" -U durable -d postgres -tc \
    "SELECT 1 FROM pg_database WHERE datname='durable_agents'" | grep -q 1 || \
    "$PGBIN/createdb" -h 127.0.0.1 -p "$PORT" -U durable durable_agents
  echo "postgres ready on 127.0.0.1:$PORT (db: durable_agents)"
}

stop() {
  "$PGBIN/pg_ctl" -D "$PGDATA" stop -m fast
}

status() {
  "$PGBIN/pg_ctl" -D "$PGDATA" status
}

case "${1:-start}" in
  start) start ;;
  stop) stop ;;
  status) status ;;
  init) init ;;
  *) echo "usage: $0 {start|stop|status|init}"; exit 1 ;;
esac
