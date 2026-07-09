"""
Seed del corpus: ingesta los 15 presupuestos de data/budgets_sample.json,
cada uno como un documento, vía POST /embeddings/ingest.

Requiere el servidor corriendo (uv run uvicorn app.main:app).
"""

import json

import httpx


def main():
    budgets = json.load(open("data/budgets_sample.json", encoding="utf-8"))
    with httpx.Client(base_url="http://localhost:8000", timeout=180) as client:
        for budget in budgets:
            payload = {
                "source_path": f"data/budgets/{budget['budget_id']}.json",
                "document_type": "historical_budget",
                "content": budget,
            }
            resp = client.post("/embeddings/ingest", json=payload)
            print(resp.status_code, resp.json())


if __name__ == "__main__":
    main()
