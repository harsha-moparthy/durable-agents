"""Durable Agents: supervisor/worker multi-agent system with durable state.

Crash-resumable via Postgres checkpoints, human approval gates on risky
tools, bounded retry/escalation on worker failures, and full run logging.
"""

__version__ = "0.1.0"
