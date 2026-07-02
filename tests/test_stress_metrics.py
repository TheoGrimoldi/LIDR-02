"""Tests unitarios de las métricas del stress test (una que pasa, una que falla, límite)."""

from evals.stress.metrics import (
    CostBudgetMetric,
    LatencyBudgetMetric,
    MemoryDriftMetric,
)


def test_latency_budget_pass_and_fail():
    metric = LatencyBudgetMetric(budget_ms=4000)
    assert metric.evaluate({"latency_ms": 1200}).passed is True
    assert metric.evaluate({"latency_ms": 8000}).passed is False


def test_cost_budget_boundary():
    metric = CostBudgetMetric(budget_usd=0.01)
    # dato límite: exactamente en el presupuesto -> pasa (<=)
    assert metric.evaluate({"cost_usd": 0.01}).passed is True
    assert metric.evaluate({"cost_usd": 0.011}).passed is False


def test_memory_drift_found_and_missing():
    snapshot = {
        "project_metadata": {
            "project_name": "Nimbus",
            "mentioned_technologies": ["Flutter", "PostgreSQL"],
        }
    }
    assert MemoryDriftMetric("Nimbus").evaluate(snapshot).passed is True
    assert MemoryDriftMetric("flutter").evaluate(snapshot).passed is True  # case-insensitive
    assert MemoryDriftMetric("Django").evaluate(snapshot).passed is False
