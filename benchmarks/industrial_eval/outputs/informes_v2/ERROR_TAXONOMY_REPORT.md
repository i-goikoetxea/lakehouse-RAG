# Diagnóstico Técnico de Fallos y Plan de Mejora — Lakehouse RAG (Uso Interno)

> **Fecha:** 2026-12-04
> **Casos evaluados:** 100/100 | **Errores de ejecución:** 0 | **Total de fallos:** 2

---

## 1. Taxonomía de Causa Raíz (4 Cubos Exclusivos)

| Cubo de Causa Raíz | Casos Fallidos | Porcentaje sobre Fallos |
| :--- | :---: | :---: |
| **Fallo de Chunking / Parsing** (tabla rota o truncada en ingesta) | 0 | 0.0 % |
| **Fallo de Retrieval / Ranking** (dato en LanceDB fuera del Top-K) | 0 | 0.0 % |
| **Contaminación por Derogación** (revisión obsoleta en contexto/respuesta) | 0 | 0.0 % |
| **Fallo de Razonamiento / Alucinación** (contexto correcto, error de síntesis) | 2 | 100.0 % |

---

## 2. Expediente de Casos Críticos (Top 10 Fallos)

### Caso 1: `MH-12` — Categoría: `multi_hop` | Causa Raíz: `reasoning_hallucination`
- **Pregunta:** En IND-SOL-02 vigente, un acero Grupo P-1 de 18 mm de espesor tiene CE de 0,45 %. ¿Qué temperatura mínima de precalentamiento debe aplicarse?
- **Ground Truth:** 80 °C (50 °C de la Tabla 2-A más 30 °C por CE > 0,42 % según Sección 4).
- **Respuesta dada:** **Resultado: 50 °C** para acero Grupo P-1 (acero al carbono) de 18 mm de espesor nominal, según IND-SOL-02, Rev. 02 (vigente), Tabla 2-A «Temperatura mínima de precalentamiento (°C) según espesor nominal y grupo de aleación», celda IND-SOL-02@v2-CEL-0000.

- **Rango aplicable:** x ≤ 20 mm, y = Grupo P-1.
- **Nota obligatoria (*):** «Si la temperatura ambiente es inferior a 10 °C o la humedad relat
- **Top Chunks recuperados (LanceDB / DataFusion / Índice semántico):**
  - `#1` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 4. Condiciones especiales de metalurgia y servicio: - Cuando el carbono equivalente (CE) del acero Grupo P-1 supere 0,42 %, la temperatura mínima de precalentamiento de la Tabla 2-A debe incrementarse en 30 °C.
-...
  - `#2` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 2. Precalentamiento mínimo: Tabla 2-A. Temperatura mínima de precalentamiento (°C) según espesor nominal y grupo de aleación.

| Espesor nominal (mm) | Grupo P-1 (Acero al carbono) | Grupo...
  - `#3` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 3. Tratamiento térmico post-soldeo (PWHT): Tabla 2-B. Tiempo mínimo de mantenimiento PWHT (minutos) según espesor y rango de temperatura.

| Espesor nominal (mm) | 595 a 620 °C | 650 a 700 °C | 730 a 760...
- **Diagnóstico:** Responde 50 °C y omite el incremento de 30 °C por CE > 0,42 % de la Sección 4, que estaba en el contexto recuperado. Afirma no haberlo verificado pese a tenerlo. Resultado correcto: 80 °C; el salto multihop falló.

### Caso 2: `PD-05` — Categoría: `preemption_derogation` | Causa Raíz: `reasoning_hallucination`
- **Pregunta:** En IND-CAL-01 vigente, ¿qué rol aprueba el certificado final de calibración y qué formato de registro se utiliza?
- **Ground Truth:** El Ingeniero de Confiabilidad aprueba el certificado y se usa el formato REG-CAL-02 (Rev. 02).
- **Respuesta dada:** **Respuesta (IND-CAL-01, Rev. 02, vigente, fecha de vigor 2025-06-01)**

- **Rol que aprueba el certificado final:** el texto de la sección 4 «Registros y responsabilidades» dice literalmente: «…el Ingeniero de Confiabilidad aprueba el certificado final» (IND-CAL-01 Rev. 02 > 4. Registros y responsabilidades, chunk CHK-0004). La condición de aplicación es nula, es decir, no consta ninguna condició
- **Top Chunks recuperados (LanceDB / DataFusion / Índice semántico):**
  - `#1` `IND-CAL-01` (Rev. 02) — IND-CAL-01 Procedimiento de Calibración de Transmisores de Presión y Caudal (Rev. 02) > 4. Registros y responsabilidades: El Técnico de Instrumentación registra cada calibración en el formato REG-CAL-02 y el Ingeniero de Confiabilidad aprueba el certificado final....
  - `#2` `IND-CAL-01` (Rev. 02) — IND-CAL-01 Procedimiento de Calibración de Transmisores de Presión y Caudal (Rev. 02) > 4. Registros y responsabilidades: Fase LIBERACION: Certificado final de calibración. Ejecutor: Ingeniero de Confiabilidad. Responsable: - (origen: NO_CONSTA). Registro: - -. Criterio: Aprobar el...
  - `#3` `IND-CAL-01` (Rev. 02) — IND-CAL-01 Procedimiento de Calibración de Transmisores de Presión y Caudal (Rev. 02) > 4. Registros y responsabilidades: Fase ENSAYO: Transmisores de presión y caudal (cada calibración). Ejecutor: Técnico de Instrumentación. Responsable: Ingeniero de Confiabilidad (origen: DECLARA...
- **Diagnóstico:** Identifica correctamente al Ingeniero de Confiabilidad y todas las citas están respaldadas por el contexto. Pero declara que no consta formato para el certificado, cuando el Ground Truth es REG-CAL-02. Sobreinterpreta con exceso de cautela y no responde la segunda parte.


---

## 3. Backlog Priorizado de Remediación

4. **[MEDIA] Ajustar verificación de procedencia y prompt multi-hop en `AgentOrchestrator`:** reforzar la regla de no extrapolar valores ausentes y cruzar explícitamente condiciones de sección antes de responder.
