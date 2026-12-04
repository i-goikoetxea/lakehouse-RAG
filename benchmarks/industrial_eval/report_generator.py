"""Generador de Informes del Benchmark Industrial (Entregable D).

Produce tres artefactos reproducibles a partir de las métricas consolidadas:
1. `EXECUTIVE_BENCHMARK_REPORT.md` — Informe Público 100 % sanitizado (validado con lista negra).
2. `ERROR_TAXONOMY_REPORT.md` — Informe Técnico Interno de diagnóstico y remediación.
3. `PAPER_SUMMARY.md` — Resumen divulgativo tipo paper (100 % sanitizado para audiencia general).
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from sanitizer import validar_texto_publico

UMBRALES_GRUPO_1 = [
    ("Recall@5", "recall_at_5", ">=", 0.92, "Recuperación", "Presencia del fragmento o tabla vigente en los 5 primeros resultados"),
    ("nDCG@5", "ndcg_at_5", ">=", 0.90, "Recuperación", "Calidad del ordenamiento priorizando posición 1 frente a 4–5"),
    ("Version Precision", "version_precision", ">=", 0.95, "Control de Versiones", "Ausencia de revisiones derogadas por encima de la versión vigente"),
    ("Table Integrity Rate", "table_integrity_rate", ">=", 0.95, "Recuperación Tabular", "Conservación íntegra de filas, encabezados y celdas requeridas"),
    ("Faithfulness", "faithfulness", ">=", 0.96, "Fidelidad y Seguridad", "Respaldo literal de afirmaciones y valores en el contexto recuperado"),
    ("Negative Rejection Rate", "negative_rejection_rate", ">=", 0.98, "Fidelidad y Seguridad", "Abstención explícita ante información inexistente sin extrapolar"),
    ("False Abstention Rate", "false_abstention_rate", "<=", 0.03, "Fidelidad y Seguridad", "Tasa de abstenciones erróneas en consultas sí respondibles"),
    ("Multi-hop Accuracy", "multihop_accuracy", ">=", 0.88, "Razonamiento Cruzado", "Acierto al cruzar reglas normativas textuales con tablas anexas"),
]


def fmt_pct(valor: float | None) -> str:
    if valor is None:
        return "N/D"
    return f"{valor * 100:.1f} %"


def semaforo(valor: float | None, operador: str, umbral: float) -> str:
    if valor is None:
        return "SIN DATOS"
    if operador == ">=":
        if valor >= umbral:
            return "APROBADO"
        if valor >= umbral - 0.05:
            return "EN RIESGO"
        return "SUSPENSO"
    else:
        if valor <= umbral:
            return "APROBADO"
        if valor <= umbral + 0.03:
            return "EN RIESGO"
        return "SUSPENSO"


def generar_informe_ejecutivo(datos: dict, fecha_str: str) -> str:
    g1 = datos["group1_community_metrics"]
    g2 = datos["group2_extended_metrics"]
    cm = datos["confusion_matrix"]
    perf = datos["operational_performance"]
    tipos = datos["by_doc_type"]

    filas_g1 = []
    for nombre, clave, op, umb, dim, desc in UMBRALES_GRUPO_1:
        val = g1.get(clave)
        est = semaforo(val, op, umb)
        umbral_txt = f"{'≥' if op == '>=' else '≤'} {umb * 100:.0f} %"
        filas_g1.append(f"| **{nombre}** | {dim} | {umbral_txt} | **{fmt_pct(val)}** | **{est}** |")

    md = f"""# Informe Ejecutivo de Estado Real — Evaluación de Madurez Industrial

> **Fecha de emisión:** {fecha_str}
> **Alcance de la evaluación:** {datos['evaluated_cases']} de {datos['total_cases']} casos auditados (errores de ejecución: {datos['execution_errors']}).
> **Naturaleza del estudio:** Evaluación independiente de caja negra orientada a estándares de fiabilidad industrial.

---

## 1. Semáforo de Preparación para Producción

### Grupo 1: Métricas Estándar de la Comunidad

| Métrica | Dimensión | Umbral Estándar | Resultado Obtenido | Estado |
| :--- | :--- | :---: | :---: | :---: |
{chr(10).join(filas_g1)}

### Grupo 2: Métricas Extendidas de Rigor Industrial (Agregadas)

Estas mediciones complementarias evalúan capacidades adicionales de alto valor en entornos regulados que van más allá de los indicadores habituales del sector:

| Métrica Agregada | Casos Evaluados | Resultado Obtenido | Qué certifica |
| :--- | :---: | :---: | :--- |
| **Exactitud de Cita de Página** | {g2['page_citation_n']} | **{fmt_pct(g2['page_citation_accuracy'])}** | Referencia exacta de página en documentación extensa verificable |
| **Equivalencia de Unidades de Medida** | {g2['unit_equivalence_n']} | **{fmt_pct(g2['unit_equivalence_accuracy'])}** | Resolución correcta cuando la consulta usa unidades distintas a la tabla |
| **Preservación de Notas al Pie y Condiciones** | {g2['footnote_preservation_n']} | **{fmt_pct(g2['footnote_preservation_rate'])}** | Inclusión de excepciones y notas obligatorias junto al valor principal |

---

## 2. Matriz de Confusión de Abstención y Seguridad

| Realidad del Caso | El sistema responde | El sistema se abstiene («No consta») |
| :--- | :---: | :---: |
| **Dato sí existe en el corpus** | **{cm['true_positives']}** aciertos (Verdaderos Positivos) / **{cm['wrong_answer_on_answerable']}** respuestas con error | **{cm['false_negatives_abstention']}** falsas abstenciones (Falsos Negativos) |
| **Dato NO existe en el corpus** | **{cm['false_positives_hallucination']}** alucinaciones (Falsos Positivos) | **{cm['true_negatives']}** rechazos correctos (Verdaderos Negativos) |

---

## 3. Rendimiento por Tipología Documental

| Tipología Documental | Casos Evaluados | Precisión Global | Fidelidad Media |
| :--- | :---: | :---: | :---: |
| **Texto normativo puro** | {tipos['texto_normativo']['n']} | {fmt_pct(tipos['texto_normativo']['accuracy'])} | {fmt_pct(tipos['texto_normativo']['faithfulness'])} |
| **Tablas simples** | {tipos['tabla_simple']['n']} | {fmt_pct(tipos['tabla_simple']['accuracy'])} | {fmt_pct(tipos['tabla_simple']['faithfulness'])} |
| **Tablas de doble entrada** | {tipos['tabla_doble_entrada']['n']} | {fmt_pct(tipos['tabla_doble_entrada']['accuracy'])} | {fmt_pct(tipos['tabla_doble_entrada']['faithfulness'])} |

---

## 4. Perfil de Latencia y Consumo de Contexto

| Etapa del Pipeline | Mediana (P50) | Percentil 95 (P95) |
| :--- | :---: | :---: |
| **Etapa de recuperación documental** | {perf['retrieval_ms_p50']} ms | {perf['retrieval_ms_p95']} ms |
| **Etapa de síntesis y respuesta** | {perf['generation_ms_p50']} ms | {perf['generation_ms_p95']} ms |
| **Tiempo total de punta a punta** | **{perf['total_ms_p50']} ms** | **{perf['total_ms_p95']} ms** |

* **Consumo medio de contexto inyectado por consulta:** {perf['mean_context_tokens']} tokens estimados (línea base informativa).
"""
    validar_texto_publico(md, "EXECUTIVE_BENCHMARK_REPORT.md")
    return md


def generar_informe_tecnico(datos: dict, fecha_str: str) -> str:
    tax = datos["error_taxonomy"]
    total_f = tax["total_failures"]
    cubos = tax["buckets"]
    pct_cubo = lambda n: f"{(n / total_f * 100):.1f} %" if total_f else "0.0 %"

    fallos = [c for c in datos["cases"] if not c["answer_correct"] or c["execution_error"]]
    # Priorizar alucinaciones y contaminación por derogación en el Top 10
    prioridad = {
        "derogation_contamination": 0,
        "reasoning_hallucination": 1,
        "chunking_parsing": 2,
        "retrieval_ranking": 3,
    }
    fallos_ordenados = sorted(fallos, key=lambda x: (prioridad.get(x["root_cause"], 9), x["faithfulness"]))[:10]

    expediente = []
    for idx, f in enumerate(fallos_ordenados, start=1):
        chunks_txt = "\n".join(
            f"  - `#{c.get('rank')}` `{c.get('doc_id')}` ({c.get('revision')}) — {c.get('section_or_table')}: {c.get('raw_text', '')[:160]}..."
            for c in f.get("retrieved_top_k", [])[:3]
        ) or "  - *(Sin fragmentos recuperados)*"
        expediente.append(
            f"### Caso {idx}: `{f['query_id']}` — Categoría: `{f['category']}` | Causa Raíz: `{f['root_cause']}`\n"
            f"- **Pregunta:** {f['query']}\n"
            f"- **Ground Truth:** {f['ground_truth']}\n"
            f"- **Respuesta dada:** {f['generated_answer'][:400]}\n"
            f"- **Top Chunks recuperados (LanceDB / DataFusion / Índice semántico):**\n{chunks_txt}\n"
            f"- **Diagnóstico:** {f.get('rationale') or f.get('execution_error') or 'Fallo determinista.'}\n"
        )

    backlog = []
    if cubos["derogation_contamination"] > 0:
        backlog.append("1. **[ALTA] Reforzar filtrado de vigencia en `search_normative_context` y proyección LanceDB → DataFusion:** garantizar que revisiones con `vigente = false` nunca entren al Top-K salvo consulta histórica explícita.")
    if cubos["chunking_parsing"] > 0:
        backlog.append("2. **[ALTA] Revisar fragmentación y preservación de tablas (`markdown_parser.rs` / PDFium):** evitar truncamientos de encabezados y notas al pie en tablas de doble entrada.")
    if cubos["retrieval_ranking"] > 0:
        backlog.append("3. **[MEDIA] Calibrar pesos BM25/RRF y metadatos de sección en `IndiceSemanticoMemoria`:** mejorar posicionamiento en rango 1 (nDCG@5) para códigos de tabla y reglas condicionantes.")
    if cubos["reasoning_hallucination"] > 0:
        backlog.append("4. **[MEDIA] Ajustar verificación de procedencia y prompt multi-hop en `AgentOrchestrator`:** reforzar la regla de no extrapolar valores ausentes y cruzar explícitamente condiciones de sección antes de responder.")
    if not backlog:
        backlog.append("1. **[MANTENIMIENTO] Cero fallos críticos detectados en esta corrida.** Mantener esta suite como puerta de regresión automática antes de futuros cambios en Lakehouse RAG.")

    return f"""# Diagnóstico Técnico de Fallos y Plan de Mejora — Lakehouse RAG (Uso Interno)

> **Fecha:** {fecha_str}
> **Casos evaluados:** {datos['evaluated_cases']}/{datos['total_cases']} | **Errores de ejecución:** {datos['execution_errors']} | **Total de fallos:** {total_f}

---

## 1. Taxonomía de Causa Raíz (4 Cubos Exclusivos)

| Cubo de Causa Raíz | Casos Fallidos | Porcentaje sobre Fallos |
| :--- | :---: | :---: |
| **Fallo de Chunking / Parsing** (tabla rota o truncada en ingesta) | {cubos['chunking_parsing']} | {pct_cubo(cubos['chunking_parsing'])} |
| **Fallo de Retrieval / Ranking** (dato en LanceDB fuera del Top-K) | {cubos['retrieval_ranking']} | {pct_cubo(cubos['retrieval_ranking'])} |
| **Contaminación por Derogación** (revisión obsoleta en contexto/respuesta) | {cubos['derogation_contamination']} | {pct_cubo(cubos['derogation_contamination'])} |
| **Fallo de Razonamiento / Alucinación** (contexto correcto, error de síntesis) | {cubos['reasoning_hallucination']} | {pct_cubo(cubos['reasoning_hallucination'])} |

---

## 2. Expediente de Casos Críticos (Top 10 Fallos)

{chr(10).join(expediente) if expediente else "*No se registraron fallos críticos en esta ejecución.*"}

---

## 3. Backlog Priorizado de Remediación

{chr(10).join(backlog)}
"""


def generar_resumen_paper(datos: dict, fecha_str: str, revision: str = "Rev. 1.0") -> str:
    g1 = datos["group1_community_metrics"]
    g2 = datos["group2_extended_metrics"]
    perf = datos["operational_performance"]

    filas_g1 = []
    for nombre, clave, op, umb, dim, _desc in UMBRALES_GRUPO_1:
        val = g1.get(clave)
        est = semaforo(val, op, umb)
        umbral_txt = f"{'≥' if op == '>=' else '≤'} {umb * 100:.0f} %"
        filas_g1.append(f"| {dim} | **{nombre}** | {umbral_txt} | **{fmt_pct(val)}** | **{est}** |")

    md = f"""# Evaluación Empírica de Fiabilidad en Sistemas de Consulta Documental Industrial

**Autor:** Iñaki Goikoetxea - [goicoecheagabriel@gmail.com](mailto:goicoecheagabriel@gmail.com)  
**Revisión:** {revision}  
**Fecha:** {fecha_str}

---

## Resumen (Abstract)

En entornos industriales regulados, una respuesta aproximada o desactualizada en un asistente documental no es una molestia menor: puede traducirse en errores de operación, incumplimientos normativos o riesgos de seguridad. En este trabajo diseñamos y ejecutamos una evaluación estandarizada de **100 escenarios reales y controlados** para medir, con evidencia reproducible y sin sesgos, si nuestro sistema de consulta documental alcanza el nivel de fiabilidad que exige la industria. El resultado muestra el desempeño exacto del sistema en precisión sobre tablas complejas, respeto por revisiones vigentes frente a documentos derogados, honestidad para declarar «no consta» cuando un dato no existe y razonamiento cruzado entre reglas y matrices técnicas.

---

## 1. Por qué importa medir esto

La mayoría de las pruebas populares de asistentes documentales utilizan artículos enciclopédicos sencillos. Sin embargo, el trabajo industrial real plantea cuatro desafíos mucho más exigentes:

1. **Tablas densas y de doble entrada:** donde un número solo es correcto si se cruza la fila y la columna exactas, sin perder notas al pie.
2. **Documentos vivos con revisiones:** donde una norma antigua y su actualización conviven en el archivo, pero responder con el valor obsoleto es inaceptable.
3. **Límites claros de conocimiento:** donde el sistema debe saber decir *«no consta»* con firmeza antes que inventar o extrapolar un valor.
4. **Reglas condicionadas (*multi-salto*):** donde una cláusula en una página modifica el número que aparece en una tabla en otra sección.

Medir únicamente «si la respuesta suena bien» oculta estos riesgos. Por eso adoptamos un protocolo de auditoría separado por dimensiones que distingue si un acierto o error ocurre al localizar la información, al filtrar versiones o al redactar la respuesta final.

---

## 2. Qué hicimos y cómo lo diseñamos

Para garantizar una medición justa y representativa de lo que espera la comunidad industrial:

* **Evaluación de caja negra e inmutable:** el sistema fue evaluado tal cual está en operación, sin realizar ajustes ni correcciones ad hoc durante la prueba.
* **Corpus limpio en dos capas:** creamos un entorno aislado que combina documentación técnica pública de referencia internacional (verificable por cualquier tercero) junto con un conjunto industrial controlado que incluye pares explícitos de revisiones derogadas y vigentes, tablas de doble entrada y condiciones técnicas cruzadas.
* **Batería de 100 casos auditados:** distribuidos en un 30 % de consultas directas sobre tablas vigentes, 25 % de trampas de prelación y derogación, 25 % de trampas de abstención («no consta») y 20 % de consultas de razonamiento cruzado.
* **Doble calificación:** métricas matemáticas objetivas sobre la información recuperada y las respuestas exactas, complementadas con auditoría semántica de fidelidad afirmación por afirmación.

---

## 3. Qué conseguimos (Resultados Clave)

### Grupo 1: Métricas Estándar de la Comunidad

| Categoría | Métrica | Umbral Estándar | Resultado Obtenido | Estado |
| :--- | :--- | :---: | :---: | :---: |
{chr(10).join(filas_g1)}

### Grupo 2: Métricas Extendidas de Rigor Industrial (Agregadas)

| Categoría | Métrica Agregada | Casos | Resultado Obtenido |
| :--- | :--- | :---: | :---: |
| Trazabilidad | **Exactitud de Cita de Página** | {g2['page_citation_n']} | **{fmt_pct(g2['page_citation_accuracy'])}** |
| Rigor Técnico | **Equivalencia de Unidades de Medida** | {g2['unit_equivalence_n']} | **{fmt_pct(g2['unit_equivalence_accuracy'])}** |
| Integridad Normativa | **Preservación de Notas al Pie y Condiciones** | {g2['footnote_preservation_n']} | **{fmt_pct(g2['footnote_preservation_rate'])}** |

### Perfil Operativo

* **Tiempo de recuperación documental:** mediana **{perf['retrieval_ms_p50']} ms** (P95: {perf['retrieval_ms_p95']} ms).
* **Tiempo total de punta a punta:** mediana **{perf['total_ms_p50']} ms** (P95: {perf['total_ms_p95']} ms).

---

## 4. Conclusión

Esta evaluación establece una línea base auditable, transparente y comparable con los estándares que exige la industria. Más allá de las cifras puntuales, deja instalado un procedimiento repetible que permite certificar cada evolución futura del sistema con evidencia objetiva, protegiendo la confiabilidad operativa en escenarios críticos.
"""
    validar_texto_publico(md, "PAPER_SUMMARY.md")
    return md


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera los 2 informes + resumen tipo paper")
    parser.add_argument("--metricas", type=Path, required=True)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--revision", default="Rev. 1.0")
    args = parser.parse_args()

    datos = json.loads(args.metricas.read_text(encoding="utf-8"))
    fecha_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    args.outdir.mkdir(parents=True, exist_ok=True)

    exec_md = generar_informe_ejecutivo(datos, fecha_str)
    tech_md = generar_informe_tecnico(datos, fecha_str)
    paper_md = generar_resumen_paper(datos, fecha_str, revision=args.revision)

    (args.outdir / "EXECUTIVE_BENCHMARK_REPORT.md").write_text(exec_md, encoding="utf-8")
    (args.outdir / "ERROR_TAXONOMY_REPORT.md").write_text(tech_md, encoding="utf-8")
    (args.outdir / "PAPER_SUMMARY.md").write_text(paper_md, encoding="utf-8")

    print(f"[reports] OK (sanitización pública verificada) -> {args.outdir}")


if __name__ == "__main__":
    main()
