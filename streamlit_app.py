"""
Cliente Streamlit del Estimador (sesión 04).

Sustituye el chat por un FORMULARIO TIPADO. Al enviar, arma un EstimationRequest
y hace POST /api/v1/estimate al servicio IA (FastAPI), que renderiza el prompt
con Jinja2 y llama al modelo. Acotar las opciones (en vez de texto libre) reduce
la variabilidad del resultado.

Requiere el backend corriendo en OTRA terminal:
    uv run uvicorn app.main:app --reload

Ejecutar este cliente:
    uv run streamlit run streamlit_app.py
"""

import httpx
import streamlit as st

API_URL = "http://localhost:8000/api/v1/estimate"

# Los valores coinciden EXACTAMENTE con los enums del servicio (app/schemas.py).
PROJECT_TYPES = ["mobile_app", "web_saas", "internal_tool", "data_pipeline"]
DETAIL_LEVELS = ["summary", "medium", "detailed"]
OUTPUT_FORMATS = ["phases_table", "line_items", "narrative"]

st.set_page_config(page_title="Estimador — Formulario", page_icon="🧮", layout="centered")
st.title("🧮 Estimador de software")
st.caption("Completá el formulario y recibí una estimación generada por el modelo.")

# --- Formulario tipado (Parte 1 del ejercicio) ---
with st.form("estimation_form"):
    description = st.text_area(
        "Descripción del proyecto",
        height=200,
        placeholder="Describí el proyecto a estimar (mínimo 20 caracteres)...",
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        project_type = st.selectbox("Tipo de proyecto", PROJECT_TYPES)
    with col2:
        detail_level = st.selectbox("Nivel de detalle", DETAIL_LEVELS)
    with col3:
        output_format = st.selectbox("Formato de salida", OUTPUT_FORMATS)

    submitted = st.form_submit_button("Generar estimación")

# --- Al enviar: POST al servicio IA ---
if submitted:
    if len(description.strip()) < 20:
        st.warning("La descripción debe tener al menos 20 caracteres.")
        st.stop()

    payload = {
        "description": description,
        "project_type": project_type,
        "detail_level": detail_level,
        "output_format": output_format,
    }

    with st.spinner("Generando estimación..."):
        try:
            resp = httpx.post(API_URL, json=payload, timeout=120)
            resp.raise_for_status()
        except httpx.ConnectError:
            st.error(
                "No se pudo conectar al servicio. ¿Está corriendo el backend? "
                "Abrí otra terminal y ejecutá: `uv run uvicorn app.main:app --reload`"
            )
            st.stop()
        except httpx.HTTPStatusError as exc:
            st.error(f"Error {exc.response.status_code}: {exc.response.text}")
            st.stop()

    data = resp.json()
    st.subheader("Estimación")
    st.markdown(data["text"])
    st.caption(f"prompt_version: {data['prompt_version']}")
