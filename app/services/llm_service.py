"""
Servicio de llamada al LLM (la logica de negocio).

Aqui esta el corazon de la arquitectura CAG: construimos un system prompt que
incluye los ejemplos de contexto estatico, y enviamos la transcripcion del
usuario como mensaje. Todo el contexto viaja en cada llamada.
"""

import json

from anthropic import Anthropic

from app.config import settings
from app.context.examples import ESTIMATION_EXAMPLES


def build_system_prompt() -> str:
    """Construye el system prompt inyectando los ejemplos de estimaciones previas (CAG)."""
    examples_text = ""
    for i, ex in enumerate(ESTIMATION_EXAMPLES, start=1):
        examples_text += f"\n### Ejemplo {i}\n"
        examples_text += f"Resumen de la reunion:\n{ex['meeting_summary']}\n\n"
        examples_text += f"Estimacion generada:\n{ex['estimation']}\n"

    return f"""Eres un estimador de software experto. Generas estimaciones de proyectos \
de software a partir de la transcripcion de una reunion con el cliente.

A continuacion tienes ejemplos de estimaciones previas que sirven como referencia \
de formato, nivel de detalle y criterio:
{examples_text}

Cuando recibas una nueva transcripcion:
- Identifica las funcionalidades y requisitos mencionados.
- Genera una estimacion con un desglose de tareas en horas.
- Incluye el total de horas, el equipo recomendado y la duracion estimada.
- Sigue el mismo formato y estilo que los ejemplos anteriores.
- Si falta informacion critica para estimar, indicalo explicitamente."""


def generate_estimation(transcription: str) -> dict:
    """Genera una estimacion a partir de una transcripcion usando el proveedor configurado."""
    provider = settings.llm_provider.lower()

    if provider == "anthropic":
        return _generate_with_anthropic(transcription)

    # Aqui se podria agregar soporte para OpenAI usando settings.openai_model
    raise ValueError(f"Proveedor no soportado: {provider}")


def _generate_with_anthropic(transcription: str) -> dict:
    client = Anthropic(api_key=settings.anthropic_api_key)

    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=settings.max_tokens,
        temperature=settings.temperature,
        system=build_system_prompt(),        # <-- contexto estatico (CAG)
        messages=[
            {"role": "user", "content": transcription},  # <-- la nueva transcripcion
        ],
    )

    return {
        "estimation": response.content[0].text,
        "model": response.model,
        "provider": "anthropic",
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }


def stream_estimation(transcription: str, metrics: dict | None = None):
    """
    Genera la estimacion en STREAMING (token a token).

    Es un generador: va devolviendo (yield) trozos de texto a medida que el modelo
    los produce. Reutiliza el MISMO system prompt CAG que generate_estimation.

    Si se pasa un dict `metrics`, al terminar el stream se completa con el modelo
    y los tokens usados (utiles para mostrar en la interfaz).
    """
    client = Anthropic(api_key=settings.anthropic_api_key)

    with client.messages.stream(
        model=settings.anthropic_model,
        max_tokens=settings.max_tokens,
        temperature=settings.temperature,
        system=build_system_prompt(),       # <-- mismo contexto CAG
        messages=[{"role": "user", "content": transcription}],
    ) as stream:
        for text in stream.text_stream:
            yield text  # cada trozo se muestra al instante en la interfaz

        # Al terminar, capturamos los metadatos de la llamada
        if metrics is not None:
            final = stream.get_final_message()
            metrics["model"] = final.model
            metrics["input_tokens"] = final.usage.input_tokens
            metrics["output_tokens"] = final.usage.output_tokens


def complete(system: str, user: str) -> str:
    """
    Llamada simple al modelo con los mensajes `system` y `user` SEPARADOS.

    A diferencia de generate_estimation (que arma el prompt internamente con los
    ejemplos CAG), aqui el prompt llega ya construido desde fuera (el loader de
    Jinja2). El service solo se encarga de hablar con el proveedor.
    """
    client = Anthropic(api_key=settings.anthropic_api_key)

    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=settings.max_tokens,
        temperature=settings.temperature,
        system=system,                                  # role: system
        messages=[{"role": "user", "content": user}],   # role: user
    )

    return response.content[0].text


def complete_messages(system: str, messages: list[dict]) -> str:
    """
    Igual que complete() pero acepta un ARRAY de mensajes (historial + nuevo turno).
    Se usa en el flujo conversacional con memoria.
    """
    client = Anthropic(api_key=settings.anthropic_api_key)

    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=settings.max_tokens,
        temperature=settings.temperature,
        system=system,
        messages=messages,
    )

    return response.content[0].text


def _extract_json(raw: str) -> str:
    """Extrae el primer objeto JSON de un texto (por si el modelo lo envuelve)."""
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1 and end > start:
        return raw[start:end + 1]
    return raw


def extract_metadata(current, transcript: str, estimation: str):
    """
    Extractor de hechos del proyecto (SEGUNDA llamada al LLM).

    Recibe el ProjectMetadata actual, la nueva transcripcion y la estimacion, y
    devuelve un ProjectMetadata actualizado. Si el modelo no devuelve JSON valido,
    conserva el metadata actual para no romper el flujo.

    Import diferido de ProjectMetadata para evitar import circular.
    """
    from app.sessions import ProjectMetadata

    system = (
        "Eres un extractor de hechos de proyectos de software. Recibes los hechos "
        "actuales, una nueva transcripcion y la estimacion generada. Devuelve "
        "UNICAMENTE un objeto JSON (sin markdown, sin texto extra) con estos campos:\n"
        '{"project_name": string|null, "assumed_team_size": entero|null, '
        '"mentioned_technologies": [string], "agreed_scope": string}\n'
        "Fusiona la informacion nueva con la actual sin perder hechos previos."
    )
    user = (
        f"Hechos actuales (JSON): {current.model_dump_json()}\n\n"
        f"Nueva transcripcion:\n{transcript}\n\n"
        f"Estimacion generada:\n{estimation}\n\n"
        "Devuelve el JSON actualizado."
    )

    raw = complete(system, user)
    try:
        data = json.loads(_extract_json(raw))
        return ProjectMetadata(**data)
    except Exception:
        return current
