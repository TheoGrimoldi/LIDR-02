"""
Interfaz conversacional (Streamlit) para el Estimador CAG.

Reutiliza la MISMA logica y el MISMO contexto CAG que el endpoint FastAPI:
importa el system prompt y la funcion de streaming desde app.services.llm_service.

Ejecutar:  uv run streamlit run streamlit_app.py
"""

import time

import streamlit as st

from app.config import settings
from app.context.examples import ESTIMATION_EXAMPLES
from app.services.llm_service import build_system_prompt, stream_estimation

st.set_page_config(page_title="Estimador CAG", page_icon="🧮", layout="wide")
st.title("🧮 Estimador CAG — Chat")
st.caption("Pegá la transcripción de una reunión y recibí una estimación de software.")

# --- Estado de la sesion: historial + metricas de la ultima llamada ---
# st.session_state persiste mientras la pestania este abierta.
if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_metrics" not in st.session_state:
    st.session_state.last_metrics = None

# --- Mostrar el historial previo (Nivel 1: la conversacion persiste) ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# --- Input del usuario ---
if prompt := st.chat_input("Pegá aquí la transcripción de la reunión..."):
    # Guardar y pintar el mensaje del usuario
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # --- Respuesta del asistente en STREAMING (Nivel 2) ---
    with st.chat_message("assistant"):
        metrics = {}
        start = time.perf_counter()

        def _gen():
            # st.write_stream consume este generador y va pintando cada trozo
            yield from stream_estimation(prompt, metrics)

        full_response = st.write_stream(_gen())
        metrics["elapsed_s"] = round(time.perf_counter() - start, 2)
        st.session_state.last_metrics = metrics

    # Guardar la respuesta completa en el historial
    st.session_state.messages.append({"role": "assistant", "content": full_response})

# --- Panel lateral: visibilidad del contexto CAG + metricas (Nivel 3) ---
with st.sidebar:
    st.header("⚙️ Contexto CAG")

    st.write(f"**Proveedor:** {settings.llm_provider}")
    st.write(f"**Modelo:** {settings.anthropic_model}")

    st.subheader("📊 Última llamada")
    m = st.session_state.last_metrics
    if m:
        st.write(f"**Modelo:** {m.get('model', '-')}")
        st.write(f"**Tokens entrada:** {m.get('input_tokens', '-')}")
        st.write(f"**Tokens salida:** {m.get('output_tokens', '-')}")
        st.write(f"**Tiempo:** {m.get('elapsed_s', '-')} s")
    else:
        st.write("_Todavía no hay llamadas._")

    st.subheader("🧠 System prompt activo")
    with st.expander("Ver system prompt (solo lectura)"):
        st.code(build_system_prompt(), language="markdown")

    st.subheader("📚 Contexto estático inyectado (CAG)")
    for i, ex in enumerate(ESTIMATION_EXAMPLES, start=1):
        with st.expander(f"Ejemplo {i}"):
            st.markdown(f"**Resumen de la reunión:** {ex['meeting_summary']}")
            st.markdown(ex["estimation"])
