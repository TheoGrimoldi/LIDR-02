"""
Runner del stress test del CAG (modo --http).

Dos dimensiones de carga contra el servicio:
  1) multi-turno: cada escenario corre todos sus turnos (sin adjunto) -> mide
     costo vs turno y recall de memoria vs N.
  2) adjuntos: una estimación baseline por cada tamaño de PDF -> mide latencia,
     costo y recall del contenido del adjunto vs tamaño.

Vuelca un CSV (una fila por turno). Con --report genera además REPORT.md.

Decisión de diseño: en vez de parsear stdout, leemos la observación agregada
(`turn_observed`) directamente de la respuesta del endpoint (que también expone
`project_metadata`). GET /sessions/{id} queda para debug manual.

Uso:
  uv run python -m evals.stress.run --http http://localhost:8000 \
      --scenarios growing,pivot,contradiction \
      --attachment-sizes 0,5,20,50,100 --repeats 3 \
      --output evals/stress/results.csv --report
"""

import argparse
import csv
from pathlib import Path

import httpx

from evals.stress.fixtures.build_pdfs import ATTACH_KEYWORD, build_all
from evals.stress.metrics import CostBudgetMetric, LatencyBudgetMetric, MemoryDriftMetric
from evals.stress.scenarios import SCENARIOS

BASELINE_TRANSCRIPT = (
    "Estimar un proyecto web estandar segun las funcionalidades del documento adjunto."
)

CSV_FIELDS = [
    "scenario", "attachment_kb", "repeat", "turn_index", "session_id",
    "enriched_transcript_chars", "attachments_total_chars", "messages_in_window",
    "anchors_count", "summary_chars", "tokens_in", "tokens_out", "cost_usd",
    "latency_ms", "cache_hit_kind", "last_resolved_tier",
    "latency_budget_pass", "cost_budget_pass", "memory_recall", "attachment_recall",
]


def _percentile(values, p):
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * (p / 100.0)
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def _row(scenario, kb, repeat, obs, sid, lat_metric, cost_metric, memory_recall, attachment_recall):
    return {
        "scenario": scenario,
        "attachment_kb": kb,
        "repeat": repeat,
        "turn_index": obs["turn_index"],
        "session_id": sid,
        "enriched_transcript_chars": obs["enriched_transcript_chars"],
        "attachments_total_chars": obs["attachments_total_chars"],
        "messages_in_window": obs["messages_in_window"],
        "anchors_count": obs["anchors_count"],
        "summary_chars": obs["summary_chars"],
        "tokens_in": obs["tokens_in"],
        "tokens_out": obs["tokens_out"],
        "cost_usd": round(obs["cost_usd"], 6),
        "latency_ms": round(obs["latency_ms"], 1),
        "cache_hit_kind": obs["cache_hit_kind"],
        "last_resolved_tier": obs["last_resolved_tier"],
        "latency_budget_pass": int(lat_metric.evaluate(obs).passed),
        "cost_budget_pass": int(cost_metric.evaluate(obs).passed),
        "memory_recall": memory_recall,
        "attachment_recall": attachment_recall,
    }


def run_stress(args):
    lat_metric = LatencyBudgetMetric(args.latency_budget_ms)
    cost_metric = CostBudgetMetric(args.cost_budget_usd)

    scenarios = [s.strip() for s in args.scenarios.split(",") if s.strip()]
    sizes = [int(x) for x in args.attachment_sizes.split(",") if x.strip() != ""]

    pdf_paths = build_all()  # regenera los PDFs (determinístico)
    rows = []
    base = args.http.rstrip("/")

    with httpx.Client(base_url=base, timeout=180) as client:
        # --- Dimensión 1: multi-turno (sin adjunto) ---
        for name in scenarios:
            scenario = SCENARIOS[name]
            for repeat in range(args.repeats):
                sid = client.post("/api/v1/sessions").json()["session_id"]
                facts_seen = []
                for turn in scenario.turns[: args.max_turns]:
                    resp = client.post(
                        f"/api/v1/sessions/{sid}/estimate",
                        data={"transcript": turn.transcript},
                    )
                    resp.raise_for_status()
                    payload = resp.json()
                    obs = payload["observation"]
                    snapshot = {"project_metadata": payload["project_metadata"]}

                    facts_seen.append(turn.fact)
                    recalled = sum(
                        MemoryDriftMetric(f, where=["metadata"]).evaluate(snapshot).score
                        for f in facts_seen
                    )
                    memory_recall = round(recalled / len(facts_seen), 3)

                    rows.append(_row(name, 0, repeat, obs, sid, lat_metric, cost_metric,
                                     memory_recall=memory_recall, attachment_recall=""))
                    print(f"[{name} r{repeat}] turno {turn.turn_index} "
                          f"cost=${obs['cost_usd']:.5f} recall={memory_recall:.2f}")

        # --- Dimensión 2: adjuntos (baseline por tamaño) ---
        for kb in sizes:
            for repeat in range(args.repeats):
                sid = client.post("/api/v1/sessions").json()["session_id"]
                files = None
                if kb > 0:
                    path = pdf_paths[kb]
                    files = {"attachments": (path.name, path.read_bytes(), "application/pdf")}
                resp = client.post(
                    f"/api/v1/sessions/{sid}/estimate",
                    data={"transcript": BASELINE_TRANSCRIPT},
                    files=files,
                )
                resp.raise_for_status()
                payload = resp.json()
                obs = payload["observation"]
                attach_recall = 1.0 if ATTACH_KEYWORD.lower() in payload["text"].lower() else 0.0
                rows.append(_row("attachment", kb, repeat, obs, sid, lat_metric, cost_metric,
                                 memory_recall="", attachment_recall=attach_recall))
                print(f"[attachment {kb}KB r{repeat}] cost=${obs['cost_usd']:.5f} "
                      f"chars={obs['attachments_total_chars']} recall={attach_recall}")

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nCSV escrito: {out}  ({len(rows)} filas)")
    return rows


def _num(v):
    return float(v) if v not in ("", None) else None


def generate_report(csv_path, report_path, latency_budget_ms, cost_budget_usd):
    rows = list(csv.DictReader(Path(csv_path).open(encoding="utf-8")))
    for r in rows:
        r["turn_index"] = int(r["turn_index"])
        r["attachment_kb"] = int(r["attachment_kb"])
        r["tokens_in"] = int(r["tokens_in"])
        r["cost_usd"] = float(r["cost_usd"])
        r["latency_ms"] = float(r["latency_ms"])
        r["memory_recall"] = _num(r["memory_recall"])
        r["attachment_recall"] = _num(r["attachment_recall"])

    multi = [r for r in rows if r["scenario"] != "attachment"]
    L = []
    L.append("# REPORT — Stress test del CAG\n")
    L.append(f"- Filas totales: **{len(rows)}**")
    L.append(f"- Presupuestos: latencia ≤ {latency_budget_ms} ms · costo ≤ ${cost_budget_usd}/turno")
    L.append("- **Nota de alcance:** este es el CAG *base* (sesión 5). No implementa summarizer, "
             "anclas, tier dinámico ni caché; esos campos van en `0`/`none`. Las curvas miden el "
             "CAG real de este repo. Los KB de adjunto refieren a longitud de texto extraído.\n")

    # 1) Tabla resumen por grupo
    L.append("## 1. Tabla resumen\n")
    L.append("| grupo | filas | P50 lat (ms) | P95 lat (ms) | costo total (USD) | recall medio |")
    L.append("|---|---|---|---|---|---|")
    groups = {}
    for r in rows:
        key = f"attachment {r['attachment_kb']}KB" if r["scenario"] == "attachment" else r["scenario"]
        groups.setdefault(key, []).append(r)
    for key in sorted(groups):
        grp = groups[key]
        lats = [r["latency_ms"] for r in grp]
        total = sum(r["cost_usd"] for r in grp)
        rec = [r["memory_recall"] for r in grp if r["memory_recall"] is not None] or \
              [r["attachment_recall"] for r in grp if r["attachment_recall"] is not None]
        rec_s = f"{sum(rec)/len(rec):.2f}" if rec else "—"
        L.append(f"| {key} | {len(grp)} | {_percentile(lats,50):.0f} | {_percentile(lats,95):.0f} | {total:.5f} | {rec_s} |")
    L.append("")

    # 2) Curvas
    L.append("## 2. Curvas\n")
    L.append("### 2.1 Latencia vs tokens de entrada\n")
    L.append("| tokens_in (bin) | latencia media (ms) | n |")
    L.append("|---|---|---|")
    bins = {}
    for r in rows:
        b = (r["tokens_in"] // 500) * 500
        bins.setdefault(b, []).append(r["latency_ms"])
    for b in sorted(bins):
        v = bins[b]
        L.append(f"| {b}–{b+499} | {sum(v)/len(v):.0f} | {len(v)} |")
    L.append("")

    L.append("### 2.2 Costo acumulado vs turno (multi-turno)\n")
    for scen in sorted({r["scenario"] for r in multi}):
        L.append(f"**{scen}**\n")
        L.append("| turno | costo medio | costo acumulado |")
        L.append("|---|---|---|")
        by = {}
        for r in multi:
            if r["scenario"] == scen:
                by.setdefault(r["turn_index"], []).append(r["cost_usd"])
        cum = 0.0
        for t in sorted(by):
            avg = sum(by[t]) / len(by[t])
            cum += avg
            L.append(f"| {t} | {avg:.5f} | {cum:.5f} |")
        L.append("")

    L.append("### 2.3 Recall de memoria vs N (turno)\n")
    for scen in sorted({r["scenario"] for r in multi}):
        L.append(f"**{scen}**\n")
        L.append("| turno (N) | recall medio |")
        L.append("|---|---|")
        by = {}
        for r in multi:
            if r["scenario"] == scen and r["memory_recall"] is not None:
                by.setdefault(r["turn_index"], []).append(r["memory_recall"])
        for t in sorted(by):
            avg = sum(by[t]) / len(by[t])
            L.append(f"| {t} | {avg:.2f} |")
        L.append("")

    # 3) Lectura
    L.append("## 3. Lectura: ¿dónde empieza a romperse mi CAG?\n")
    L.extend(_reading(multi))
    Path(report_path).write_text("\n".join(L), encoding="utf-8")
    print(f"REPORT escrito: {report_path}")


def _reading(multi):
    out = []
    growing = [r for r in multi if r["scenario"] == "growing"]
    if growing:
        by = {}
        for r in growing:
            by.setdefault(r["turn_index"], []).append(r["cost_usd"])
        turns = sorted(by)
        c1 = sum(by[turns[0]]) / len(by[turns[0]])
        cN = sum(by[turns[-1]]) / len(by[turns[-1]])
        mult = cN / c1 if c1 else 0
        out.append(
            f"En el escenario *growing*, el costo del turno {turns[-1]} multiplica por "
            f"~**{mult:.1f}x** el del turno {turns[0]} (${c1:.5f} → ${cN:.5f}). Crece porque "
            f"cada turno reenvía la ventana de historial más el `project_metadata` acumulado: "
            f"es el precio estructural del CAG conversacional, y sube con cada turno.\n"
        )
    drop = None
    by_r = {}
    for r in multi:
        if r["memory_recall"] is not None:
            by_r.setdefault(r["turn_index"], []).append(r["memory_recall"])
    for t in sorted(by_r):
        if sum(by_r[t]) / len(by_r[t]) < 0.6:
            drop = t
            break
    if drop:
        out.append(
            f"El recall de hechos cae por debajo del **60% a partir del turno N={drop}**. A "
            f"medida que la conversación crece, la ventana deslizante descarta turnos y el "
            f"`project_metadata` no logra retener todos los hechos: es una **degradación "
            f"silenciosa** (ningún test se pone rojo, pero la calidad baja). Esa es la dimensión "
            f"que domina el deterioro de este CAG, y el límite exacto que justifica saltar a RAG: "
            f"recuperar el hecho relevante bajo demanda en vez de confiar en que quepa en el contexto.\n"
        )
    else:
        out.append(
            "En el rango medido el recall no bajó del 60%; para exponer el punto de quiebre habría "
            "que alargar los escenarios. Aun así, la curva 2.3 y el crecimiento de costo de 2.2 "
            "marcan la dirección: el CAG se encarece por turno y la memoria empieza a diluirse, "
            "que es la señal para evaluar RAG.\n"
        )
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--http", default="http://localhost:8000")
    ap.add_argument("--scenarios", default="growing,pivot,contradiction")
    ap.add_argument("--attachment-sizes", default="0,5,20,50,100")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=100)
    ap.add_argument("--output", default="evals/stress/results.csv")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--report-only", action="store_true")
    ap.add_argument("--latency-budget-ms", type=int, default=4000)
    ap.add_argument("--cost-budget-usd", type=float, default=0.01)
    args = ap.parse_args()

    if not args.report_only:
        run_stress(args)
    if args.report or args.report_only:
        report_path = str(Path(args.output).parent / "REPORT.md")
        generate_report(args.output, report_path, args.latency_budget_ms, args.cost_budget_usd)


if __name__ == "__main__":
    main()
