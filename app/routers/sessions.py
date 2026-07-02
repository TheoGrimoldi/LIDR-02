"""
Router de sesiones conversacionales + observabilidad por turno (stress test).

- POST /sessions                -> crea una sesion
- GET  /sessions/{id}           -> debug: estado + ultima observacion (turn_observed)
- POST /sessions/{id}/estimate  -> estima (multipart) y emite un evento turn_observed
"""

import structlog
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app import sessions as sessions_store
from app.attachments import build_attachments_block
from app.config import settings
from app.prompts.loader import render_estimation_prompt
from app.schemas import DetailLevel, EstimationRequest, OutputFormat, ProjectType
from app.services.llm_service import extract_metadata
from app.services.llm_wrapper import call_messages

router = APIRouter()
log = structlog.get_logger()


@router.post("/sessions", tags=["sessions"])
def create_session():
    """Crea una sesion vacia y devuelve su identificador."""
    session = sessions_store.create_session()
    return {"session_id": session.session_id}


@router.get("/sessions/{session_id}", tags=["sessions"])
def get_session_debug(session_id: str):
    """
    Endpoint de debug: expone el estado de la sesion y la ULTIMA observacion.
    El runner del stress test lo usa para leer el snapshot sin parsear stdout.
    Los campos anchors/summary/tier van en 0/none porque este sistema (base CAG)
    no implementa anclas, summarizer ni tier dinamico (documentado en el REPORT).
    """
    session = sessions_store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Sesion no encontrada")
    return {
        "session_id": session.session_id,
        "turn_count": session.turn_count,
        "message_count": len(session.history.to_messages()),
        "anchors_count": 0,           # stub: sin anclas
        "summary_chars": 0,           # stub: sin summarizer
        "last_resolved_tier": "none",  # stub: sin tier dinamico
        "project_metadata": session.metadata.model_dump(),
        "last_observation": session.last_observation,
    }


@router.post("/sessions/{session_id}/estimate", tags=["sessions"])
async def estimate_in_session(
    session_id: str,
    transcript: str = Form(...),
    project_type: ProjectType = Form(ProjectType.WEB_SAAS),
    detail_level: DetailLevel = Form(DetailLevel.MEDIUM),
    output_format: OutputFormat = Form(OutputFormat.PHASES_TABLE),
    attachments: list[UploadFile] = File(default=[]),
):
    session = sessions_store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Sesion no encontrada")

    # 1) Adjuntos (Camino B) con cap MAX_ATTACHMENT_CHARS (para medir truncamiento)
    items = []
    for f in attachments or []:
        data = await f.read()
        items.append((f.filename, data))
    attachments_text = build_attachments_block(items)
    attachments_text = attachments_text[: settings.max_attachment_chars]

    # 2) Texto enriquecido = transcript (+ adjuntos)
    full_user_text = transcript
    if attachments_text:
        full_user_text += "\n\n" + attachments_text

    # 3) Prompt con la MEMORIA del proyecto inyectada
    # model_construct salta el max_length de `description`: en el flujo conversacional
    # el texto enriquecido (transcript + adjuntos) es legitimamente largo.
    request = EstimationRequest.model_construct(
        description=full_user_text,
        project_type=project_type,
        detail_level=detail_level,
        output_format=output_format,
    )
    system, user = render_estimation_prompt(
        request, project_metadata=session.metadata.as_prompt_block()
    )

    # 4) Llamada OBSERVABLE (latencia + tokens + costo)
    messages = session.history.to_messages() + [{"role": "user", "content": user}]
    result = call_messages(system, messages)

    # 5) Actualizar historial y memoria
    session.history.add_turn(full_user_text, result.text)
    session.metadata = extract_metadata(session.metadata, full_user_text, result.text)
    session.turn_count += 1

    # 6) Evento AGREGADO turn_observed (los 13 campos del Bloque 1)
    observation = {
        "turn_index": session.turn_count,
        "session_id": session.session_id,
        "enriched_transcript_chars": len(full_user_text),
        "attachments_total_chars": len(attachments_text),
        "messages_in_window": len(session.history.to_messages()),
        "anchors_count": 0,
        "summary_chars": 0,
        "tokens_in": result.tokens_in,
        "tokens_out": result.tokens_out,
        "cost_usd": result.cost_usd,
        "latency_ms": result.latency_ms,
        "cache_hit_kind": "none",
        "last_resolved_tier": "none",
    }
    session.last_observation = observation
    log.info("turn_observed", **observation)

    return {
        "text": result.text,
        "prompt_version": "v1",
        "project_metadata": session.metadata.model_dump(),
        "observation": observation,
    }
