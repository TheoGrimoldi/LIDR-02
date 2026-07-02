# REPORT — Stress test del CAG

- Filas totales: **99**
- Presupuestos: latencia ≤ 4000 ms · costo ≤ $0.01/turno
- **Nota de alcance:** este es el CAG *base* (sesión 5). No implementa summarizer, anclas, tier dinámico ni caché; esos campos van en `0`/`none`. Las curvas miden el CAG real de este repo. Los KB de adjunto refieren a longitud de texto extraído.

## 1. Tabla resumen

| grupo | filas | P50 lat (ms) | P95 lat (ms) | costo total (USD) | recall medio |
|---|---|---|---|---|---|
| attachment 0KB | 3 | 4448 | 4521 | 0.00779 | 0.00 |
| attachment 100KB | 3 | 5695 | 6201 | 0.05981 | 0.00 |
| attachment 20KB | 3 | 5374 | 5723 | 0.02552 | 0.00 |
| attachment 50KB | 3 | 5065 | 5347 | 0.05086 | 0.00 |
| attachment 5KB | 3 | 5708 | 7887 | 0.01299 | 0.00 |
| contradiction | 24 | 7738 | 11205 | 0.22172 | 0.79 |
| growing | 36 | 6022 | 8534 | 0.37821 | 0.98 |
| pivot | 24 | 7439 | 9070 | 0.22913 | 0.93 |

## 2. Curvas

### 2.1 Latencia vs tokens de entrada

| tokens_in (bin) | latencia media (ms) | n |
|---|---|---|
| 500–999 | 7038 | 12 |
| 1500–1999 | 6603 | 5 |
| 2000–2499 | 6402 | 7 |
| 2500–2999 | 7614 | 2 |
| 3000–3499 | 6873 | 7 |
| 3500–3999 | 8152 | 1 |
| 4000–4499 | 6954 | 8 |
| 4500–4999 | 11488 | 1 |
| 5000–5499 | 6708 | 8 |
| 5500–5999 | 9316 | 1 |
| 6000–6499 | 6369 | 10 |
| 6500–6999 | 9176 | 2 |
| 7000–7499 | 6231 | 21 |
| 7500–7999 | 7295 | 8 |
| 14500–14999 | 5134 | 3 |
| 17500–17999 | 5784 | 3 |

### 2.2 Costo acumulado vs turno (multi-turno)

**contradiction**

| turno | costo medio | costo acumulado |
|---|---|---|
| 1 | 0.00522 | 0.00522 |
| 2 | 0.00687 | 0.01209 |
| 3 | 0.00794 | 0.02003 |
| 4 | 0.00845 | 0.02848 |
| 5 | 0.00997 | 0.03844 |
| 6 | 0.01107 | 0.04951 |
| 7 | 0.01210 | 0.06161 |
| 8 | 0.01230 | 0.07391 |

**growing**

| turno | costo medio | costo acumulado |
|---|---|---|
| 1 | 0.00572 | 0.00572 |
| 2 | 0.00703 | 0.01275 |
| 3 | 0.00809 | 0.02084 |
| 4 | 0.00916 | 0.03000 |
| 5 | 0.01021 | 0.04021 |
| 6 | 0.01125 | 0.05145 |
| 7 | 0.01232 | 0.06378 |
| 8 | 0.01235 | 0.07613 |
| 9 | 0.01238 | 0.08851 |
| 10 | 0.01244 | 0.10095 |
| 11 | 0.01251 | 0.11347 |
| 12 | 0.01260 | 0.12607 |

**pivot**

| turno | costo medio | costo acumulado |
|---|---|---|
| 1 | 0.00568 | 0.00568 |
| 2 | 0.00699 | 0.01267 |
| 3 | 0.00804 | 0.02071 |
| 4 | 0.00913 | 0.02984 |
| 5 | 0.01026 | 0.04011 |
| 6 | 0.01134 | 0.05145 |
| 7 | 0.01243 | 0.06388 |
| 8 | 0.01250 | 0.07638 |

### 2.3 Recall de memoria vs N (turno)

**contradiction**

| turno (N) | recall medio |
|---|---|
| 1 | 1.00 |
| 2 | 1.00 |
| 3 | 0.67 |
| 4 | 0.75 |
| 5 | 0.80 |
| 6 | 0.67 |
| 7 | 0.71 |
| 8 | 0.75 |

**growing**

| turno (N) | recall medio |
|---|---|
| 1 | 1.00 |
| 2 | 1.00 |
| 3 | 1.00 |
| 4 | 1.00 |
| 5 | 1.00 |
| 6 | 1.00 |
| 7 | 0.95 |
| 8 | 0.96 |
| 9 | 0.96 |
| 10 | 0.97 |
| 11 | 0.97 |
| 12 | 0.97 |

**pivot**

| turno (N) | recall medio |
|---|---|
| 1 | 1.00 |
| 2 | 1.00 |
| 3 | 1.00 |
| 4 | 1.00 |
| 5 | 0.87 |
| 6 | 0.89 |
| 7 | 0.86 |
| 8 | 0.83 |

## 3. Lectura: ¿dónde empieza a romperse mi CAG?

**Costo y latencia suben juntos, turno a turno.** En *growing*, el costo del turno 12 multiplica por ~**2.2x** el del turno 1 ($0.00572 → $0.01260), y una conversación de 12 turnos acumula ~**$0.126**. Pero la dimensión que se rompe primero y más fuerte es la **latencia**: el presupuesto de 4000 ms se supera prácticamente siempre — el P95 de *contradiction* llega a **11.205 ms (2.8x el budget)** y hasta el baseline sin adjunto (0KB) tiene P50 de 4448 ms. No es un pico puntual: es el piso que sube porque cada turno reenvía historial + `project_metadata` acumulados.

**La memoria degrada en silencio, y de forma desigual según la conversación.** Un proyecto que crece de forma coherente (*growing*) retiene casi todo (recall 0.95–0.97 al turno 12). Pero cuando la conversación **pivota** (React→Flutter en el turno 5) el recall cae a ~0.83–0.89, y cuando se **contradice** (presupuesto 30k→80k) baja a **0.67**: el sistema no rompe, ningún test se pone rojo, pero empieza a olvidar y mezclar hechos. El caso más nítido es el de adjuntos: el requisito clave embebido en el PDF (*"10000 usuarios concurrentes"*) **nunca se refleja en la estimación — recall 0.0 en los 5 tamaños**, mientras el costo del adjunto crece ~**7.5x** ($0.0026 → $0.02) y a 100KB el texto se trunca a 60.000 chars. Ese es el límite exacto que justifica **RAG**: cuanto más metés en el contexto, más caro sale y más se diluye el hecho relevante. RAG recupera el chunk que importa en vez de confiar en que todo quepa —y sobreviva— dentro de la ventana.
