"""
Tests de la sesión conversacional.

La capa LLM se sustituye con monkeypatch (call_messages + extract_metadata) para
que los tests corran en milisegundos sin tocar la API. Se testea el cableado:
sesiones, actualización de memoria, adjuntos y la ventana deslizante.
"""

from fastapi.testclient import TestClient

import app.routers.sessions as sessions_router
from app.main import app
from app.services.llm_wrapper import LLMResult
from app.sessions import SESSIONS, ConversationHistory, ProjectMetadata

client = TestClient(app)


def _fake_call(system, messages):
    return LLMResult(
        text="Estimación de prueba.",
        latency_ms=12.0,
        tokens_in=100,
        tokens_out=50,
        cost_usd=0.00035,
        model="test-model",
        provider="anthropic",
    )


def test_sliding_window_unit():
    """La ventana deslizante nunca conserva más de max_turns pares."""
    history = ConversationHistory(max_turns=6)
    for i in range(8):
        history.add_turn(f"user {i}", f"assistant {i}")

    assert len(history) == 6
    messages = history.to_messages()
    assert len(messages) == 12
    assert messages[0]["content"] == "user 2"


def test_session_updates_metadata(monkeypatch):
    """Tras un turno, el project_metadata de la sesión se actualiza."""
    monkeypatch.setattr(sessions_router, "call_messages", _fake_call)
    monkeypatch.setattr(
        sessions_router,
        "extract_metadata",
        lambda current, transcript, estimation: ProjectMetadata(
            project_name="App Delivery", mentioned_technologies=["Stripe"]
        ),
    )

    session_id = client.post("/api/v1/sessions").json()["session_id"]
    resp = client.post(
        f"/api/v1/sessions/{session_id}/estimate",
        data={"transcript": "Necesitamos estimar una app de delivery."},
    )

    assert resp.status_code == 200
    assert resp.json()["project_metadata"]["project_name"] == "App Delivery"


def test_turn_observed_in_response(monkeypatch):
    """Cada turno devuelve una observación con los campos clave."""
    monkeypatch.setattr(sessions_router, "call_messages", _fake_call)
    monkeypatch.setattr(sessions_router, "extract_metadata", lambda c, t, e: c)

    session_id = client.post("/api/v1/sessions").json()["session_id"]
    resp = client.post(
        f"/api/v1/sessions/{session_id}/estimate",
        data={"transcript": "Estimar un proyecto de prueba mediano."},
    )

    obs = resp.json()["observation"]
    assert obs["turn_index"] == 1
    assert obs["tokens_in"] == 100
    assert obs["latency_ms"] == 12.0


def test_attachment_text_reaches_prompt(monkeypatch):
    """El texto de un adjunto llega al prompt que se envía al modelo."""
    captured = {}

    def capturing_call(system, messages):
        captured["messages"] = messages
        return _fake_call(system, messages)

    monkeypatch.setattr(sessions_router, "call_messages", capturing_call)
    monkeypatch.setattr(sessions_router, "extract_metadata", lambda c, t, e: c)

    session_id = client.post("/api/v1/sessions").json()["session_id"]
    resp = client.post(
        f"/api/v1/sessions/{session_id}/estimate",
        data={"transcript": "Estimar este proyecto con cuidado."},
        files={"attachments": ("spec.txt", b"CONTENIDO_SECRETO_DEL_ADJUNTO", "text/plain")},
    )

    assert resp.status_code == 200
    user_message = captured["messages"][-1]["content"]
    assert "CONTENIDO_SECRETO_DEL_ADJUNTO" in user_message


def test_eight_turns_respects_window(monkeypatch):
    """8 turnos en una sesión no hacen crecer el historial más allá del límite."""
    monkeypatch.setattr(sessions_router, "call_messages", _fake_call)
    monkeypatch.setattr(sessions_router, "extract_metadata", lambda c, t, e: c)

    session_id = client.post("/api/v1/sessions").json()["session_id"]
    for i in range(8):
        client.post(
            f"/api/v1/sessions/{session_id}/estimate",
            data={"transcript": f"Turno numero {i} sobre el proyecto en curso."},
        )

    assert len(SESSIONS[session_id].history) <= 6
