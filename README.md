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

## Pipeline de embeddings (sesión 7)

Convierte presupuestos históricos (JSON) en vectores. Módulo en `app/embedding_pipeline/`
(`chunker.py`, `embedder.py`, `schemas.py`, `router.py`). Requiere `OPENAI_API_KEY` en `.env`
(usa `text-embedding-3-small`). Estrategia de chunking: **un componente del presupuesto = un
chunk**, con el contexto del padre prependeado (contextual chunk headers).

> Nota: este proyecto corre con **uv** (no Docker). Donde el enunciado usa
> `docker compose exec ...`, aquí se usa el equivalente `uv run ...`.

### Endpoint `POST /embeddings/ingest`

Recibe `{"budgets": [...]}` y devuelve los chunks vectorizados + estadísticas
(`total_budgets`, `total_chunks`, `total_tokens`, `estimated_cost_usd`). Probalo desde
Swagger (`/docs`) o con el sample:

```bash
uv run uvicorn app.main:app --reload   # en otra terminal
uv run python -c "import json,httpx; b=json.load(open('data/budgets_sample.json',encoding='utf-8')); print(httpx.post('http://localhost:8000/embeddings/ingest', json={'budgets': b}, timeout=120).json()['stats'])"
```

### Script `compare.py` (similitud coseno)

```bash
# Fuera del contenedor (uv):
uv run python scripts/compare.py --text-a "..." --text-b "..."

# Dentro de un contenedor (si usaras Docker):
docker compose exec servicio_ia python scripts/compare.py --text-a "..." --text-b "..."
```

Los resultados de las tres parejas de validación están en
`app/embedding_pipeline/SANITY_CHECK.md`.

### Datos

`data/budgets_sample.json` — 15 presupuestos históricos normalizados (sectores finance,
ecommerce, healthcare, industrial). Generado para el ejercicio respetando el esquema.

## Persistencia + búsqueda semántica (sesión 8)

Persistimos el pipeline en **PostgreSQL + pgvector** y exponemos búsqueda semántica.

> Nota: la app corre con **uv**; solo la base va en Docker. `docker-compose.yml` levanta
> `pgvector/pgvector:pg16` en el puerto **5433** (para no chocar con un Postgres local en 5432).

### Levantar la base y migrar

```bash
docker compose up -d postgres
uv run alembic upgrade head          # crea extensión vector + tablas documents/chunks + índices
```

### Endpoints

- **`POST /embeddings/ingest`** — persiste un presupuesto como un `document` + sus `chunks`
  (con embedding) en una sola transacción. Devuelve `document_id`, `chunks_created`,
  `embedding_dimension`, `ingestion_time_ms`. Responde **409** si el `source_path` ya existe.
- **`POST /search`** — embeda la query y devuelve los `k` chunks más cercanos por distancia coseno.

### Scripts

```bash
uv run uvicorn app.main:app --reload           # terminal 1
uv run python scripts/seed.py                  # ingesta los 15 presupuestos
uv run python scripts/query_examples.py        # 5 queries -> output_examples.txt
```

El output de las 5 queries está en `output_examples.txt`.

### Decisiones de schema (justificación)

- **Dos tablas (`documents` / `chunks`) y no una.** Un presupuesto produce N chunks. Una sola
  tabla duplicaría la metadata del documento en cada fila y perdería integridad referencial.
  Con dos tablas y `ON DELETE CASCADE`, borrar un documento borra sus chunks automáticamente.
- **`metadata` como JSONB y no columnas.** La metadata estable (tipo de documento/chunk, fechas)
  va en columnas tipadas; la variable o enriquecible (sector, tecnologías, alcance) va en JSONB,
  con índice GIN para consultarla por claves arbitrarias sin migrar el schema cada vez.
- **`cosine_distance` (`<=>`) y no L2 ni inner product.** Los embeddings de OpenAI están
  normalizados (cosine e inner product serían equivalentes), pero usamos cosine por convención
  RAG y para que, al añadir en el directo un índice HNSW con `vector_cosine_ops`, el operador de
  la query y la operator class del índice estén alineados (si no coinciden, Postgres ignora el
  índice en silencio y cae a sequential scan).
- **Sin índice vectorial (deliberado).** El baseline es sequential scan; el impacto del índice
  (HNSW/IVFFlat) se mide en el directo. Con este volumen (decenas de docs, cientos de chunks) el
  sequential scan responde en cientos de ms, perfectamente aceptable.
