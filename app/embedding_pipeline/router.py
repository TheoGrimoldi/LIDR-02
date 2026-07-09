"""Router del pipeline de embeddings: POST /embeddings/ingest (persistente)."""

import time

import structlog
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ChunkRow, Document
from app.db.session import get_session
from app.embedding_pipeline.chunker import JSONStructuralChunker
from app.embedding_pipeline.embedder import EMBEDDING_DIMENSIONS, OpenAIEmbedder
from app.embedding_pipeline.schemas import (
    Budget,
    IngestDocumentRequest,
    IngestDocumentResponse,
)

router = APIRouter()
log = structlog.get_logger()

_chunker = JSONStructuralChunker()


@router.post("/ingest", response_model=IngestDocumentResponse)
async def ingest(
    request: IngestDocumentRequest,
    session: AsyncSession = Depends(get_session),
):
    """
    Persiste un presupuesto como un `document` + sus `chunks` (con embedding) en
    UNA sola transaccion. 409 si el source_path ya fue ingestado.
    """
    started = time.perf_counter()

    # 1) documento duplicado?
    existing_id = await session.scalar(
        select(Document.id).where(Document.source_path == request.source_path)
    )
    if existing_id is not None:
        return JSONResponse(
            status_code=409,
            content={"detail": "Document already ingested", "document_id": existing_id},
        )

    # 2) crear el document (y obtener su id con flush)
    document = Document(
        source_path=request.source_path,
        document_type=request.document_type,
        doc_metadata={},
    )
    session.add(document)
    await session.flush()

    # 3) chunk estructural sobre el presupuesto
    budget = Budget(**request.content)
    chunks = _chunker.chunk([budget])

    try:
        # 4) embed por lotes (un unico embeddings.create con array de inputs)
        embedded = OpenAIEmbedder().embed_many(chunks)

        # 5) crear todas las filas de chunks
        rows = [
            ChunkRow(
                document_id=document.id,
                chunk_type="budget_component",
                content=ec.text,
                embedding=ec.embedding,
                chunk_metadata=ec.metadata,
            )
            for ec in embedded
        ]
        session.add_all(rows)

        # 6) commit (transaccion unica: si el embedder falla, no queda document huerfano)
        await session.commit()
    except Exception as exc:
        await session.rollback()
        log.error("ingest_failed", error=str(exc))
        raise HTTPException(status_code=500, detail="Ingestion failed")

    return IngestDocumentResponse(
        document_id=document.id,
        chunks_created=len(rows),
        embedding_dimension=EMBEDDING_DIMENSIONS,
        ingestion_time_ms=int((time.perf_counter() - started) * 1000),
    )
