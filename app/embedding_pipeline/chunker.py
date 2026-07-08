"""
Chunker estructural para presupuestos JSON.

Estrategia: UN componente del presupuesto = UN chunk. El texto del chunk prepende
el contexto del presupuesto padre (proyecto, sector, año, tech) para que el
componente no pierda la pista de a quién pertenece (contextual chunk headers).
Sin overlap ni fixed-size splitting: confiamos en la estructura del JSON.
"""

import tiktoken

from app.embedding_pipeline.schemas import Budget, BudgetComponent, Chunk

_MODEL = "text-embedding-3-small"


class JSONStructuralChunker:
    def __init__(self, model: str = _MODEL):
        try:
            self._encoding = tiktoken.encoding_for_model(model)
        except KeyError:
            self._encoding = tiktoken.get_encoding("cl100k_base")

    def chunk(self, budgets: list[Budget]) -> list[Chunk]:
        chunks: list[Chunk] = []
        for budget in budgets:
            for component in budget.components:
                text = self._render(budget, component)
                chunks.append(
                    Chunk(
                        chunk_id=f"{budget.budget_id}::{component.component_id}",
                        text=text,
                        metadata={
                            "budget_id": budget.budget_id,
                            "component_id": component.component_id,
                            "client_sector": budget.client_metadata.sector,
                            "main_technology": budget.main_technology,
                            "year": budget.year,
                            "complexity": component.complexity,
                            "estimated_hours": component.estimated_hours,
                        },
                        token_count=len(self._encoding.encode(text)),
                    )
                )
        return chunks

    def _render(self, budget: Budget, component: BudgetComponent) -> str:
        return (
            f"[Project: {budget.project_summary}]\n"
            f"[Client sector: {budget.client_metadata.sector} | "
            f"Year: {budget.year} | Main tech: {budget.main_technology}]\n\n"
            f"Component: {component.name}\n"
            f"Description: {component.description}\n"
            f"Tech stack: {', '.join(component.tech_stack)}\n"
            f"Complexity: {component.complexity}\n"
            f"Estimated hours: {component.estimated_hours}"
        )
