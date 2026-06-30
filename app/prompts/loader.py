"""
Loader de prompts basado en Jinja2.

Por que esto y no un f-string en el endpoint:
- El prompt vive en archivos .j2 (mantenible, revisable, versionable).
- La version se cambia con un parametro (`version="v2"`) sin tocar el codigo.
- StrictUndefined hace que un typo en una variable explote en el render
  (y no pase silenciosamente como en un f-string).
"""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from app.schemas import EstimationRequest

# Raiz de los templates: app/prompts/
PROMPTS_DIR = Path(__file__).parent

_env = Environment(
    loader=FileSystemLoader(str(PROMPTS_DIR)),
    undefined=StrictUndefined,   # variable no definida -> error explicito
    trim_blocks=True,            # limpia el salto de linea despues de un {% %}
    lstrip_blocks=True,          # limpia los espacios antes de un {% %}
)


def render_estimation_prompt(
    request: EstimationRequest,
    version: str = "v1",
    project_metadata: str = "",
) -> tuple[str, str]:
    """
    Renderiza los templates de la version indicada y devuelve (system, user)
    listos para enviar al modelo como mensajes separados.

    `project_metadata` es el bloque de hechos conocidos del proyecto (memoria).
    Si esta vacio (primera llamada de la sesion), el bloque no se renderiza.
    """
    # Pasamos los valores string de los enums (ej: "phases_table"), que es lo
    # que comparan los {% if %} dentro de los templates.
    context = {
        "description": request.description,
        "project_type": request.project_type.value,
        "detail_level": request.detail_level.value,
        "output_format": request.output_format.value,
        "project_metadata": project_metadata,
    }

    system = _env.get_template(f"estimation/{version}/system.j2").render(**context)
    user = _env.get_template(f"estimation/{version}/user.j2").render(**context)
    return system, user
