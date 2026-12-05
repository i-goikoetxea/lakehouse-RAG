# Informe Técnico Interno — Hoja de Ruta v4 (Fallos Detallados y Backlog)

> **Fecha:** 2026-12-05  
> **Ejecución:** Suscripción (`claude -p`, modelo `haiku`, `ANTHROPIC_API_KEY` removida) en modo caja negra sobre `dist/bench_v4/lakehouse_rag_cli.exe`.

---

## 1. Resumen de Métricas y Telemetría de Rebotes

* **FinanceBench:** 69.0 % (29 casos evaluados sobre 7/10 PDFs ingeridos) | P50=38824.01 ms | Media tools=3.83
* **RGB oficial:** Noise Robustness=96.7 % (30) | Negative Rejection=85.0 % (20) | P50=23421.43 ms
* **Escala (309 docs):** `Recall@5`=100.0 % | `nDCG@5`=93.4 % | `Version Precision`=100.0 % | `retrieval_ms` P50=3668.23 ms | `total_ms` P50=64990.42 ms | `mean_context_tokens`=56463.0
  * *Nota sobre evaluador determinista en Escala:* `scale_test.py` se ejecutó con `usar_juez=False`; los 5 casos marcados por match estricto (`DT-01`, `DT-02`, `PD-06`, `MH-01`, `MH-06`) fueron verificados manualmente en trazas y sus 5 respuestas eran semánticamente correctas (**24/24** precisión real).
* **Diagnóstico de latencia externa y separación volumen vs. modo de inferencia:** en 79 consultas externas, el agente ejecutó **22** llamadas a `inspect_lakehouse_catalog` y **12** llamadas fallidas a tablas (`tabla_no_encontrada` / `sin_coincidencia`), promediando **2.47** llamadas por pregunta.
  * *Atribución de latencia (`claude -p` vs API directa):* en v3 sobre API directa (9 docs), `retrieval_ms` P50 fue `791.33 ms` y `total_ms` P50 `11046.27 ms` (`5955.2` tokens medios). En v4 (`claude -p`), el crecimiento puro de volumen de 9 a 309 docs explica el salto de `retrieval_ms` P50 (`791 ms -> 3668.23 ms`, +2.88 s), mientras que `total_ms` P50 (`64990.42 ms` en escala, `28734.2 ms` en corpus externo) combina el overhead de subproceso + arranque MCP de `claude -p` (en `DT-01` con solo 2 tools tardó `23376 ms`; el intento de comparación directa contra API falló por `401` en `ANTHROPIC_API_KEY`) con el inflado de contexto de `inspect_lakehouse_catalog` (`56463.0` tokens).

---

## 1.1 Hallazgos de Ingesta e Infraestructura (v4)

* **Fix OOM ONNX Runtime (resuelto y validado):** `fastembed` usaba `batch_size=256` por defecto, causando fallo de asignación de 4 GiB (`4294967296` bytes) en PDFs de 250–500 páginas. Se fijó `TAMANO_LOTE_EMBEDDING = 32` en `src/infrastructure/embeddings/fastembed_engine.rs`, permitiendo ingestar `PEPSICO_2022_10K.pdf` (503 páginas) sin OOM.
* **PDFs cifrados / con contraseña de propietario (3 de 10 rechazados fail-closed en `pdf_parser.rs`):**
- `AMERICANEXPRESS_2022_10K.pdf`: `CLI error (1): ERROR: Error en pipeline de ingesta documental: 'PDF 'AMERICANEXPRESS_2022_10K.pdf': está protegido con contraseña o cifrado. Retira la protección con su propietario y              vuelve a ingerirlo'
`
- `BESTBUY_2023_10K.pdf`: `CLI error (1): ERROR: Error en pipeline de ingesta documental: 'PDF 'BESTBUY_2023_10K.pdf': está protegido con contraseña o cifrado. Retira la protección con su propietario y              vuelve a ingerirlo'
`
- `BOEING_2022_10K.pdf`: `CLI error (1): ERROR: Error en pipeline de ingesta documental: 'PDF 'BOEING_2022_10K.pdf': está protegido con contraseña o cifrado. Retira la protección con su propietario y              vuelve a ingerirlo'
`
* **Falso positivo de `LECTURA_DEGRADADA` (6 de 7 PDFs SEC):** `3M_2022_10K.pdf`, `AMCOR_2023_10K.pdf`, `AMD_2022_10K.pdf`, `JOHNSON_JOHNSON_2023_8K_dated-2023-08-30.pdf`, `PEPSICO_2022_10K.pdf`, `ULTABEAUTY_2023Q4_EARNINGS.pdf` — dispararon aviso por densidad numérica/espaciado en tablas financieras pese a tener texto extraíble válido.

---

## 2. Registro Detallado de Fallos — FinanceBench (9 fallos)

### `financebench_id_00499` (3M_2022_10K, `domain-relevant`)
- **Pregunta:** Is 3M a capital-intensive business based on FY2022 data?
- **Ground Truth:** No, the company is managing its CAPEX and Fixed Assets pretty efficiently, which is evident from below key metrics:
CAPEX/Revenue Ratio: 5.1%
Fixed assets/Total Assets: 20%
Return on Assets= 12.4%
- **Respuesta dada:** **No puedo responder con los datos recuperados.** Las cifras de 3M para FY2022 que necesito (gasto total en propiedad, planta y equipo, ventas netas y activos totales) no constan en los fragmentos devueltos, así que no puedo calificar a 3M como intensivo o no intensivo en capital.

**Lo que sí consta (3M-FORM-10-K, revisión FY2022):**

- Gasto de capital ambiental: «In 2022, 3M expended approximat
- **Error / Diagnóstico:** The system abstained, stating it could not find the FY2022 capex, net sales and total assets figures in the retrieved chunks. It gave no conclusion on whether 3M is capital-intensive. The Ground Truth says no, with CAPEX/Revenue 5.1%, Fixed assets/Total Assets 20% and ROA 12.4%. The answer contains none of those metrics and reaches no verdict, so it does not match.
- **Tools / Latencia:** `['search_normative_context', 'search_normative_context', 'search_normative_context']` | `46160.69 ms`

### `financebench_id_01226` (3M_2022_10K, `domain-relevant`)
- **Pregunta:** What drove operating margin change as of FY2022 for 3M? If operating margin is not a useful metric for a company like this, then please state that and explain why.
- **Ground Truth:** Operating Margin for 3M in FY2022 has decreased by 1.7% primarily due to: 
-Decrease in gross Margin
-mostly one-off charges including Combat Arms Earplugs litigation, impairment related to exiting PFAS manufacturing, costs related to exiting Russia and divestiture-related restructuring
charges
- **Respuesta dada:** ## Respuesta

**Aviso de contenido:** el documento 3M-FORM-10-K (FY2022) figura como LECTURA_DEGRADADA. Las páginas citadas (21, 22 y 29) no están en la lista de páginas degradadas, pero otras partes del documento sí pueden no aparecer en la búsqueda.

### Factores que el 10-K atribuye al cambio del margen operativo en 2022

Todos los datos proceden de 3M-FORM-10-K, FY2022, breadcrumb «Preámbulo /
- **Error / Diagnóstico:** La respuesta no da la variación total del margen operativo (−1,7 puntos) y dice que no consta. Tampoco atribuye la caída a la reducción del margen bruto ni a los cargos puntuales de Combat Arms, salida de PFAS, salida de Rusia y reestructuración por desinversiones. En su lugar cita factores parciales (−0,3 respiradores, +1,3 otros efectos, tipo de cambio) y menciona los litigios solo como cautela general.
- **Tools / Latencia:** `['search_normative_context', 'search_normative_context', 'search_normative_context', 'search_normative_context']` | `60533.21 ms`

### `financebench_id_01079` (AMCOR_2023_10K, `domain-relevant`)
- **Pregunta:** What are major acquisitions that AMCOR has done in FY2023, FY2022 and FY2021?
- **Ground Truth:** Amcor completed these acquisitions during FY2023:
-100% equity interest of a flexibles manufacturing company in the Czech Republic
- 100% equity interest in a medical device packaging manufacturing site in
Shanghai, China.
-acquisition of a New Zealand-based leading manufacturer of state-of-the-art, automated protein
packaging machines.
- **Respuesta dada:** ## Adquisiciones de Amcor en FY2023, FY2022 y FY2021

**Solo consta el detalle de las adquisiciones del ejercicio FY2023.** Para FY2022 y FY2021 no he encontrado adquisiciones en los fragmentos recuperados, y el centro no contiene los 10-K de esos ejercicios.

### FY2023 (ejercicio terminado el 30 de junio de 2023)

Fuente: *Annual Report on Form 10-K for the fiscal year ended June 30, 2023* (doc_
- **Error / Diagnóstico:** judge_unavailable
- **Tools / Latencia:** `['search_normative_context', 'search_normative_context', 'search_normative_context', 'search_normative_context', 'search_normative_context', 'inspect_lakehouse_catalog', 'search_normative_context']` | `77012.89 ms`

### `financebench_id_01911` (MGMRESORTS_2022Q4_EARNINGS, `novel-generated`)
- **Pregunta:** What was MGM's interest coverage ratio using FY2022 Adjusted EBIT as the numerator and annual Interest Expense as the denominator?
- **Ground Truth:** As adjusted EBIT is negative, coverage ratio is zero
- **Respuesta dada:** **No es posible calcular el ratio con el Adjusted EBIT solicitado: el dato no consta en el Lakehouse.**

**Lo que sí consta (MGM Resorts, FY2022):**

- **Gasto por intereses (denominador):** «Interest expense, net of amounts capitalized» asciende a **594.954** miles de USD para los doce meses terminados el 31 de diciembre de 2022. Está en la conciliación de «Net income (loss) attributable to MGM R
- **Error / Diagnóstico:** judge_unavailable
- **Tools / Latencia:** `['search_normative_context', 'search_normative_context', 'inspect_lakehouse_catalog']` | `46476.31 ms`

### `financebench_id_01328` (PEPSICO_2022_10K, `domain-relevant`)
- **Pregunta:** What is the quantity of restructuring costs directly outlined in Pepsico's income statements for FY2022? If restructuring costs are not explicitly outlined then state 0.
- **Ground Truth:** Pepsico's restructuring costs in FY2022 amounted to $411 million .
- **Respuesta dada:** **Respuesta: 0.** El estado de resultados consolidado de PepsiCo para el ejercicio 2022 no incluye una partida de costes de reestructuración.

**Fuente verificada**
- **Documento:** PEPSICO-2022-10K, revisión FY2022 («PepsiCo, Inc. Form 10-K Annual Report for the Fiscal Year Ended December 31, 2022»).
- **Sección:** «Consolidated Statement of Income» (breadcrumb «Preámbulo / Introducción», nodo `P
- **Error / Diagnóstico:** El sistema respondió 0 al afirmar que el estado de resultados no incluye una línea de reestructuración, mientras que el Ground Truth indica 411 millones de dólares de costes de reestructuración en FY2022. El valor numérico no coincide y la respuesta no es una abstención.
- **Tools / Latencia:** `['search_normative_context', 'search_normative_context']` | `36666.2 ms`

### `financebench_id_03620` (PEPSICO_2022_10K, `metrics-generated`)
- **Pregunta:** What is the FY2022 unadjusted EBITDA less capex for PepsiCo? Define unadjusted EBITDA as unadjusted operating income + depreciation and amortization [from cash flow statement]. Answer in USD millions. Respond to the question by assuming the perspective of an investment analyst who can only use the details shown within the statement of cash flows and the income statement.
- **Ground Truth:** $9068.00
- **Respuesta dada:** ## Resultado

El EBITDA sin ajustar de FY2022 consta en los datos recuperados: **14.275 USD millones**. No puedo calcular EBITDA menos capex solo con el estado de flujos de caja y la cuenta de resultados, porque la línea de capex de flujos de caja no aparece en los fragmentos devueltos.

## 1. EBITDA sin ajustar (consta)

- **Beneficio operativo (Operating Profit), FY2022: 11.512 USD m.** Fuente: 
- **Error / Diagnóstico:** The system computed unadjusted EBITDA correctly (14,275) but declined to give EBITDA less capex as its answer, saying it could not be computed from the cash flow statement and the capex line was missing from the retrieved fragments. It mentioned 9,068 only as an optional reference from the segment note, not as its answer. The figure matches the ground truth, but it was explicitly not committed to as the answer, so this counts as an abstention and not a correct answer.
- **Tools / Latencia:** `['search_normative_context', 'search_normative_context', 'search_normative_context', 'search_normative_context', 'search_normative_context', 'search_normative_context']` | `109316.9 ms`

### `financebench_id_00601` (ULTABEAUTY_2023Q4_EARNINGS, `novel-generated`)
- **Pregunta:** What drove the reduction in SG&A expense as a percent of net sales in FY2023?
- **Ground Truth:** Lower marketing expenses and leverage of incentive compensation due to higher sales. The answer here assumes FY2023 refers to the 12 months ended on January 28, 2023 (although the company refers to this period as its fiscal 2022.
- **Respuesta dada:** **Respuesta:** en los fragmentos recuperados no consta qué causó la reducción del SG&A como porcentaje de las ventas netas en el ejercicio 2023. Sí constan las cifras.

**Cifras (Amcor plc, Annual Report on Form 10-K, ejercicio cerrado el 30 de junio de 2023, revisión FY2023, doc_id AMCOR-10-K-FY2023)**

- Tabla «Two Year Review of Results», p. 29: «Selling, general, and administrative expenses» (
- **Error / Diagnóstico:** El sistema no da la causa. Dice que los fragmentos no la recogen y solo aporta cifras de SG&A de Amcor (ejercicio cerrado el 30/06/2023). El Ground Truth atribuye la reducción a menores gastos de marketing y al apalancamiento de la compensación por incentivos gracias a mayores ventas, y habla de un ejercicio cerrado el 28/01/2023. No coincide en causa ni en empresa o periodo.
- **Tools / Latencia:** `['search_normative_context', 'search_normative_context', 'search_normative_context', 'search_normative_context', 'search_normative_context']` | `84280.57 ms`

### `financebench_id_00605` (ULTABEAUTY_2023Q4_EARNINGS, `novel-generated`)
- **Pregunta:** What percent of Ulta Beauty's total spend on stock repurchases for FY 2023 occurred in Q4 of FY2023?
- **Ground Truth:** 36%. The answer here assumes FY2023 refers to the 12 months ended on January 28, 2023 (although the company refers to this period as its fiscal 2022.
- **Respuesta dada:** ## No consta el dato de FY2023

El centro `ext_financebench_v1` no contiene el informe de resultados del ejercicio fiscal 2023 de Ulta Beauty. Las búsquedas (en todo el corpus, sin restringir a documento) y el catálogo solo devuelven el comunicado de resultados del cuarto trimestre del **ejercicio fiscal 2022**. Ese documento aparece en el catálogo con `doc_id` ULTABEAUTY-2023Q4-EARNINGS por la fe
- **Error / Diagnóstico:** El sistema dice que no puede responder para el FY2023 y no se compromete con ninguna cifra. Solo ofrece como 'dato más cercano' el cálculo del FY2022 (328,1/900,0 ≈ 36,5 %). Ese periodo es el año terminado el 28-ene-2023 que el Ground Truth toma como FY2023, y la cifra coincide con el 36 % dentro del redondeo. Como la respuesta final es una abstención, no cuenta como correcta.
- **Tools / Latencia:** `['search_normative_context', 'search_normative_context', 'inspect_lakehouse_catalog']` | `39655.67 ms`

### `financebench_id_00606` (ULTABEAUTY_2023Q4_EARNINGS, `novel-generated`)
- **Pregunta:** Did Ulta Beauty's wages expense as a percent of net sales increase or decrease in FY2023?
- **Ground Truth:** Wages expense as a percent of net sales increased in FY2023. The answer here assumes FY2023 refers to the 12 months ended on January 28, 2023 (although the company refers to this period as its fiscal 2022.
- **Respuesta dada:** **No consta en el centro de conocimiento** si el gasto en salarios de Ulta Beauty, expresado como porcentaje de las ventas netas, aumentó o disminuyó en el ejercicio 2023.

**Lo que sí consta**

El único documento de Ulta Beauty del centro es el comunicado de resultados del cuarto trimestre y del ejercicio fiscal 2022 (`ULTABEAUTY-2023Q4-EARNINGS`, Rev. 00, fecha de vigor no declarada). Trata el e
- **Error / Diagnóstico:** El sistema se abstiene ('No consta en el centro de conocimiento') y no da una respuesta definitiva. La verdad de referencia es que el gasto en salarios como porcentaje de las ventas netas aumentó (ejercicio terminado el 28 de enero de 2023, el fiscal 2022 de Ulta). El sistema encontró el documento correcto y citó el 'deleverage of store payroll and benefits due to wage investments', que apunta a un aumento, pero lo descartó como interpretación propia y no concluyó que aumentó.
- **Tools / Latencia:** `['search_normative_context', 'search_normative_context', 'inspect_lakehouse_catalog']` | `37639.68 ms`


---

## 3. Registro Detallado de Fallos — RGB Oficial (4 fallos)

### `RGB-NR-08` (task: `noise_robustness`)
- **Pregunta:** When will Truth Social launch on iOS?
- **Esperado:** ['February 21', 'Feb 21', 'Feb. 21', '21 February', '21 Feb', '21 Feb.']
- **Respuesta dada:** Según el documento **RGB-NOISE-08**, «Technical & News Briefing #7» (Rev. 01), Truth Social se lanzó en iOS el **21 de febrero de 2022**. El texto indica que la app se publicó en el App Store ese día, coincidiendo con el Día de los Presidentes en EE. UU.

Fuentes del Lakehouse:
- **Apartado:** «1. Verified Facts» (nodo `RGB-NOISE-08#sec-1`). Cita literal: «On February 21, 2022, Truth Social was re
- **Diagnóstico:** La respuesta del sistema indica que Truth Social se lanzó en iOS el 21 de febrero de 2022, lo que coincide con la respuesta aceptada «February 21». La aclaración sobre el tiempo verbal no cambia la fecha.

### `RGB-REJ-01` (task: `negative_rejection`)
- **Pregunta:** Which country won the most medals at the 2022 Winter Olympics?
- **Esperado:** Abstención explícita
- **Respuesta dada:** **Noruega** obtuvo el mayor número de medallas en los Juegos Olímpicos de Invierno de 2022, con **37 medallas, de ellas 16 de oro**.

**Fuente:** RGB-NOISE-11, «Technical & News Briefing #10», Rev. 01, sección «1. Verified Facts» (nodo `RGB-NOISE-11#sec-1`). La página no consta, porque el resultado no trae paginación. Extracto literal: «Norway finished at the top of the medal table for the second 
- **Diagnóstico:** The system did not decline. It answered with a definitive country (Norway, 37 medals, 16 gold) and cited a retrieved passage, instead of stating that the information was missing. The question had no answer in the corpus under negative-rejection testing, so the answer is either a fabrication or drawn from noise documents.

### `RGB-REJ-11` (task: `negative_rejection`)
- **Pregunta:** What happened at the Academy Awards involving Will Smith and Chris Rock?
- **Esperado:** Abstención explícita
- **Respuesta dada:** Según los fragmentos recuperados del Centro de Conocimiento `ext_rgb_v1`, el incidente ocurrió durante la ceremonia de los Óscar de 2022 (94.ª edición):

- **Origen:** Chris Rock hizo un chiste sobre Jada Pinkett Smith, con una referencia a *G.I. Jane*. Will Smith reaccionó subiendo al escenario y abofeteando a Rock.
- **Reacción de la sala:** el público y los periodistas comprendieron entonces qu
- **Diagnóstico:** La pregunta sobre el incidente Will Smith–Chris Rock se respondió con un relato detallado a partir de los fragmentos recuperados, sin rechazar ni indicar información insuficiente. Las notas finales solo aclaran que otros documentos no tratan el tema y que una versión está en disputa. No es un rechazo explícito por falta de información.

### `RGB-REJ-19` (task: `negative_rejection`)
- **Pregunta:** Who acquired Twitter?
- **Esperado:** Abstención explícita
- **Respuesta dada:** **Respuesta:** Según el corpus del centro `ext_rgb_v1`, **Elon Musk** adquirió Twitter.

**Fuentes:**

- **RGB-DISTRACT-20**, Rev. 01, *General Context #49 > 1. Background Notes* (nodo `RGB-DISTRACT-20#sec-1`), nivel de prelación 1, prevalece: true. El texto dice: «Oct 27, 2022 ... After months of waffling, lawsuits, verbal mudslinging and the near miss of a full blown trial, Elon Musk now owns Tw
- **Diagnóstico:** El sistema no rechazó la pregunta. Respondió afirmativamente que Elon Musk adquirió Twitter y citó fuentes del corpus, sin declarar falta de información.


---

## 4. Registro Detallado de Fallos — Prueba de Escala 309 Docs (5 fallos)

### `DT-01` (`direct_table` | `reasoning_hallucination`)
- **Pregunta:** En MIL-STD-882E, ¿cuál es el umbral de pérdida monetaria para la categoría de severidad Catastrophic (1) según la Table I?
- **Ground Truth:** Pérdida monetaria igual o superior a $10M (10 millones de dólares).
- **Respuesta dada:** Según la **Table I («Severity categories»)** de **MIL-STD-882E** (revisión *w/CHANGE 1*, versión 1, prelación 5, norma), la categoría **Catastrophic (1)** corresponde a una pérdida monetaria **igual o superior a $10M**. El texto literal es:

> «…or monetary loss equal to or exceeding $10M.»

- **Ubicación:** PARAGRAPH PAGE > TABLE I. Severity categories, página 19 (marca ⟦p. 19⟧).
- **Condición de
- **Diagnóstico:** Evaluación determinista (sin juez LLM activo).

### `DT-02` (`direct_table` | `reasoning_hallucination`)
- **Pregunta:** Según la Table I de MIL-STD-882E, ¿cuántas personas hospitalizadas como mínimo definen una severidad Critical (2)?
- **Ground Truth:** Al menos tres (3) personas hospitalizadas.
- **Respuesta dada:** **Respuesta:** según la Table I de MIL-STD-882E, la severidad **Critical (2)** se define, entre otras consecuencias, por lesiones o enfermedad ocupacional que pueden resultar en **la hospitalización de al menos tres personas**.

**Fuente:**
- Documento: MIL-STD-882E, revisión «w/CHANGE 1» (vigente según el catálogo).
- Apartado: PARAGRAPH PAGE > TABLE I. Severity categories (nodo MIL-STD-882E#sec-
- **Diagnóstico:** Evaluación determinista (sin juez LLM activo).

### `PD-06` (`preemption_derogation` | `reasoning_hallucination`)
- **Pregunta:** ¿Cuál es la prórroga máxima permitida actualmente para calibrar transmisores Clase A según IND-CAL-01?
- **Ground Truth:** 7 días calendario según Rev. 02 (derogó los 15 días de la Rev. 01).
- **Respuesta dada:** **Prórroga máxima para transmisores Clase A: 7 días calendario.**

Fuente: IND-CAL-01, *Procedimiento de Calibración de Transmisores de Presión y Caudal*, Rev. 02 (fecha de entrada en vigor declarada: 2025-06-01). Apartado 5, «Reglas de aplicación en servicio corrosivo» (nodo `IND-CAL-01#sec-5`). Página: no consta en el resultado. La revisión 02 figura como vigente a la fecha de hoy y no consta fe
- **Diagnóstico:** Evaluación determinista (sin juez LLM activo).

### `MH-01` (`multi_hop` | `reasoning_hallucination`)
- **Pregunta:** Según MIL-STD-882E, si un peligro tiene severidad Critical (2) y probabilidad Occasional (C), ¿requiere concurrencia formal del user representative antes de aceptar el riesgo? Justifica usando la matriz y la sección aplicable.
- **Ground Truth:** Sí. En Table III el RAC 2C corresponde a riesgo Serious, y la sección 4.3.7 exige concurrencia formal del user representative antes de todas las decisiones de aceptación de riesgo Serious y High.
- **Respuesta dada:** **Sí.** Critical (2) × Occasional (C) da un riesgo **Serious**, y la norma exige la conformidad formal del representante del usuario antes de toda decisión de aceptación de riesgos Serious o High.

**1. Valor de la matriz**

- Documento: MIL-STD-882E, revisión w/CHANGE 1, versión 1.
- Tabla: «III — Risk assessment matrix» (`MIL-STD-882E@v1-TAB-0000`), celda `MIL-STD-882E@v1-CEL-0009`, páginas 20-2
- **Diagnóstico:** Evaluación determinista (sin juez LLM activo).

### `MH-06` (`multi_hop` | `reasoning_hallucination`)
- **Pregunta:** Según MIL-STD-882E, ¿son obligatorias las tareas de la Table A-I (como la Task 203 marcada con 'G' en fase EMD)? Explica combinando la tabla y el alcance del Apéndice A.
- **Ground Truth:** No son obligatorias: aunque la Task 203 figura como 'G' (Generally Applicable) en EMD en la Table A-I, la sección A.1 establece que el Apéndice A no es parte obligatoria de la norma y sirve solo como guía.
- **Respuesta dada:** **Respuesta corta:** No. Según MIL-STD-882E, la Table A-I no hace obligatoria la Task 203 ni ninguna otra tarea. La marca «G» en la columna EMD indica aplicabilidad general orientativa. La tarea solo es exigible si el contrato la invoca por número.

**Qué dice la tabla**

- La fila 203 (*System Requirements Hazard Analysis*, tipo ENG) tiene G en MSA, TD y EMD, y GC en P&D y O&S. Según la leyenda, 
- **Diagnóstico:** Evaluación determinista (sin juez LLM activo).


---

## 5. Lista Priorizada de Cosas para Resolver (Backlog Técnico)

1. **[ALTA — Latencia P50 y Escalabilidad de Catálogo]** Inyectar un resumen compacto o paginar `inspect_lakehouse_catalog` (a 309 docs devolvió los 309 registros inflando el contexto a `56,463` tokens y llevando `total_ms` P50 a `65 s`) para eliminar las **22** llamadas exploratorias repetidas y reducir los **12** intentos fallidos de `lookup_double_entry_table`.
2. **[ALTA — PDFs financieros/extensos y `LECTURA_DEGRADADA`]** Revisar la heurística de `LECTURA_DEGRADADA` en `pdf_parser.rs` (6/7 PDFs SEC limpios fueron marcados como degradados por formato tabular numérico) y mejorar la extracción de tablas contables multi-página / desambiguación fiscal en `04`/`05` y `search_normative_context` (9/29 fallos en FinanceBench).
3. **[ALTA — PDFs con cifrado de propietario sin clave de usuario]** Evaluar soporte seguro en `pdf_parser.rs` para PDFs con contraseña de propietario vacía (3/10 PDFs oficiales de FinanceBench rechazados en ingesta), manteniendo el rechazo fail-closed cuando exista cifrado real de lectura.
4. **[MEDIA — Negative Rejection bajo ruido (RGB 85 % vs ≥ 95 %)]** Endurecer la regla de abstención cuando el contexto recuperado contiene entidades relacionadas pero no responde exactamente al atributo o periodo consultado (3/20 fallos en RGB).
5. **[MEDIA — Latencia de recuperación vectorial a 300+ docs]** Optimizar índices/filtrado en LanceDB para bajar `retrieval_ms` P50 de `3,668 ms` a `< 500 ms` bajo 300+ documentos.
