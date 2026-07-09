"""Configuracion del proyecto. Lee las variables desde el archivo .env."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Lee las variables desde .env (ignora variables extra que no esten declaradas aca)
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Proveedor de LLM a usar: "anthropic" u "openai"
    llm_provider: str = "anthropic"

    # Claves de API (se cargan desde .env; nunca se escriben en el codigo)
    anthropic_api_key: str = ""
    openai_api_key: str = ""

    # Modelos economicos para este ejercicio
    anthropic_model: str = "claude-haiku-4-5-20251001"
    openai_model: str = "gpt-4o-mini"

    # Parametros de generacion
    max_tokens: int = 1000
    temperature: float = 0.3

    # Memoria conversacional: maximo de pares user+assistant a conservar (ventana deslizante)
    max_turns: int = 6

    # Cap de caracteres de texto extraido de adjuntos (para medir el truncamiento)
    max_attachment_chars: int = 60000

    # Base de datos (Postgres + pgvector). Docker expone el contenedor en el puerto 5433.
    database_url: str = "postgresql+asyncpg://estimator:estimator@localhost:5433/estimator"


# Instancia unica de configuracion que importa el resto del proyecto
settings = Settings()
