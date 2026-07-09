"""
Modelos de datos del pipeline de embeddings (Pydantic v2).

Contrato: presupuestos JSON -> chunks -> chunks vectorizados.
"""

from typing import Literal

from pydantic import BaseModel, Field

# Universo cerrado de sectores (validacion explicita).
Sector = Literal["finance", "ecommerce", "healthcare", "industrial", "other"]


class BudgetComponent(BaseModel):
    component_id: str
    name: str
    description: str
    tech_stack: list[str] = Field(default_factory=list)
    estimated_hours: int
    complexity: str
    dependencies: list[str] = Field(default_factory=list)


class ClientMetadata(BaseModel):
    name: str
    sector: Sector
    country: str


class Budget(BaseModel):
    budget_id: str
    client_metadata: ClientMetadata
    project_summary: str
    main_technology: str
    year: int
    total_estimated_hours: int
    components: list[BudgetComponent]


class Chunk(BaseModel):
    """Fragmento listo para embeber."""
    chunk_id: str
    text: str
    metadata: dict            # campos filtrables (NO se embeden)
    token_count: int


class EmbeddedChunk(Chunk):
    """Chunk + su vector de embedding."""
    embedding: list[float]


class IngestRequest(BaseModel):
    budgets: list[Budget]


class IngestResponse(BaseModel):
    chunks: list[EmbeddedChunk]
    stats: dict               # total_budgets, total_chunks, total_tokens, estimated_cost_usd


# --- Contratos de la sesion 8 (persistencia + busqueda) ---

class IngestDocumentRequest(BaseModel):
    """Un documento a ingestar = un presupuesto (content = su JSON completo)."""
    source_path: str
    document_type: str
    content: dict


class IngestDocumentResponse(BaseModel):
    document_id: int
    chunks_created: int
    embedding_dimension: int
    ingestion_time_ms: int


class SearchRequest(BaseModel):
    query: str
    k: int = 5


class SearchResultItem(BaseModel):
    chunk_id: int
    document_id: int
    chunk_type: str
    content: str
    distance: float
    metadata: dict


class SearchResponse(BaseModel):
    query: str
    k: int
    search_time_ms: int
    results: list[SearchResultItem]
