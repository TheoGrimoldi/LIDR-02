"""
Estado de la sesión conversacional (en memoria del proceso).

Mantenemos un diccionario global SESSIONS indexado por session_id. NO hay BBDD
ni Redis: la memoria es volátil y se pierde al reiniciar el servicio. En esta
fase eso es aceptable A PROPÓSITO — el objetivo es practicar la SEPARACIÓN entre
el historial (lo que viaja al LLM en cada llamada) y la memoria de proyecto (los
hechos del proyecto en curso), no construir persistencia. La persistencia entre
reinicios se trata más adelante.
"""

import uuid

from pydantic import BaseModel, Field

from app.config import settings


class ProjectMetadata(BaseModel):
    """
    Hechos conocidos del proyecto en curso. Vive APARTE del historial.
    Se inyecta en el system prompt en cada turno para dar coherencia.
    """
    project_name: str | None = None
    assumed_team_size: int | None = None
    mentioned_technologies: list[str] = Field(default_factory=list)
    agreed_scope: str = ""

    def as_prompt_block(self) -> str:
        """Renderiza los hechos como texto plano para inyectar en el prompt."""
        if not (
            self.project_name
            or self.assumed_team_size
            or self.mentioned_technologies
            or self.agreed_scope
        ):
            return ""  # primera llamada de la sesión: sin hechos todavía

        lines = []
        if self.project_name:
            lines.append(f"- Nombre del proyecto: {self.project_name}")
        if self.assumed_team_size:
            lines.append(f"- Equipo asumido: {self.assumed_team_size} personas")
        if self.mentioned_technologies:
            lines.append(
                f"- Tecnologías mencionadas: {', '.join(self.mentioned_technologies)}"
            )
        if self.agreed_scope:
            lines.append(f"- Alcance acordado: {self.agreed_scope}")
        return "\n".join(lines)


class ConversationHistory:
    """
    Historial de mensajes con VENTANA DESLIZANTE.

    Guarda pares (user, assistant). Cuando supera `max_turns` pares, descarta los
    más antiguos. El system prompt NO se guarda aquí: se regenera en cada llamada
    a partir del project_metadata actual, por eso `to_messages()` solo devuelve
    los turnos user/assistant (en Anthropic el system viaja como parámetro aparte).
    """

    def __init__(self, max_turns: int | None = None):
        self.max_turns = max_turns or settings.max_turns
        self._turns: list[dict] = []  # cada item: {"user": str, "assistant": str}

    def add_turn(self, user: str, assistant: str) -> None:
        self._turns.append({"user": user, "assistant": assistant})
        # Ventana deslizante: conservar solo los últimos N pares
        if len(self._turns) > self.max_turns:
            self._turns = self._turns[-self.max_turns:]

    def to_messages(self) -> list[dict]:
        """Aplana los turnos a un array messages: [user, assistant, user, ...]."""
        messages: list[dict] = []
        for turn in self._turns:
            messages.append({"role": "user", "content": turn["user"]})
            messages.append({"role": "assistant", "content": turn["assistant"]})
        return messages

    def __len__(self) -> int:
        return len(self._turns)


class Session:
    """Una sesión conversacional: historial + metadata del proyecto."""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.history = ConversationHistory()
        self.metadata = ProjectMetadata()
        self.turn_count = 0
        self.last_observation: dict | None = None  # ultimo evento turn_observed


# Almacén en memoria del proceso (volátil a propósito en esta fase).
SESSIONS: dict[str, Session] = {}


def create_session() -> Session:
    """Crea una sesión vacía con un UUID v4 y la registra en el store."""
    session_id = str(uuid.uuid4())
    session = Session(session_id)
    SESSIONS[session_id] = session
    return session


def get_session(session_id: str) -> Session | None:
    """Devuelve la sesión o None si no existe."""
    return SESSIONS.get(session_id)
