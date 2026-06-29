"""Router del endpoint de estimaciones (la "puerta" HTTP del servicio)."""

from fastapi import APIRouter, HTTPException

from app.prompts.loader import render_estimation_prompt
from app.schemas import EstimationRequest, EstimationResponse
from app.services.llm_service import complete

router = APIRouter()


@router.post("/estimate", response_model=EstimationResponse)
def estimate(request: EstimationRequest, prompt_version: str = "v1"):
    """
    Recibe un EstimationRequest tipado, renderiza el prompt (system + user) con
    Jinja2 segun la version pedida, llama al modelo con ambos mensajes separados,
    y devuelve el texto junto con la version de prompt usada.

    El query param opcional `?prompt_version=v2` permite cambiar de version sin
    tocar el resto del codigo.
    """
    try:
        system, user = render_estimation_prompt(request, version=prompt_version)
        text = complete(system, user)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Error al generar la estimacion: {exc}",
        )

    return EstimationResponse(text=text, prompt_version=prompt_version)
