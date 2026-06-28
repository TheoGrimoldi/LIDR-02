"""Router del endpoint de estimaciones (la "puerta" HTTP del servicio)."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.llm_service import generate_estimation

router = APIRouter()


class EstimationRequest(BaseModel):
    """Lo que recibe el endpoint."""
    transcription: str = Field(
        ...,
        min_length=1,
        description="Texto de la transcripcion de la reunion a estimar.",
    )


class EstimationResponse(BaseModel):
    """Lo que devuelve el endpoint."""
    estimation: str
    model: str
    provider: str
    input_tokens: int | None = None
    output_tokens: int | None = None


@router.post("/estimate", response_model=EstimationResponse)
def estimate(request: EstimationRequest):
    try:
        result = generate_estimation(request.transcription)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Error al generar la estimacion: {exc}",
        )
    return result
