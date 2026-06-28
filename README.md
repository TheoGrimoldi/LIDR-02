# LIDR - 02 | Estimador CAG (FastAPI + LLM)

Proyecto 1 del curso. Servicio **FastAPI** que recibe la transcripción de una reunión
y devuelve una **estimación de software** generada por un LLM, usando arquitectura
**CAG** (Cache Augmented Generation): el contexto estático (ejemplos de estimaciones
previas) viaja inyectado en el prompt en cada llamada — sin base de datos ni retrieval.

## Arquitectura

```
POST /api/v1/estimate  →  routers/estimations.py  →  services/llm_service.py  →  LLM
                                                            ↑
                                              context/examples.py (CAG: few-shot)
```

| Carpeta / archivo | Responsabilidad |
|---|---|
| `app/main.py` | App FastAPI, registro de routers, endpoint `/health` |
| `app/config.py` | Configuración con Pydantic `BaseSettings` (lee `.env`) |
| `app/routers/estimations.py` | Endpoint HTTP + schemas de request/response |
| `app/services/llm_service.py` | Lógica: construye el prompt CAG y llama al LLM |
| `app/context/examples.py` | Datos estáticos inyectados (estimaciones de ejemplo) |

## Setup

```bash
# 1. Instalar dependencias (uv crea el entorno virtual automáticamente)
uv sync

# 2. Configurar variables de entorno
copy .env.example .env      # luego editar .env y pegar tu API key
```

El `.env` contiene la API key y **no se sube a GitHub** (está en `.gitignore`).

## Ejecutar

```bash
uv run uvicorn app.main:app --reload
```

- Documentación interactiva (Swagger): http://localhost:8000/docs
- Health check: http://localhost:8000/health

## Probar el endpoint

```bash
curl -X POST http://localhost:8000/api/v1/estimate ^
  -H "Content-Type: application/json" ^
  -d "{\"transcription\": \"El cliente necesita una landing page con formulario de contacto integrado con HubSpot y un blog. El diseño ya existe en Figma. Plazo: 4 semanas.\"}"
```

O directamente desde Swagger UI en `/docs`.

## Proveedor y modelo

- Proveedor: **Anthropic** (configurable a OpenAI vía `LLM_PROVIDER` en `.env`)
- Modelo: `claude-haiku-4-5-20251001`
