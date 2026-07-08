"""Router del pipeline de embeddings: POST /embeddings/ingest."""

import structlog
from fastapi import APIRouter, HTTPException

from app.embedding_pipeline.chunker import JSONStructuralChunker
from app.embedding_pipeline.embedder import PRICE_PER_1M_TOKENS_USD, OpenAIEmbedder
from app.embedding_pipeline.schemas import IngestRequest, IngestResponse

router = APIRouter()
log = structlog.get_logger()

_chunker = JSONStructuralChunker()


@router.post("/ingest", response_model=IngestResponse)
def ingest(request: IngestRequest):
    """Recibe presupuestos, los parte en chunks, los vectoriza y devuelve todo + stats."""
    chunks = _chunker.chunk(request.budgets)

    try:
        embedder = OpenAIEmbedder()
        embedded = embedder.embed_many(chunks)
    except Exception as exc:  # error de la API de embeddings
        log.error("embeddings_ingest_failed", error=str(exc))
        raise HTTPException(status_code=500, detail="Error generando embeddings")

    total_tokens = sum(c.token_count for c in chunks)
    stats = {
        "total_budgets": len(request.budgets),
        "total_chunks": len(embedded),
        "total_tokens": total_tokens,
        "estimated_cost_usd": round(total_tokens / 1_000_000 * PRICE_PER_1M_TOKENS_USD, 6),
    }
    return IngestResponse(chunks=embedded, stats=stats)
