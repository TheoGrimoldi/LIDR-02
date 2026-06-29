"""
Tests del template de prompt v1.

NO tocan el modelo ni ninguna API externa: solo verifican que el render de
Jinja2 arma el prompt correctamente segun las opciones. Corren en milisegundos.
"""

from app.prompts.loader import render_estimation_prompt
from app.schemas import (
    DetailLevel,
    EstimationRequest,
    OutputFormat,
    ProjectType,
)

DESCRIPTION = "Necesito una plataforma de reservas online para una cadena de gimnasios."


def _make_request(**overrides) -> EstimationRequest:
    defaults = dict(
        description=DESCRIPTION,
        project_type=ProjectType.WEB_SAAS,
        detail_level=DetailLevel.MEDIUM,
        output_format=OutputFormat.PHASES_TABLE,
    )
    defaults.update(overrides)
    return EstimationRequest(**defaults)


def test_description_appears_in_user_block():
    """La descripcion del usuario va dentro del bloque <project_description>."""
    _system, user = render_estimation_prompt(_make_request())
    assert "<project_description>" in user
    assert DESCRIPTION in user


def test_output_format_conditional():
    """El system refleja el output_format elegido (y solo ese)."""
    system_table, _ = render_estimation_prompt(
        _make_request(output_format=OutputFormat.PHASES_TABLE)
    )
    assert "phases_table" in system_table

    system_narrative, _ = render_estimation_prompt(
        _make_request(output_format=OutputFormat.NARRATIVE)
    )
    assert "phases_table" not in system_narrative


def test_detail_level_conditional():
    """Solo detail_level=detailed agrega la instruccion de asunciones por fase."""
    system_detailed, _ = render_estimation_prompt(
        _make_request(detail_level=DetailLevel.DETAILED)
    )
    assert "asunciones por fase" in system_detailed

    system_summary, _ = render_estimation_prompt(
        _make_request(detail_level=DetailLevel.SUMMARY)
    )
    assert "asunciones por fase" not in system_summary
