"""Central configuration, loaded from environment / .env."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPO_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    model_provider: str = field(
        default_factory=lambda: os.environ.get("MODEL_PROVIDER", "ollama")
    )
    gemini_model: str = field(
        default_factory=lambda: os.environ.get("GEMINI_MODEL", "gemini-flash-latest")
    )
    google_api_key: str = field(
        default_factory=lambda: os.environ.get("GOOGLE_API_KEY", "")
    )
    ollama_model: str = field(
        default_factory=lambda: os.environ.get("OLLAMA_MODEL", "gemma4:31b-it-qat")
    )
    ollama_base_url: str = field(
        default_factory=lambda: os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
    )
    ollama_num_ctx: int = field(
        default_factory=lambda: int(os.environ.get("OLLAMA_NUM_CTX", "32768"))
    )
    postgres_url: str = field(
        default_factory=lambda: os.environ.get(
            "POSTGRES_URL",
            "postgresql://durable:durable@127.0.0.1:5433/durable_agents",
        )
    )
    # Directory where the files worker writes task artifacts (per-thread subdirs).
    workspace_dir: Path = field(
        default_factory=lambda: Path(
            os.environ.get("WORKSPACE_DIR", str(REPO_ROOT / "workspace"))
        )
    )
    # Failure-injection rate for tools marked injectable (0.0 disables).
    failure_injection_rate: float = field(
        default_factory=lambda: float(os.environ.get("FAILURE_INJECTION_RATE", "0.0"))
    )
    # Artificial delay before each tool execution (seconds). Used by the
    # crash-resume demo to widen the window for kill -9.
    slow_tool_seconds: float = field(
        default_factory=lambda: float(os.environ.get("SLOW_TOOL_SECONDS", "0.0"))
    )
    # Bounded retries per worker tool call before escalating to the supervisor.
    max_tool_retries: int = field(
        default_factory=lambda: int(os.environ.get("MAX_TOOL_RETRIES", "2"))
    )
    # Bounded supervisor re-plans per run before aborting cleanly.
    max_replans: int = field(
        default_factory=lambda: int(os.environ.get("MAX_REPLANS", "2"))
    )
    # Hard cap on supervisor->worker routing steps per run (runaway protection).
    max_steps: int = field(
        default_factory=lambda: int(os.environ.get("MAX_STEPS", "20"))
    )


def settings() -> Settings:
    return Settings()
