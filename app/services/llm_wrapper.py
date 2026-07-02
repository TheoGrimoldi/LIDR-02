"""
Wrapper LLM observable.

Cada llamada devuelve, además del texto, las métricas que el stress test necesita:
latencia, tokens de entrada/salida, costo estimado, modelo y proveedor. Es la
pieza que convierte al LLM en algo medible turno a turno.
"""

import time
from dataclasses import dataclass

from anthropic import Anthropic

from app.config import settings

# Precios en USD por 1M de tokens (revisar en la doc del proveedor).
MODEL_COSTS = {
    "claude-haiku-4-5-20251001": {"input": 1.00, "output": 5.00},
}


@dataclass
class LLMResult:
    text: str
    latency_ms: float
    tokens_in: int
    tokens_out: int
    cost_usd: float
    model: str
    provider: str


def call_messages(system: str, messages: list[dict]) -> LLMResult:
    """Llama al modelo con un array de mensajes y mide la llamada."""
    client = Anthropic(api_key=settings.anthropic_api_key)

    start = time.perf_counter()
    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=settings.max_tokens,
        temperature=settings.temperature,
        system=system,
        messages=messages,
    )
    latency_ms = (time.perf_counter() - start) * 1000.0

    tokens_in = response.usage.input_tokens
    tokens_out = response.usage.output_tokens
    prices = MODEL_COSTS.get(settings.anthropic_model, {"input": 0.0, "output": 0.0})
    cost_usd = (tokens_in / 1_000_000) * prices["input"] + (tokens_out / 1_000_000) * prices["output"]

    return LLMResult(
        text=response.content[0].text,
        latency_ms=latency_ms,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        cost_usd=cost_usd,
        model=response.model,
        provider="anthropic",
    )
