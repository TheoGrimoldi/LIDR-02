"""
Métricas del stress test.

Determinismo > sofisticación: match exacto (case-insensitive), sin embeddings ni
LLM-as-judge. Se ubican en evals/stress/ (no en un evals/metrics.py general)
porque dependen del shape de `turn_observed` y del snapshot de sesión, no de un
EstimationResult. (Justificado en el REPORT.)

Todas devuelven el mismo MetricResult (name, score, passed, details) que sería el
patrón del framework de evals.
"""

from dataclasses import dataclass, field


@dataclass
class MetricResult:
    name: str
    score: float
    passed: bool
    details: dict = field(default_factory=dict)


class LatencyBudgetMetric:
    """1.0 si latency_ms <= budget_ms; 0.0 si no."""

    def __init__(self, budget_ms: int):
        self.budget_ms = budget_ms

    def evaluate(self, observation: dict) -> MetricResult:
        latency = observation.get("latency_ms", 0.0)
        passed = latency <= self.budget_ms
        return MetricResult(
            name="latency_budget",
            score=1.0 if passed else 0.0,
            passed=passed,
            details={"latency_ms": latency, "budget_ms": self.budget_ms},
        )


class CostBudgetMetric:
    """1.0 si cost_usd <= budget_usd; 0.0 si no."""

    def __init__(self, budget_usd: float):
        self.budget_usd = budget_usd

    def evaluate(self, observation: dict) -> MetricResult:
        cost = observation.get("cost_usd", 0.0)
        passed = cost <= self.budget_usd
        return MetricResult(
            name="cost_budget",
            score=1.0 if passed else 0.0,
            passed=passed,
            details={"cost_usd": cost, "budget_usd": self.budget_usd},
        )


class MemoryDriftMetric:
    """
    1.0 si el `fact` aparece (case-insensitive) en alguno de los campos indicados
    del snapshot (summary / anchors / project_metadata); 0.0 si no.
    """

    def __init__(self, fact: str, where: list[str] | None = None):
        self.fact = fact
        self.where = where or ["summary", "anchors", "metadata"]

    def evaluate(self, session_snapshot: dict) -> MetricResult:
        needle = self.fact.lower()
        haystacks = []
        if "summary" in self.where:
            haystacks.append(str(session_snapshot.get("summary", "")))
        if "anchors" in self.where:
            haystacks.append(str(session_snapshot.get("anchors", "")))
        if "metadata" in self.where:
            haystacks.append(str(session_snapshot.get("project_metadata", "")))

        found = any(needle in h.lower() for h in haystacks)
        return MetricResult(
            name="memory_drift",
            score=1.0 if found else 0.0,
            passed=found,
            details={"fact": self.fact, "found": found},
        )
