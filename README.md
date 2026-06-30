# LIDR - 02 | Estimador conversacional (FastAPI + memoria + adjuntos)

Proyecto 1 del curso. Servicio **FastAPI** que estima proyectos de software a partir
de una conversación, con **memoria conversacional** (recuerda el proyecto entre turnos)
y soporte de **adjuntos** (PDF / Word). El cliente es una interfaz Streamlit.

## Arquitectura conversacional (sesión 05)

```
POST /sessions                      -> crea sesión, devuelve session_id
POST /sessions/{id}/estimate        -> multipart: transcript + adjuntos
        │
        ├─ extrae texto de adjuntos (Camino B)
        ├─ inyecta project_metadata (memoria) en el system prompt (Jinja2)
        ├─ llama al LLM con: system + historial (ventana deslizante) + nuevo turno
        └─ actualiza historial + extrae metadata (2ª llamada al LLM)
```

**Historial ≠ Memoria:**
- **Historial** (`ConversationHistory`): el array `messages` que viaja al LLM. Se acota
  con **ventana deslizante** (`MAX_TURNS = 6` pares, configurable).
- **Memoria** (`ProjectMetadata`): los hechos del proyecto (nombre, equipo, tecnologías,
  alcance). Vive aparte y se inyecta en el system prompt cada turno.

| Archivo | Responsabilidad |
|---|---|
| `app/sessions.py` | `ConversationHistory` (ventana deslizante) + `ProjectMetadata` + store en memoria |
| `app/attachments.py` | Extracción de texto de PDF/Word/txt (Camino B) |
| `app/routers/sessions.py` | Endpoints `POST /sessions` y `/sessions/{id}/estimate` |
| `app/services/llm_service.py` | `complete_messages` (con historial) + `extract_metadata` |
| `app/prompts/estimation/v1/` | Templates Jinja2 versionados (con bloque `<project_metadata>`) |
| `streamlit_app.py` | Cliente conversacional (sesión + uploader + panel de memoria) |

## Decisiones (lo que pide el entregable)

**Adjuntos → Camino B (extracción local).** Extraigo el texto en el servicio con
`pypdf` (PDF) y `python-docx` (Word), y lo concateno a la transcripción con un
separador claro (`--- attachment: filename ---`). Elegí B sobre el camino multimodal
porque es **independiente del proveedor**, da **más control** sobre qué entra al prompt,
y **prepara el terreno para el chunking de RAG** del módulo 3.

**Extracción de `project_metadata` → LLM extractor.** Tras cada respuesta, una segunda
llamada al LLM devuelve un JSON con los campos del `ProjectMetadata`, fusionando lo nuevo
con lo previo. Lo elegí sobre la heurística (regex) porque es **mucho más robusto** para
mantener coherencia (nombre del proyecto, tecnologías) a lo largo de la conversación. El
costo es **una llamada extra por turno**, aceptable en esta fase.

## Setup

```bash
uv sync
copy .env.example .env        # luego editar .env y pegar tu ANTHROPIC_API_KEY
```

## Levantar el proyecto (dos procesos)

```bash
# Terminal 1 — servicio IA
uv run uvicorn app.main:app --reload

# Terminal 2 — cliente
uv run streamlit run streamlit_app.py
```

- Backend / Swagger: http://localhost:8000/docs
- Cliente: http://localhost:8501

## Ejecutar los tests

```bash
uv run pytest
```

Los tests sustituyen la capa LLM con `monkeypatch`, así corren en milisegundos sin
tocar la API. Cubren: render del prompt, ventana deslizante, actualización de memoria
y que el texto de un adjunto llega al prompt.

## Proveedor y modelo

- Proveedor: **Anthropic** (configurable vía `LLM_PROVIDER` en `.env`)
- Modelo: `claude-haiku-4-5-20251001`
