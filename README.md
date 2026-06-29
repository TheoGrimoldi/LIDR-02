# LIDR - 02 | Estimador (FastAPI + LLM + prompts versionados)

Proyecto 1 del curso. Servicio **FastAPI** que recibe la descripción de un proyecto
y devuelve una **estimación de software** generada por un LLM. La interfaz es un
**formulario tipado** en Streamlit, y el prompt vive en **templates Jinja2 versionados**.

## Arquitectura

```
[Streamlit form] --POST /api/v1/estimate--> [FastAPI]
                                                │
                          render_estimation_prompt()  (Jinja2: system + user)
                                                │
                                          llm_service.complete()  -->  LLM
```

| Carpeta / archivo | Responsabilidad |
|---|---|
| `app/main.py` | App FastAPI, routers, endpoint `/health` |
| `app/config.py` | Configuración con Pydantic `BaseSettings` (lee `.env`) |
| `app/schemas.py` | Contrato tipado: enums + `EstimationRequest` / `EstimationResponse` |
| `app/routers/estimations.py` | Endpoint `POST /api/v1/estimate` |
| `app/services/llm_service.py` | `complete(system, user)`: llama al modelo |
| `app/prompts/loader.py` | `render_estimation_prompt(request, version)` (Jinja2) |
| `app/prompts/estimation/v1/*.j2` | Templates del prompt (system / user / examples) |
| `streamlit_app.py` | Cliente: formulario que hace POST al servicio |
| `tests/prompts/` | Tests del template (sin tocar APIs) |

## Setup

```bash
uv sync                       # instala dependencias y crea el entorno
copy .env.example .env        # luego editar .env y pegar tu ANTHROPIC_API_KEY
```

El `.env` contiene la API key y **no se sube a GitHub** (está en `.gitignore`).

## Levantar el proyecto (dos procesos)

```bash
# Terminal 1 — servicio IA (FastAPI)
uv run uvicorn app.main:app --reload

# Terminal 2 — cliente (Streamlit)
uv run streamlit run streamlit_app.py
```

- Backend / Swagger: http://localhost:8000/docs
- Cliente (formulario): http://localhost:8501

## Ejecutar los tests

```bash
uv run pytest
```

Los tests del template (`tests/prompts/`) verifican que el prompt se renderiza
bien según las opciones (formato de salida, nivel de detalle, descripción).
Corren en milisegundos y **no llaman al modelo**.

## Prompts versionados

Los prompts están en `app/prompts/estimation/<version>/`. El endpoint usa `v1`
por defecto y acepta `?prompt_version=v2` para cambiar de versión sin tocar el
código. Esta convención (`v1/`, `v2/`) hace el versionado explícito y trazable.

## Proveedor y modelo

- Proveedor: **Anthropic** (configurable vía `LLM_PROVIDER` en `.env`)
- Modelo: `claude-haiku-4-5-20251001`
