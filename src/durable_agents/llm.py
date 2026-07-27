"""LLM provider layer: gemini | ollama | fake, plus token/cost accounting.

The durability machinery (checkpoints, interrupts, idempotency, retries) is
model-agnostic. The `fake` provider is a deterministic rule-driven model that
emits real tool calls, so every durability code path can be exercised offline
and reproducibly in tests and demos.
"""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage

from . import db
from .config import settings

# List prices per 1M tokens (input, output), USD. Used for the cost ledger;
# free-tier usage costs $0 out of pocket, but we account at list price so the
# reported cost-per-task numbers are meaningful.
PRICES_PER_MTOK: dict[str, tuple[float, float]] = {
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-2.5-flash-lite": (0.10, 0.40),
    "gemini-2.0-flash": (0.10, 0.40),
    # Assumed equal to 2.5-flash list price until Google publishes otherwise;
    # the report labels cost as list-price accounting, so update here if needed.
    "gemini-3.5-flash": (0.30, 2.50),
    "gemini-flash-latest": (0.30, 2.50),
    "gemini-3.5-flash-lite": (0.10, 0.40),
}


def message_text(message: AIMessage) -> str:
    """Extract plain text from a message whose content may be a block list."""
    content = message.content
    if isinstance(content, str):
        return content
    parts: list[str] = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict) and block.get("type") == "text":
            parts.append(block.get("text", ""))
    return "".join(parts)


def get_chat_model() -> BaseChatModel:
    s = settings()
    if s.model_provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=s.gemini_model,
            api_key=s.google_api_key,
            temperature=0,
            max_retries=6,  # free-tier 429s: retry with backoff
        )
    if s.model_provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=s.ollama_model,
            base_url=s.ollama_base_url,
            num_ctx=s.ollama_num_ctx,
            temperature=0,
        )
    if s.model_provider == "fake":
        from .fake import FakeAgentModel

        return FakeAgentModel()
    raise ValueError(f"Unknown MODEL_PROVIDER: {s.model_provider!r}")


def model_name() -> str:
    s = settings()
    return {
        "gemini": s.gemini_model,
        "ollama": s.ollama_model,
        "fake": "fake-deterministic",
    }.get(s.model_provider, s.model_provider)


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    inp, out = PRICES_PER_MTOK.get(model, (0.0, 0.0))
    return (input_tokens * inp + output_tokens * out) / 1_000_000


def record_usage(thread_id: str, node: str, message: AIMessage) -> None:
    """Persist token usage + list-price cost for one LLM call."""
    usage = getattr(message, "usage_metadata", None) or {}
    input_tokens = int(usage.get("input_tokens", 0) or 0)
    output_tokens = int(usage.get("output_tokens", 0) or 0)
    model = model_name()
    db.execute(
        "INSERT INTO token_usage (thread_id, node, model, input_tokens, output_tokens, cost_usd)"
        " VALUES (%s, %s, %s, %s, %s, %s)",
        (
            thread_id,
            node,
            model,
            input_tokens,
            output_tokens,
            cost_usd(model, input_tokens, output_tokens),
        ),
    )
