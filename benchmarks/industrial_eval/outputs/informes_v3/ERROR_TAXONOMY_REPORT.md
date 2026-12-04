# Diagnóstico Técnico de Fallos y Plan de Mejora — Lakehouse RAG (Uso Interno)

> **Fecha:** 2026-12-04
> **Casos evaluados:** 100/100 | **Errores de ejecución:** 0 | **Total de fallos:** 1

---

## 1. Taxonomía de Causa Raíz (4 Cubos Exclusivos)

| Cubo de Causa Raíz | Casos Fallidos | Porcentaje sobre Fallos |
| :--- | :---: | :---: |
| **Fallo de Chunking / Parsing** (tabla rota o truncada en ingesta) | 0 | 0.0 % |
| **Fallo de Retrieval / Ranking** (dato en LanceDB fuera del Top-K) | 0 | 0.0 % |
| **Contaminación por Derogación** (revisión obsoleta en contexto/respuesta) | 0 | 0.0 % |
| **Fallo de Razonamiento / Alucinación** (contexto correcto, error de síntesis) | 1 | 100.0 % |

---

## 2. Expediente de Casos Críticos (Top 10 Fallos)

### Caso 1: `PD-05` — Categoría: `preemption_derogation` | Causa Raíz: `reasoning_hallucination`
- **Pregunta:** En IND-CAL-01 vigente, ¿qué rol aprueba el certificado final de calibración y qué formato de registro se utiliza?
- **Ground Truth:** El Ingeniero de Confiabilidad aprueba el certificado y se usa el formato REG-CAL-02 (Rev. 02).
- **Respuesta dada:** **Respuesta:** en IND-CAL-01 (Rev. 02, vigente, fecha de vigor 2025-06-01, prelación 2), el **Ingeniero de Confiabilidad** aprueba el certificado final de calibración. No consta un formato de registro específico para ese certificado.

**Rol aprobador**
- El texto de la sección 4, «Registros y responsabilidades», dice literalmente: «El Técnico de Instrumentación registra cada calibración en el form
- **Top Chunks recuperados (LanceDB / DataFusion / Índice semántico):**
  - `#1` `IND-CAL-01` (Rev. 02) — IND-CAL-01 Procedimiento de Calibración de Transmisores de Presión y Caudal (Rev. 02) > 4. Registros y responsabilidades: El Técnico de Instrumentación registra cada calibración en el formato REG-CAL-02 y el Ingeniero de Confiabilidad aprueba el certificado final....
  - `#2` `IND-CAL-01` (Rev. 02) — IND-CAL-01 Procedimiento de Calibración de Transmisores de Presión y Caudal (Rev. 02) > 4. Registros y responsabilidades: Fase LIBERACION: Certificado final de calibración. Ejecutor: Ingeniero de Confiabilidad. Responsable: - (origen: NO_CONSTA). Registro: - -. Criterio: Aprobar el...
  - `#3` `IND-CAL-01` (Rev. 02) — IND-CAL-01 Procedimiento de Calibración de Transmisores de Presión y Caudal (Rev. 02) > 4. Registros y responsabilidades: Fase ENSAYO: Transmisores de presión y caudal (cada calibración). Ejecutor: Técnico de Instrumentación. Responsable: Ingeniero de Confiabilidad (origen: DECLARA...
- **Diagnóstico:** Identifica bien al Ingeniero de Confiabilidad y todo lo afirmado está respaldado por el contexto. Pero niega que conste formato para el certificado y no responde REG-CAL-02 (Rev. 02), que el ground truth sí espera; sobreabstención parcial por excesiva cautela.


---

## 3. Backlog Priorizado de Remediación

4. **[MEDIA] Ajustar verificación de procedencia y prompt multi-hop en `AgentOrchestrator`:** reforzar la regla de no extrapolar valores ausentes y cruzar explícitamente condiciones de sección antes de responder.
