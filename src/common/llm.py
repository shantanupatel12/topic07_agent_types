"""Model access with usage accounting. Default provider is offline (no key needed)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from src.common import offline

PRICE_IN, PRICE_OUT = 0.15, 0.60  # USD per 1M tokens, gpt-4o-mini


def provider() -> str:
    value = os.getenv("LLM_PROVIDER", "offline").lower()
    if value not in {"openai", "offline"}:
        raise ValueError("LLM_PROVIDER must be 'openai' or 'offline'")
    return value


def model_name() -> str:
    return os.getenv("CHAT_MODEL", "gpt-4o-mini") if provider() == "openai" else "offline-simulator"


@dataclass
class Meter:
    """Tokens spent by one agent run."""

    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def usd(self) -> float:
        return (self.prompt_tokens * PRICE_IN + self.completion_tokens * PRICE_OUT) / 1e6


@lru_cache(maxsize=1)
def client() -> Any:
    from openai import OpenAI

    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY is not set")
    return OpenAI(timeout=60, max_retries=5)


def ask(role: str, system: str, user: str, meter: Meter, *, json_mode: bool = False,
        sim_seed: int = 0) -> str:
    """`role` and `sim_seed` steer the offline simulator only."""
    meter.calls += 1
    if provider() == "offline":
        out = offline.respond(role, user, sim_seed)
        # Rough size estimate: offline tokens and cost are SIMULATED.
        meter.prompt_tokens += (len(system) + len(user)) // 4
        meter.completion_tokens += len(out) // 4 + 1
        return out
    extra = {"response_format": {"type": "json_object"}} if json_mode else {}
    r = client().chat.completions.create(
        model=model_name(), temperature=0,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}], **extra)
    meter.prompt_tokens += r.usage.prompt_tokens
    meter.completion_tokens += r.usage.completion_tokens
    return r.choices[0].message.content or ""
