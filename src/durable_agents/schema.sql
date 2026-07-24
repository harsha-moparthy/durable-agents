-- Application schema. LangGraph's PostgresSaver manages its own checkpoint
-- tables separately (checkpoints, checkpoint_blobs, checkpoint_writes).

-- ============ Stand-in CRM (the "real system" workers mutate) ============
CREATE TABLE IF NOT EXISTS crm_accounts (
    id          BIGSERIAL PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    status      TEXT NOT NULL DEFAULT 'prospect',
    owner       TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS crm_notes (
    id          BIGSERIAL PRIMARY KEY,
    account     TEXT NOT NULL,
    body        TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- "Sent" emails land here instead of an SMTP server.
CREATE TABLE IF NOT EXISTS email_outbox (
    id          BIGSERIAL PRIMARY KEY,
    recipient   TEXT NOT NULL,
    subject     TEXT NOT NULL,
    body        TEXT NOT NULL,
    sent_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============ Idempotency: safe replay of mutating tools ============
-- A mutating tool call records its idempotency key + result BEFORE returning.
-- On crash-resume replay, the same key short-circuits to the recorded result
-- instead of re-executing the side effect.
CREATE TABLE IF NOT EXISTS idempotency_keys (
    key         TEXT PRIMARY KEY,
    tool_name   TEXT NOT NULL,
    result      JSONB NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============ Run logging & cost ledger ============
CREATE TABLE IF NOT EXISTS runs (
    thread_id   TEXT PRIMARY KEY,
    goal        TEXT NOT NULL,
    task_id     TEXT,            -- eval-suite task id, if applicable
    provider    TEXT NOT NULL,
    model       TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'running',  -- running|succeeded|failed|aborted|interrupted
    started_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS run_events (
    id          BIGSERIAL PRIMARY KEY,
    thread_id   TEXT NOT NULL,
    ts          TIMESTAMPTZ NOT NULL DEFAULT now(),
    kind        TEXT NOT NULL,   -- llm_call|tool_call|tool_result|tool_error|retry|escalation|interrupt|approval|resume|status
    node        TEXT,            -- supervisor|research|files|records
    payload     JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS run_events_thread_idx ON run_events (thread_id, id);

CREATE TABLE IF NOT EXISTS token_usage (
    id             BIGSERIAL PRIMARY KEY,
    thread_id      TEXT NOT NULL,
    ts             TIMESTAMPTZ NOT NULL DEFAULT now(),
    node           TEXT,
    model          TEXT NOT NULL,
    input_tokens   BIGINT NOT NULL DEFAULT 0,
    output_tokens  BIGINT NOT NULL DEFAULT 0,
    cost_usd       NUMERIC(12, 8) NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS token_usage_thread_idx ON token_usage (thread_id);

-- ============ Approval queue (durable human-in-the-loop metadata) ============
-- The authoritative parked state lives in LangGraph checkpoints; this table
-- is the queryable index of pending/decided approvals for the CLI/API.
CREATE TABLE IF NOT EXISTS approvals (
    id           BIGSERIAL PRIMARY KEY,
    thread_id    TEXT NOT NULL,
    tool_name    TEXT NOT NULL,
    tool_args    JSONB NOT NULL,
    requested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    decided_at   TIMESTAMPTZ,
    decision     TEXT,            -- approved|denied (NULL while pending)
    decided_by   TEXT
);
CREATE INDEX IF NOT EXISTS approvals_pending_idx ON approvals (thread_id) WHERE decision IS NULL;
