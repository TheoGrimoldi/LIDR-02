"""Punto de entrada de la aplicacion FastAPI."""

import structlog
from fastapi import FastAPI

from app.embedding_pipeline.router import router as embeddings_router
from app.embedding_pipeline.search import router as search_router
from app.routers import estimations, sessions

# Observabilidad: structlog emite los eventos (turn_observed) como JSON a stdout.
structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)

app = FastAPI(
    title="Estimador CAG",
    description=(
        "Genera estimaciones de software a partir de transcripciones de reuniones, "
        "usando arquitectura CAG (contexto estatico inyectado en el prompt)."
    ),
    version="0.1.0",
)

# Registramos el router de estimaciones bajo el prefijo /api/v1
app.include_router(estimations.router, prefix="/api/v1", tags=["estimations"])
app.include_router(sessions.router, prefix="/api/v1", tags=["sessions"])
app.include_router(embeddings_router, prefix="/embeddings", tags=["embeddings"])
app.include_router(search_router, tags=["search"])


@app.get("/health", tags=["health"])
def health():
    """Endpoint de salud: confirma que el servicio esta vivo."""
    return {"status": "ok"}
