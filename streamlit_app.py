"""
Cliente Streamlit del Estimador CONVERSACIONAL (sesión 05).

- Crea una sesión al cargar la página (POST /sessions) y guarda el session_id.
- Envía transcripción + adjuntos (PDF / Word / txt) por multipart al endpoint.
- Muestra el project_metadata (la MEMORIA del proyecto) en el panel lateral,
  separado del historial de la conversación.
- Botón "Nueva conversación" que crea otra sesión y resetea el estado.

Requiere el backend corriendo en otra terminal:
    uv run uvicorn app.main:app --reload
Ejecutar este cliente:
    uv run streamlit run streamlit_app.py
"""

import httpx
import streamlit as st

BASE_URL = "http://localhost:8000/api/v1"

PROJECT_TYPES = ["mobile_app", "web_saas", "internal_tool", "data_pipeline"]
DETAIL_LEVELS = ["summary", "medium", "detailed"]
OUTPUT_FORMATS = ["phases_table", "line_items", "narrative"]

st.set_page_config(page_title="Estimador conversacional", page_icon="🧠", layout="wide")


def new_session() -> None:
    """Crea una sesión nueva en el backend y resetea el estado local."""
    resp = httpx.post(f"{BASE_URL}/sessions", timeout=30)
    resp.raise_for_status()
    st.session_state.session_id = resp.json()["session_id"]
    st.session_state.turns = []
    st.session_state.metadata = {}


# Crear sesión al cargar la página (Paso 6)
if "session_id" not in st.session_state:
    try:
        new_session()
    except Exception:
        st.session_state.session_id = None

st.title("🧠 Estimador conversacional")
st.caption("Mantiene memoria del proyecto entre turnos. Acepta adjuntos (PDF / Word / txt).")

if not st.session_state.get("session_id"):
    st.error(
        "No se pudo crear la sesión. ¿Está corriendo el backend? "
        "Abrí otra terminal y ejecutá: `uv run uvicorn app.main:app --reload`"
    )
    st.stop()

# --- Historial de la conversación (display) ---
for turn in st.session_state.turns:
    with st.chat_message("user"):
        st.markdown(turn["user"])
    with st.chat_message("assistant"):
        st.markdown(turn["assistant"])

# --- Formulario de un turno ---
with st.form("turn_form", clear_on_submit=True):
    transcript = st.text_area(
        "Transcripción / mensaje",
        height=150,
        placeholder="Describí o refiná el proyecto (mínimo 20 caracteres)...",
    )
    col1, col2, col3 = st.columns(3)
    with col1:
        project_type = st.selectbox("Tipo", PROJECT_TYPES)
    with col2:
        detail_level = st.selectbox("Detalle", DETAIL_LEVELS)
    with col3:
        output_format = st.selectbox("Formato", OUTPUT_FORMATS)
    uploaded = st.file_uploader(
        "Adjuntos (opcional)",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
    )
    submitted = st.form_submit_button("Enviar turno")

if submitted:
    if len(transcript.strip()) < 20:
        st.warning("La transcripción debe tener al menos 20 caracteres.")
        st.stop()

    data = {
        "transcript": transcript,
        "project_type": project_type,
        "detail_level": detail_level,
        "output_format": output_format,
    }
    files = (
        [("attachments", (f.name, f.getvalue(), f.type or "application/octet-stream"))
         for f in uploaded]
        if uploaded else None
    )

    url = f"{BASE_URL}/sessions/{st.session_state.session_id}/estimate"
    with st.spinner("Pensando..."):
        try:
            resp = httpx.post(url, data=data, files=files, timeout=180)
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            st.error(f"Error {exc.response.status_code}: {exc.response.text}")
            st.stop()
        except Exception as exc:
            st.error(f"Error: {exc}")
            st.stop()

    result = resp.json()
    st.session_state.turns.append({"user": transcript, "assistant": result["text"]})
    st.session_state.metadata = result.get("project_metadata", {})
    st.rerun()

# --- Panel lateral: MEMORIA del proyecto + control de sesión ---
with st.sidebar:
    st.header("🧠 Memoria del proyecto")
    st.caption(f"session_id: {st.session_state.session_id[:8]}…")

    md = st.session_state.get("metadata") or {}
    if any(md.values()):
        st.write(f"**Proyecto:** {md.get('project_name') or '—'}")
        st.write(f"**Equipo asumido:** {md.get('assumed_team_size') or '—'}")
        techs = md.get("mentioned_technologies") or []
        st.write(f"**Tecnologías:** {', '.join(techs) if techs else '—'}")
        st.write(f"**Alcance:** {md.get('agreed_scope') or '—'}")
    else:
        st.write("_Sin hechos todavía. Enviá el primer turno._")

    st.divider()
    if st.button("🔄 Nueva conversación"):
        new_session()
        st.rerun()
