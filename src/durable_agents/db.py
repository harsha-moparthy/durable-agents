"""Postgres access: connection pool, schema init, and small query helpers."""

from __future__ import annotations

import json
from importlib.resources import files
from typing import Any

from psycopg import Connection
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import settings

_pool: ConnectionPool | None = None


def pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            settings().postgres_url,
            min_size=1,
            max_size=8,
            kwargs={"autocommit": True, "row_factory": dict_row},
            open=True,
        )
    return _pool


def init_schema() -> None:
    sql = (files("durable_agents") / "schema.sql").read_text()
    with pool().connection() as conn:
        conn.execute(sql)


def execute(query: str, params: tuple | None = None) -> None:
    with pool().connection() as conn:
        conn.execute(query, params)


def fetch_all(query: str, params: tuple | None = None) -> list[dict[str, Any]]:
    with pool().connection() as conn:
        return conn.execute(query, params).fetchall()


def fetch_one(query: str, params: tuple | None = None) -> dict[str, Any] | None:
    with pool().connection() as conn:
        return conn.execute(query, params).fetchone()


def jdump(obj: Any) -> str:
    """JSON-serialize for JSONB params, tolerating non-serializable values."""
    return json.dumps(obj, default=str)


def raw_connection() -> Connection:
    """A dedicated (non-pool) connection, e.g. for the LangGraph checkpointer."""
    return Connection.connect(settings().postgres_url, autocommit=True)
