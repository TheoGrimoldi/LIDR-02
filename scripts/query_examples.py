"""
Ejecuta 5 queries representativas contra POST /search y formatea el top-5.

Reemplaza al compare.py de la sesion 07 (que comparaba pares de textos sueltos).
Requiere el servidor corriendo y el corpus ya ingestado (scripts/seed.py).

Uso:
  uv run python scripts/query_examples.py
"""

import httpx

QUERIES = [
    ("1. Componente directo conocido (sanity check)",
     "REST API development with JWT authentication for financial sector"),
    ("2. Reformulacion semantica (mismo sentido, otras palabras)",
     "secure backend service with token-based access control for banking applications"),
    ("3. Dominio distinto (no deberia estar en el corpus)",
     "mobile application for restaurant reservations"),
    ("4. Consulta ambigua (corta y generica)",
     "integration with external system"),
    ("5. Consulta muy especifica (vocabulario tecnico preciso)",
     "migration from monolith to microservices architecture using Kubernetes"),
]


def main():
    with httpx.Client(base_url="http://localhost:8000", timeout=60) as client:
        for label, query in QUERIES:
            resp = client.post("/search", json={"query": query, "k": 5})
            resp.raise_for_status()
            data = resp.json()
            print("=" * 92)
            print(label)
            print(f'Query: "{query}"   (search_time_ms={data["search_time_ms"]})')
            print("-" * 92)
            for i, res in enumerate(data["results"], 1):
                content = res["content"].replace("\n", " ")[:120]
                print(f"  {i}. chunk_id={res['chunk_id']:>4}  dist={res['distance']:.4f}  "
                      f"[{res['chunk_type']}]  {content}")
            print()


if __name__ == "__main__":
    main()
