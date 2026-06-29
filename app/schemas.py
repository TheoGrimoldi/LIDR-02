"""
Contrato tipado entre el cliente (Streamlit) y el servicio IA (FastAPI).

Usar enums y Pydantic acota el espacio de entradas: el usuario elige opciones
validas en vez de escribir texto libre. Eso reduce la variabilidad y hace el
producto mas consistente.
"""

from enum import Enum

from pydantic import BaseModel, Field


class ProjectType(str, Enum):
    MOBILE_APP = "mobile_app"
    WEB_SAAS = "web_saas"
    INTERNAL_TOOL = "internal_tool"
    DATA_PIPELINE = "data_pipeline"


class DetailLevel(str, Enum):
    SUMMARY = "summary"
    MEDIUM = "medium"
    DETAILED = "detailed"


class OutputFormat(str, Enum):
    PHASES_TABLE = "phases_table"
    LINE_ITEMS = "line_items"
    NARRATIVE = "narrative"


class EstimationRequest(BaseModel):
    """Lo que envia el cliente al endpoint /estimate."""
    description: str = Field(min_length=20, max_length=2000)
    project_type: ProjectType
    detail_level: DetailLevel
    output_format: OutputFormat


class EstimationResponse(BaseModel):
    """Lo que devuelve el endpoint. El texto sigue siendo libre por ahora."""
    text: str
    prompt_version: str
