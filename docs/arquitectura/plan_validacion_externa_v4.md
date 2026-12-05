# Plan de Validación Externa y Escalado (Hoja de Ruta v4)

> **Estado:** Documento de planificación futura (no ejecutar en esta sesión).  
> **Línea base actual:** Benchmark Industrial Rev. 3.0 (`haiku` vía API, 100 casos): **99/100** aciertos globales (`Recall@5` 100 %, `Version Precision` 100 %, `Table Integrity` 100 %, `Negative Rejection` 100 %, `False Abstention` 0 %, `Multi-hop` 100 %, `Exactitud de Cita de Página` 100 %, `Faithfulness` 95,3 %).

---

## 1. Propósito

Dar el salto desde una validación interna controlada (9 documentos, ~130 páginas) hacia una **certificación imparcial y reproducible por terceros**, comparable directamente con plataformas y benchmarks abiertos de la comunidad sin generar falsas expectativas.

---

## 2. Ecosistema de Datasets Imparciales y Referencias Públicas

| Recurso | Qué aporta a la evaluación imparcial | Repositorio / Fuente oficial |
| :--- | :--- | :--- |
| **FinanceBench (Patronus AI)** | 150 preguntas sobre PDFs reales de reportes SEC con tablas financieras y cifras exactas (donde RAG vectorial estándar con GPT-4-Turbo falló/rechazó ~81 %). | https://github.com/patronus-ai/financebench |
| **RGB (Chen et al., AAAI)** | Dataset abierto para medir *Negative Rejection*, *Noise Robustness*, *Information Integration* y *Counterfactual Robustness*. | https://github.com/chen700564/RGB |
| **CRAG (Meta FAIR)** | 4.409 pares Q&A con penalización estricta a alucinaciones sobre conocimiento dinámico y de cola larga. | https://github.com/facebookresearch/CRAG |
| **Normativa pública (ASSIST DLA / NIST / OSHA)** | PDFs técnicos reales de dominio público verificables por SHA-256 (como `MIL-STD-882E w/Change 1` ya integrada en `benchmarks/manifiesto_datasets.json`). | https://quicksearch.dla.mil/qsDocDetails.aspx?ident_number=36027 |

### Plataformas y frameworks de referencia para comparar prácticas
* **Vectara** (HHEM / FaithJudge y grounding de baja alucinación): https://github.com/vectara
* **Contextual AI** (calibración de contexto contra ruido y conflictos): https://github.com/ContextualAI
* **LlamaIndex** (orquestación modular y Agentic RAG): https://github.com/run-llama/llama_index

---

## 3. Pipeline Futuro en 4 Pasos (v4)

### Paso A — Benchmark externo ajeno (cero sesgo de autoría)
* **Acción:** Construir un adaptador de ingesta y evaluación en `benchmarks/` que descargue por hash (sin versionar corpus externo) un bloque representativo de **FinanceBench** (PDFs reales con tablas densas) y el split oficial en inglés de **RGB** (*Negative Rejection* + *Noise Robustness*).
* **Criterio de salida:** Superar ≥ 85 % de exactitud numérica estricta en FinanceBench (frente al ~19 % de un RAG vectorial ingenuo) y ≥ 95 % en *Negative Rejection* sobre RGB oficial, usando tanto `haiku` como `sonnet`.

### Paso B — Prueba de estrés por escala (300–500 documentos distractores)
* **Acción:** Repetir exactamente la batería actual de 100 casos (`golden_dataset.jsonl`), pero poblando el mismo centro con **300–500 documentos técnicos distractores** de dominio público.
* **Qué valida:** Si `Recall@5`, `nDCG@5`, `Version Precision` y la latencia de búsqueda en memoria (`retrieval_ms`) resisten el ruido masivo de escala.
* **Criterio de salida:** `Recall@5` ≥ 92 % y `Version Precision` ≥ 95 % bajo ruido masivo; si `nDCG@5` cae por debajo de 90 %, evaluar la incorporación de un paso de *re-ranking* ligero (cross-encoder local o API) antes del Top-5.

### Paso C — Optimización de latencia operativa (`P50 < 5–6 s`)
* **Acción:** Auditar en las trazas cuántas rondas de herramientas consume cada consulta (especialmente llamadas fallidas previas a `inspect_lakehouse_catalog` o `lookup_double_entry_table` antes de acertar el `tabla_id`) y reducir rebotes innecesarios.
* **Criterio de salida:** Bajar la mediana de punta a punta (`total_ms_p50`) de ~11,0 s a **≤ 5,5 s** con `haiku`, sin sacrificar precisión ni `Negative Rejection`.

### Paso D — Reproducibilidad abierta de caja negra
* **Acción:** Empaquetar un comando único de reproducción que:
  1. Descargue y valide por SHA-256 los datasets públicos externos.
  2. Ejecute el binario en caja negra sobre un centro limpio temporal.
  3. Genere trazas crudas, métricas deterministas/semánticas e informe público 100 % sanitizado (pasando el validador de lista negra).
* **Criterio de salida:** Cualquier tercero o cliente piloto puede replicar el resultado de extremo a extremo o sustituir el corpus por sus propios documentos ciegos.
