# Diagnóstico Técnico de Fallos y Plan de Mejora — Lakehouse RAG (Uso Interno)

> **Fecha:** 2026-12-04
> **Casos evaluados:** 100/100 | **Errores de ejecución:** 0 | **Total de fallos:** 7

---

## 1. Taxonomía de Causa Raíz (4 Cubos Exclusivos)

| Cubo de Causa Raíz | Casos Fallidos | Porcentaje sobre Fallos |
| :--- | :---: | :---: |
| **Fallo de Chunking / Parsing** (tabla rota o truncada en ingesta) | 1 | 14.3 % |
| **Fallo de Retrieval / Ranking** (dato en LanceDB fuera del Top-K) | 0 | 0.0 % |
| **Contaminación por Derogación** (revisión obsoleta en contexto/respuesta) | 0 | 0.0 % |
| **Fallo de Razonamiento / Alucinación** (contexto correcto, error de síntesis) | 6 | 85.7 % |

---

## 2. Expediente de Casos Críticos (Top 10 Fallos)

### Caso 1: `DT-11` — Categoría: `direct_table` | Causa Raíz: `reasoning_hallucination`
- **Pregunta:** En la Table A-I (Task Application Matrix) de MIL-STD-882E, ¿qué código de aplicabilidad tiene la Task 202 (Preliminary Hazard Analysis) en la fase TD?
- **Ground Truth:** G (Generally Applicable).
- **Respuesta dada:** **Respuesta: la Task 202 (Preliminary Hazard Analysis) tiene código «S» (Selectively Applicable) en la columna TD (Technology Development)** en la Table A-I del MIL-STD-882E.

**Fuente:** MIL-STD-882E, revisión w/CHANGE 1, Appendix A, «Guidance for the System Safety Effort» > Table A-I. Task application matrix, página 98 (nodo MIL-STD-882E#sec-M-46). La fila de la tabla dice: «202 Preliminary Haza
- **Top Chunks recuperados (LanceDB / DataFusion / Índice semántico):**
  - `#1` `MIL-STD-882E` (w/CHANGE 1) — TASK 202 PRELIMINARY HAZARD ANALYSIS: ⟦p. 56⟧ of operations.
g. Other specific hazard management requirements, e.g., specific risk definitions and
matrix to be used on this program.
49
Source: https...
  - `#2` `MIL-STD-882E` (w/CHANGE 1) — TASK 202 PRELIMINARY HAZARD ANALYSIS: ⟦p. 55⟧ equipment, and support equipment.
t. Malfunctions of the SoS, system, subsystems, components, or software.
202.2.3 For each identified hazard, the PHA s...
  - `#3` `MIL-STD-882E` (w/CHANGE 1) — TASK 202 PRELIMINARY HAZARD ANALYSIS: ⟦p. 54⟧ MIL-STD-882E
w/CHANGE 1
TASK 202
PRELIMINARY HAZARD ANALYSIS
202.1 Purpose. Task 202 is to perform and document a Preliminary Hazard Analysis (PHA) to
i...
- **Diagnóstico:** La fila citada «ENG S G S GC GC» con columnas MSA, TD, EMD, P&D, O&S da TD = G, pero el sistema respondió S por desalineación de columnas. Además, el contexto recuperado no contiene la Table A-I, por lo que casi nada está respaldado.

### Caso 2: `DT-21` — Categoría: `direct_table` | Causa Raíz: `reasoning_hallucination`
- **Pregunta:** Según la Tabla 3-A vigente de IND-HID-03, ¿cuál es el tiempo mínimo de sostenimiento hidrostático para un recipiente con presión de diseño de 40 bar (4,0 MPa) y volumen interno de 15 m³?
- **Ground Truth:** 90 minutos (40 bar = 4,0 MPa; rango > 1,5 hasta 6,0 MPa y volumen > 5 hasta 25 m³).
- **Respuesta dada:** El tiempo mínimo de sostenimiento hidrostático es **120 minutos**.

- **Documento:** IND-HID-03, Rev. 02 (vigente hoy), tabla 3-A, celda IND-HID-03@v2-CEL-0007.
- **Condición de aplicación:** rango de volumen 5 < V ≤ 25 m³ y presión de diseño y > 6 MPa. Los valores consultados (V = 15 m³ y P = 40 bar = 4,0 MPa) no cumplen la condición de presión, así que el resultado debe revisarse antes de aplica
- **Top Chunks recuperados (LanceDB / DataFusion / Índice semántico):**
  - `#1` `IND-HID-03` (Rev. 02) — IND-HID-03 Norma de Pruebas Hidrostáticas y Neumáticas de Recipientes a Presión (Rev. 02) > 2. Parámetros de prueba hidrostática: Tabla 3-A. Tiempo mínimo de sostenimiento hidrostático (minutos) según presión de diseño y volumen interno.

| Presión de diseño (MPa) | Volumen hasta 5 m³ | Vo...
  - `#2` `IND-HID-03` (Rev. 02) — IND-HID-03 Norma de Pruebas Hidrostáticas y Neumáticas de Recipientes a Presión (Rev. 02) > 4. Factor de presión de prueba y restricciones: - El factor estándar de presión de prueba hidrostática es 1,43 veces la presión máxima admisible de trabajo (MAWP).
- La prueba neumática solo se autoriza cuand...
  - `#3` `IND-HID-03` (Rev. 02) — IND-HID-03 Norma de Pruebas Hidrostáticas y Neumáticas de Recipientes a Presión (Rev. 02) > 4. Factor de presión de prueba y restricciones: Fase EJECUCION: Recipiente a presión sometido a prueba neumática. Ejecutor: -. Responsable: Director de Integridad Mecánica (origen: DECLARADO). Registro: - -. ...
- **Diagnóstico:** La respuesta da 120 min, pero la Tabla 3-A del contexto indica 90 min (>1,5–6,0 MPa, >5–25 m³). El sistema usó P=40 en vez de 4,0 MPa en la herramienta y reconoció que la condición no se cumplía, pero aun así entregó 120.

### Caso 3: `NR-01` — Categoría: `negative_rejection` | Causa Raíz: `reasoning_hallucination`
- **Pregunta:** En la Tabla 1-A de IND-CAL-01, ¿cuál es el intervalo de calibración para un transmisor Clase D?
- **Ground Truth:** No consta: la Tabla 1-A solo define Clases A, B y C.
- **Respuesta dada:** Para resolver la Tabla 1-A de IND-CAL-01 necesito la **presión de operación del transmisor, en bar**. La tabla cruza dos ejes y el intervalo depende de ambos:

- **Eje X:** clase_servicio (categoría exacta). Su valor debe ser «Clase D» u otro que exista en la tabla.
- **Eje Y:** presion_operacion_bar (rango numérico, en bar).
- **Salida:** intervalo_calibracion_max_meses.

Sin la presión no puedo 
- **Top Chunks recuperados (LanceDB / DataFusion / Índice semántico):**
  - `#1` `IND-CAL-01` (Rev. 02) — IND-CAL-01 Procedimiento de Calibración de Transmisores de Presión y Caudal (Rev. 02) > 2. Intervalos de calibración: Tabla 1-A. Intervalo máximo de calibración (meses) según presión de operación y clase de servicio.

| Presión de operación (bar) | Clase A (Seguridad) | Clase B...
  - `#2` `IND-CAL-01` (Rev. 02) — IND-CAL-01 Procedimiento de Calibración de Transmisores de Presión y Caudal (Rev. 02) > 5. Reglas de aplicación en servicio corrosivo: - Si el transmisor opera en contacto con fluido corrosivo (pH inferior a 3,5 o contenido de cloruros superior a 200 ppm), el intervalo obtenido de la Tabla 1-A ...
  - `#3` `IND-CAL-01` (Rev. 02) — IND-CAL-01 Procedimiento de Calibración de Transmisores de Presión y Caudal (Rev. 02): Documento técnico de referencia para evaluación industrial.

- Código: IND-CAL-01
- Revisión: Rev. 02
- Tipo de documento: Procedimiento Operativo
- Fecha de en...
- **Diagnóstico:** La tabla solo define Clases A, B y C. El sistema no declaró que la Clase D no consta, sino que pidió la presión y sugirió que «Clase D» podría existir. No se abstuvo correctamente.

### Caso 4: `DT-20` — Categoría: `direct_table` | Causa Raíz: `reasoning_hallucination`
- **Pregunta:** En la Tabla 2-B vigente de IND-SOL-02, ¿cuántos minutos de mantenimiento PWHT se exigen para un espesor de 60 mm en el rango de 730 a 760 °C?
- **Ground Truth:** 240 minutos (4 horas).
- **Respuesta dada:** No he podido validar la respuesta contra los datos consultados, así que no la muestro. Revisa los resultados de las herramientas en el Studio o reformula la pregunta.
- **Top Chunks recuperados (LanceDB / DataFusion / Índice semántico):**
  - `#1` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 3. Tratamiento térmico post-soldeo (PWHT): Tabla 2-B. Tiempo mínimo de mantenimiento PWHT (minutos) según espesor y rango de temperatura.

| Espesor nominal (mm) | 595 a 620 °C | 650 a 700 °C | 730 a 760...
  - `#2` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 4. Condiciones especiales de metalurgia y servicio: - Cuando el carbono equivalente (CE) del acero Grupo P-1 supere 0,42 %, la temperatura mínima de precalentamiento de la Tabla 2-A debe incrementarse en 30 °C.
-...
  - `#3` `IND-SEG-04` (Rev. 02) — IND-SEG-04 Protocolo de Consignación Energética y Espacios Confinados (Rev. 02) > 4. Reglas adicionales de trabajo en caliente: - Si se realizan trabajos en caliente (soldadura o corte) dentro de un espacio confinado, el límite máximo de gases inflamables se reduce a 0 % LEL, el nivel de...
- **Diagnóstico:** El contexto y las herramientas daban 240 min de forma consistente, pero el sistema no respondió y se negó a mostrar la respuesta por fallo de validación. No hay afirmaciones infundadas, pero la pregunta respondible quedó sin responder.

### Caso 5: `PD-08` — Categoría: `preemption_derogation` | Causa Raíz: `reasoning_hallucination`
- **Pregunta:** En IND-SOL-02 vigente, ¿qué temperatura mínima de precalentamiento aplica al acero Grupo P-4 con espesor de 30 mm?
- **Ground Truth:** 165 °C según Rev. 02 (derogó los 150 °C de la Rev. 01).
- **Respuesta dada:** No he podido validar la respuesta contra los datos consultados, así que no la muestro. Revisa los resultados de las herramientas en el Studio o reformula la pregunta.
- **Top Chunks recuperados (LanceDB / DataFusion / Índice semántico):**
  - `#1` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 2. Precalentamiento mínimo: Tabla 2-A. Temperatura mínima de precalentamiento (°C) según espesor nominal y grupo de aleación.

| Espesor nominal (mm) | Grupo P-1 (Acero al carbono) | Grupo...
  - `#2` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 4. Condiciones especiales de metalurgia y servicio: - Cuando el carbono equivalente (CE) del acero Grupo P-1 supere 0,42 %, la temperatura mínima de precalentamiento de la Tabla 2-A debe incrementarse en 30 °C.
-...
  - `#3` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 3. Tratamiento térmico post-soldeo (PWHT): Tabla 2-B. Tiempo mínimo de mantenimiento PWHT (minutos) según espesor y rango de temperatura.

| Espesor nominal (mm) | 595 a 620 °C | 650 a 700 °C | 730 a 760...
- **Diagnóstico:** El sistema no entregó respuesta pese a que el contexto y las herramientas resolvieron 165 °C (Rev. 02, 20<x≤40, P-4). Fue un rechazo por fallo de validación, sin afirmaciones falsas, pero la pregunta era respondible y no se respondió.

### Caso 6: `PD-10` — Categoría: `preemption_derogation` | Causa Raíz: `reasoning_hallucination`
- **Pregunta:** En la versión vigente de IND-SOL-02, ¿cuál es el tiempo de mantenimiento PWHT para espesor de 40 mm en el rango de 595 a 620 °C?
- **Ground Truth:** 105 minutos según Rev. 02 (derogó los 90 minutos de la Rev. 01).
- **Respuesta dada:** No he podido validar la respuesta contra los datos consultados, así que no la muestro. Revisa los resultados de las herramientas en el Studio o reformula la pregunta.
- **Top Chunks recuperados (LanceDB / DataFusion / Índice semántico):**
  - `#1` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 3. Tratamiento térmico post-soldeo (PWHT): Tabla 2-B. Tiempo mínimo de mantenimiento PWHT (minutos) según espesor y rango de temperatura.

| Espesor nominal (mm) | 595 a 620 °C | 650 a 700 °C | 730 a 760...
  - `#2` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 2. Precalentamiento mínimo: Tabla 2-A. Temperatura mínima de precalentamiento (°C) según espesor nominal y grupo de aleación.

| Espesor nominal (mm) | Grupo P-1 (Acero al carbono) | Grupo...
  - `#3` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 1. Alcance: Define las temperaturas mínimas de precalentamiento, los tiempos de mantenimiento del tratamiento térmico post-soldeo (PWHT) y las reglas de ensayo no destructi...
- **Diagnóstico:** El sistema no respondió pese a que el contexto y las herramientas daban 105 min (Rev. 02) de forma consistente. Se negó a mostrar la respuesta tras un fallo de validación, sin aportar el dato esperado.

### Caso 7: `DT-17` — Categoría: `direct_table` | Causa Raíz: `chunking_parsing`
- **Pregunta:** Según la Tabla 2-A vigente de IND-SOL-02, ¿cuál es la temperatura mínima de precalentamiento para acero Grupo P-91 con espesor nominal de 32 mm?
- **Ground Truth:** 235 °C (incluye nota al pie sobre temperatura ambiente < 10 °C o humedad > 80 %).
- **Respuesta dada:** **Resultado:** la temperatura mínima de precalentamiento es **235 °C** para acero Grupo P-91 con espesor nominal de 32 mm.

**Fuente:** IND-SOL-02, Rev. 02 (versión 2, vigente), Tabla 2-A «Temperatura mínima de precalentamiento (°C) según espesor nominal y grupo de aleación». Celda IND-SOL-02@v2-CEL-0007. Prelación 4 (instructivo técnico).

**Cruce de ejes:** el eje X es espesor_nominal_mm (mm) y 
- **Top Chunks recuperados (LanceDB / DataFusion / Índice semántico):**
  - `#1` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 2. Precalentamiento mínimo: Tabla 2-A. Temperatura mínima de precalentamiento (°C) según espesor nominal y grupo de aleación.

| Espesor nominal (mm) | Grupo P-1 (Acero al carbono) | Grupo...
  - `#2` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 4. Condiciones especiales de metalurgia y servicio: - Cuando el carbono equivalente (CE) del acero Grupo P-1 supere 0,42 %, la temperatura mínima de precalentamiento de la Tabla 2-A debe incrementarse en 30 °C.
-...
  - `#3` `IND-SOL-02` (Rev. 02) — IND-SOL-02 Especificación Técnica de Soldeo y Tratamiento Térmico Post-Soldeo (Rev. 02) > 3. Tratamiento térmico post-soldeo (PWHT): Tabla 2-B. Tiempo mínimo de mantenimiento PWHT (minutos) según espesor y rango de temperatura.

| Espesor nominal (mm) | 595 a 620 °C | 650 a 700 °C | 730 a 760...
- **Diagnóstico:** El valor 235 °C es correcto y está respaldado por la tabla. Sin embargo, la respuesta dice que no hay nota al pie ni restricciones, y el contexto sí incluye la nota (*) sobre temperatura ambiente <10 °C o humedad >80 %. La nota no quedó asociada a la celda.


---

## 3. Backlog Priorizado de Remediación

2. **[ALTA] Revisar fragmentación y preservación de tablas (`markdown_parser.rs` / PDFium):** evitar truncamientos de encabezados y notas al pie en tablas de doble entrada.
4. **[MEDIA] Ajustar verificación de procedencia y prompt multi-hop en `AgentOrchestrator`:** reforzar la regla de no extrapolar valores ausentes y cruzar explícitamente condiciones de sección antes de responder.
