"""
Router de sesiones conversacionales.

- POST /sessions                      -> crea una sesion y devuelve session_id
- POST /sessions/{id}/estimate        -> estima dentro de una sesion (multipart:
                                          transcripcion + adjuntos opcionales),
                                          mantiene historial y memoria del proyecto.
"""

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app import sessions as sessions_store
from app.attachments import build_attachments_block
from app.prompts.loader import render_estimation_prompt
from app.schemas import DetailLevel, EstimationRequest, OutputFormat, ProjectType
from app.services.llm_service import complete_messages, extract_metadata

router = APIRouter()


@router.post("/sessions", tags=["sessions"])
def create_session():
    """Crea una sesion vacia y devuelve su identificador."""
    session = sessions_store.create_session()
    return {"session_id": session.session_id}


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

    # 1) Adjuntos (Camino B): extraer texto localmente
    items = []
    for f in attachments or []:
        data = await f.read()
        items.append((f.filename, data))
    attachments_text = build_attachments_block(items)

    # 2) Texto del usuario = transcripcion (+ adjuntos extraidos)
    full_user_text = transcript
    if attachments_text:
        full_user_text += "\n\n" + attachments_text

    # 3) Renderizar el prompt inyectando la MEMORIA del proyecto
    request = EstimationRequest(
        description=full_user_text,
        project_type=project_type,
        detail_level=detail_level,
        output_format=output_format,
    )
    system, user = render_estimation_prompt(
        request,
        project_metadata=session.metadata.as_prompt_block(),
    )

    # 4) Llamar al modelo con system + HISTORIAL (ventana deslizante) + nuevo turno
    messages = session.history.to_messages() + [{"role": "user", "content": user}]
    text = complete_messages(system, messages)

    # 5) Actualizar historial y memoria
    session.history.add_turn(full_user_text, text)
    session.metadata = extract_metadata(session.metadata, full_user_text, text)

    return {
        "text": text,
        "prompt_version": "v1",
        "project_metadata": session.metadata.model_dump(),
    }
