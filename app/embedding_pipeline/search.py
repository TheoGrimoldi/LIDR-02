"""Endpoint de busqueda semantica: POST /search (distancia coseno vía pgvector)."""

import time

import structlog
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ChunkRow
from app.db.session import get_session
from app.embedding_pipeline.embedder import OpenAIEmbedder
from app.embedding_pipeline.schemas import SearchRequest, SearchResponse, SearchResultItem

router = APIRouter()
log = structlog.get_logger()


@router.post("/search", response_model=SearchResponse)
async def search(
    request: SearchRequest,
    session: AsyncSession = Depends(get_session),
):
    """Embeba la query y devuelve los k chunks mas cercanos por distancia coseno."""
    started = time.perf_counter()

    query_vector = OpenAIEmbedder().embed_one(request.query)

    # cosine_distance -> operador <=> de pgvector (sin indice: sequential scan)
    distance = ChunkRow.embedding.cosine_distance(query_vector)
    stmt = (
        select(
            ChunkRow.id,
            ChunkRow.document_id,
            ChunkRow.chunk_type,
            ChunkRow.content,
            ChunkRow.chunk_metadata.label("metadata"),
            distance.label("distance"),
        )
        .order_by(distance)
        .limit(request.k)
    )
    rows = (await session.execute(stmt)).all()

    results = [
        SearchResultItem(
            chunk_id=row.id,
            document_id=row.document_id,
            chunk_type=row.chunk_type,
            content=row.content,
            distance=round(float(row.distance), 4),
            metadata=row.metadata,
        )
        for row in rows
    ]
    return SearchResponse(
        query=request.query,
        k=request.k,
        search_time_ms=int((time.perf_counter() - started) * 1000),
        results=results,
    )
