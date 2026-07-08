"""
Embedder que invoca text-embedding-3-small de OpenAI.

- embed_one(text): un texto -> un vector (para el CLI compare.py).
- embed_many(chunks): en BATCHES (no una llamada por chunk), con reintento
  exponencial simple ante RateLimitError.
"""

import time

import structlog
from openai import OpenAI, RateLimitError

from app.config import settings
from app.embedding_pipeline.schemas import Chunk, EmbeddedChunk

log = structlog.get_logger()

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSIONS = 1536
# Precio de text-embedding-3-small (USD por 1M de tokens de entrada). Cambia con el tiempo.
PRICE_PER_1M_TOKENS_USD = 0.02
BATCH_SIZE = 100


class OpenAIEmbedder:
    def __init__(self):
        self._client = OpenAI(api_key=settings.openai_api_key)

    def embed_one(self, text: str) -> list[float]:
        response = self._client.embeddings.create(model=EMBEDDING_MODEL, input=[text])
        return response.data[0].embedding

    def embed_many(self, chunks: list[Chunk]) -> list[EmbeddedChunk]:
        embedded: list[EmbeddedChunk] = []
        for start in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[start:start + BATCH_SIZE]
            vectors = self._embed_batch([c.text for c in batch])
            for chunk, vector in zip(batch, vectors):
                embedded.append(EmbeddedChunk(**chunk.model_dump(), embedding=vector))
        return embedded

    def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        delay = 1
        for attempt in range(3):
            try:
                started = time.perf_counter()
                response = self._client.embeddings.create(model=EMBEDDING_MODEL, input=texts)
                latency_ms = (time.perf_counter() - started) * 1000.0
                log.info(
                    "embedding_batch_completed",
                    chunks=len(texts),
                    tokens=response.usage.total_tokens,
                    latency_ms=round(latency_ms, 1),
                )
                return [item.embedding for item in response.data]
            except RateLimitError:
                if attempt == 2:
                    raise
                time.sleep(delay)
                delay *= 2  # 1s, 2s, 4s
