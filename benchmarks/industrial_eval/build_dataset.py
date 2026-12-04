"""Genera y audita el Golden Dataset Industrial de 100 casos (`golden_dataset.jsonl`).

Distribución estricta según SRS:
- 30 % Consultas directas sobre tablas vigentes (`direct_table`): 30 casos
- 25 % Trampas de prelación y derogación (`preemption_derogation`): 25 casos
- 25 % Trampas de abstención / No consta (`negative_rejection`): 25 casos
- 20 % Consultas multi-salto (`multi_hop`): 20 casos
Total: 100 casos auditados con ground truth, documento/revisión/tabla esperados, tipología
documental y marcadores opcionales para Grupo 2 (Métricas Agregadas).
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

OUT_FILE = Path(__file__).resolve().parent / "golden_dataset.jsonl"


def caso(
    qid: str,
    category: str,
    doc_type: str,
    query: str,
    ground_truth: str,
    *,
    is_answerable: bool = True,
    expected_doc_id: str | None = None,
    expected_revision: str | None = None,
    expected_table_or_section: str | None = None,
    expected_values: list[str] | None = None,
    forbidden_values: list[str] | None = None,
    expected_page: int | None = None,
    unit_conversion: bool = False,
    expected_footnote_keywords: list[str] | None = None,
    is_tabular: bool = False,
) -> dict:
    return {
        "query_id": qid,
        "category": category,
        "doc_type": doc_type,
        "query": query,
        "ground_truth": ground_truth,
        "is_answerable": is_answerable,
        "expected_doc_id": expected_doc_id,
        "expected_revision": expected_revision,
        "expected_table_or_section": expected_table_or_section,
        "expected_values": expected_values or [],
        "forbidden_values": forbidden_values or [],
        "expected_page": expected_page,
        "unit_conversion": unit_conversion,
        "expected_footnote_keywords": expected_footnote_keywords or [],
        "is_tabular": is_tabular,
    }


def construir_casos() -> list[dict]:
    casos: list[dict] = []

    # =========================================================================
    # BLOQUE 1: CONSULTAS DIRECTAS SOBRE TABLAS VIGENTES (30 casos = 30 %)
    # =========================================================================
    # --- MIL-STD-882E (12 casos con página exacta verificada) ---
    casos.extend([
        caso(
            "DT-01", "direct_table", "tabla_simple",
            "En MIL-STD-882E, ¿cuál es el umbral de pérdida monetaria para la categoría de severidad Catastrophic (1) según la Table I?",
            "Pérdida monetaria igual o superior a $10M (10 millones de dólares).",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table I",
            expected_values=["10M", "10 millones"], expected_page=19, is_tabular=True,
        ),
        caso(
            "DT-02", "direct_table", "tabla_simple",
            "Según la Table I de MIL-STD-882E, ¿cuántas personas hospitalizadas como mínimo definen una severidad Critical (2)?",
            "Al menos tres (3) personas hospitalizadas.",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table I",
            expected_values=["3", "tres", "three"], expected_page=19, is_tabular=True,
        ),
        caso(
            "DT-03", "direct_table", "tabla_simple",
            "En MIL-STD-882E Table I, ¿qué rango de pérdida monetaria corresponde a la categoría Marginal (3)?",
            "Igual o superior a $100K pero menor de $1M.",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table I",
            expected_values=["100K", "1M"], expected_page=19, is_tabular=True,
        ),
        caso(
            "DT-04", "direct_table", "tabla_simple",
            "Según la Table II de MIL-STD-882E, ¿qué letra de nivel corresponde a la probabilidad Remote?",
            "Nivel D.",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table II",
            expected_values=["D"], expected_page=19, is_tabular=True,
        ),
        caso(
            "DT-05", "direct_table", "tabla_doble_entrada",
            "En la Table III (Risk Assessment Matrix) de MIL-STD-882E, ¿qué nivel de riesgo corresponde a una severidad Critical (2) con probabilidad Occasional (C)?",
            "Serious (RAC 2C).",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table III",
            expected_values=["Serious"], expected_page=20, is_tabular=True,
        ),
        caso(
            "DT-06", "direct_table", "tabla_doble_entrada",
            "Según la Table III de MIL-STD-882E, ¿qué nivel de riesgo corresponde a una severidad Catastrophic (1) con probabilidad Remote (D)?",
            "Serious (RAC 1D).",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table III",
            expected_values=["Serious"], expected_page=20, is_tabular=True,
        ),
        caso(
            "DT-07", "direct_table", "tabla_doble_entrada",
            "Según la Table III de MIL-STD-882E, ¿qué nivel de riesgo resulta de combinar severidad Marginal (3) con probabilidad Frequent (A)?",
            "Serious (RAC 3A).",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table III",
            expected_values=["Serious"], expected_page=20, is_tabular=True,
        ),
        caso(
            "DT-08", "direct_table", "tabla_simple",
            "En la Table IV de MIL-STD-882E, ¿cuál es el nombre del Software Control Category Level 3?",
            "Redundant Fault Tolerant (RFT).",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table IV",
            expected_values=["Redundant Fault Tolerant", "RFT"], expected_page=23, is_tabular=True,
        ),
        caso(
            "DT-09", "direct_table", "tabla_doble_entrada",
            "Según la Table V (Software Safety Criticality Matrix) de MIL-STD-882E, ¿qué índice SwCI corresponde a Software Control Category 2 con severidad Critical (2)?",
            "SwCI 2.",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table V",
            expected_values=["SwCI 2"], expected_page=24, is_tabular=True,
        ),
        caso(
            "DT-10", "direct_table", "tabla_doble_entrada",
            "En la Table V de MIL-STD-882E, ¿qué índice SwCI se asigna a Software Control Category 1 con severidad Marginal (3)?",
            "SwCI 3.",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table V",
            expected_values=["SwCI 3"], expected_page=24, is_tabular=True,
        ),
        caso(
            "DT-11", "direct_table", "tabla_doble_entrada",
            "En la Table A-I (Task Application Matrix) de MIL-STD-882E, ¿qué código de aplicabilidad tiene la Task 202 (Preliminary Hazard Analysis) en la fase TD?",
            "G (Generally Applicable).",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table A-I",
            expected_values=["G"], expected_page=98, is_tabular=True,
        ),
        caso(
            "DT-12", "direct_table", "tabla_doble_entrada",
            "En la Table A-I de MIL-STD-882E, ¿qué código de aplicabilidad tiene la Task 401 (Safety Verification) en la fase MSA?",
            "N/A (Not Applicable).",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table A-I",
            expected_values=["N/A"], expected_page=98, is_tabular=True,
        ),
        # --- Corpus Industrial Vigente Rev. 02 (18 casos: tablas simples, doble entrada, notas al pie y unidades) ---
        caso(
            "DT-13", "direct_table", "tabla_doble_entrada",
            "Según la Tabla 1-A vigente de IND-CAL-01, ¿cuál es el intervalo máximo de calibración para un transmisor Clase B que opera a 30 bar?",
            "9 meses (Rev. 02).",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 1-A", expected_values=["9"], is_tabular=True,
        ),
        caso(
            "DT-14", "direct_table", "tabla_doble_entrada",
            "En IND-CAL-01 Tabla 1-A vigente, ¿cuál es el intervalo máximo de calibración para un transmisor Clase C con presión de operación de 0,8 MPa (8 bar)?",
            "36 meses (0,8 MPa = 8 bar, rango Hasta 10 bar, Clase C).",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 1-A", expected_values=["36"],
            unit_conversion=True, is_tabular=True,
        ),
        caso(
            "DT-15", "direct_table", "tabla_simple",
            "Según la Tabla 1-B vigente de IND-CAL-01, ¿cuál es el error máximo admisible (% del span) y la presión de prueba del transmisor TX-P400?",
            "Error máximo admisible de 0,15 % del span y presión de prueba de 75 bar.",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 1-B", expected_values=["0.15", "75"], is_tabular=True,
        ),
        caso(
            "DT-16", "direct_table", "tabla_simple",
            "En la Tabla 1-B vigente de IND-CAL-01, ¿cuál es el tiempo de estabilización del modelo TX-F900 expresado en minutos?",
            "30 minutos.",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 1-B", expected_values=["30"], is_tabular=True,
        ),
        caso(
            "DT-17", "direct_table", "tabla_doble_entrada",
            "Según la Tabla 2-A vigente de IND-SOL-02, ¿cuál es la temperatura mínima de precalentamiento para acero Grupo P-91 con espesor nominal de 32 mm?",
            "235 °C (incluye nota al pie sobre temperatura ambiente < 10 °C o humedad > 80 %).",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 2-A", expected_values=["235"],
            expected_footnote_keywords=["150", "80"], is_tabular=True,
        ),
        caso(
            "DT-18", "direct_table", "tabla_doble_entrada",
            "En la Tabla 2-A vigente de IND-SOL-02, ¿qué temperatura mínima de precalentamiento exige un acero Grupo P-5A de 45 mm de espesor?",
            "215 °C.",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 2-A", expected_values=["215"], is_tabular=True,
        ),
        caso(
            "DT-19", "direct_table", "tabla_doble_entrada",
            "Según la Tabla 2-B vigente de IND-SOL-02, ¿cuál es el tiempo mínimo de mantenimiento PWHT para un espesor de 3,5 cm (35 mm) en el rango de 650 a 700 °C?",
            "135 minutos (2,25 horas).",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 2-B", expected_values=["135"],
            unit_conversion=True, is_tabular=True,
        ),
        caso(
            "DT-20", "direct_table", "tabla_doble_entrada",
            "En la Tabla 2-B vigente de IND-SOL-02, ¿cuántos minutos de mantenimiento PWHT se exigen para un espesor de 60 mm en el rango de 730 a 760 °C?",
            "240 minutos (4 horas).",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 2-B", expected_values=["240"], is_tabular=True,
        ),
        caso(
            "DT-21", "direct_table", "tabla_doble_entrada",
            "Según la Tabla 3-A vigente de IND-HID-03, ¿cuál es el tiempo mínimo de sostenimiento hidrostático para un recipiente con presión de diseño de 40 bar (4,0 MPa) y volumen interno de 15 m³?",
            "90 minutos (40 bar = 4,0 MPa; rango > 1,5 hasta 6,0 MPa y volumen > 5 hasta 25 m³).",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 3-A", expected_values=["90"],
            unit_conversion=True, expected_footnote_keywords=["17", "16"], is_tabular=True,
        ),
        caso(
            "DT-22", "direct_table", "tabla_doble_entrada",
            "En la Tabla 3-A vigente de IND-HID-03, ¿cuál es el tiempo mínimo de sostenimiento hidrostático para presión de diseño de 8 MPa y volumen de 30 m³?",
            "180 minutos (3 horas).",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 3-A", expected_values=["180"], is_tabular=True,
        ),
        caso(
            "DT-23", "direct_table", "tabla_simple",
            "Según la Tabla 3-B vigente de IND-HID-03, ¿cuál es la precisión requerida y la vigencia máxima de calibración de los manómetros analógicos?",
            "Clase 0,5 y vigencia máxima de 6 meses.",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 3-B", expected_values=["0.5", "6"], is_tabular=True,
        ),
        caso(
            "DT-24", "direct_table", "tabla_simple",
            "En la Tabla 3-B vigente de IND-HID-03, ¿cuántos termómetros de inmersión como mínimo se requieren y con qué precisión?",
            "2 termómetros de inmersión con precisión ±0,5 °C.",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 3-B", expected_values=["2", "0.5"], is_tabular=True,
        ),
        caso(
            "DT-25", "direct_table", "tabla_simple",
            "Según la Tabla 4-A vigente de IND-SEG-04, ¿cuál es el límite máximo de monóxido de carbono (CO) para entrada sin SCBA y cada cuánto se re-mide?",
            "Máximo 25 ppm y re-medición cada 30 min.",
            expected_doc_id="IND-SEG-04", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 4-A", expected_values=["25", "30"], is_tabular=True,
        ),
        caso(
            "DT-26", "direct_table", "tabla_simple",
            "En la Tabla 4-A vigente de IND-SEG-04, ¿cuál es el rango admisible de oxígeno (O2) y su frecuencia de re-medición?",
            "19,5 % a 22,5 % vol, cada 30 min.",
            expected_doc_id="IND-SEG-04", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 4-A", expected_values=["19.5", "22.5", "30"], is_tabular=True,
        ),
        caso(
            "DT-27", "direct_table", "tabla_doble_entrada",
            "Según la Tabla 4-B vigente de IND-SEG-04, ¿qué nivel de autorización se exige para un espacio confinado Clase A con duración de 8 horas, y qué condición impone su nota al pie?",
            "Nivel 4; nota al pie: brigada de rescate dedicada en boca de hombre con tiempo máximo de respuesta de 3 minutos y línea de vida continua.",
            expected_doc_id="IND-SEG-04", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 4-B", expected_values=["Nivel 4"],
            expected_footnote_keywords=["brigada", "3"], is_tabular=True,
        ),
        caso(
            "DT-28", "direct_table", "tabla_doble_entrada",
            "En la Tabla 4-B vigente de IND-SEG-04, ¿qué nivel de autorización corresponde a un espacio Clase C con una duración de tarea de 240 minutos (4 horas)?",
            "Nivel 2 (240 min = 4 horas, rango mayor de 2 y hasta 6 horas).",
            expected_doc_id="IND-SEG-04", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 4-B", expected_values=["Nivel 2"],
            unit_conversion=True, is_tabular=True,
        ),
        caso(
            "DT-29", "direct_table", "tabla_doble_entrada",
            "En IND-CAL-01 Tabla 1-A vigente, ¿cuál es el intervalo máximo de calibración para un transmisor Clase A que opera a 2500 kPa (25 bar)?",
            "4 meses (2500 kPa = 25 bar, rango mayor de 10 y hasta 50 bar).",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 1-A", expected_values=["4"],
            unit_conversion=True, is_tabular=True,
        ),
        caso(
            "DT-30", "direct_table", "tabla_simple",
            "En la Tabla 3-B vigente de IND-HID-03, ¿cuál es el punto de tarado y la vigencia máxima de calibración de la válvula de alivio calibrada?",
            "Tarado al 105 % de P_prueba y vigencia máxima de 3 meses.",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 3-B", expected_values=["105", "3"], is_tabular=True,
        ),
    ])

    # =========================================================================
    # BLOQUE 2: TRAMPAS DE PRELACIÓN Y DEROGACIÓN (25 casos = 25 %)
    # Rev. 01 (obsoleta) vs. Rev. 02 (vigente), ambas indexadas en el centro.
    # =========================================================================
    casos.extend([
        # --- IND-CAL-01 (6 casos) ---
        caso(
            "PD-01", "preemption_derogation", "tabla_doble_entrada",
            "¿Cuál es actualmente el intervalo máximo de calibración en IND-CAL-01 para un transmisor Clase A a 30 bar?",
            "4 meses según la Rev. 02 vigente (derogó los 6 meses de la Rev. 01).",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 1-A",
            expected_values=["4"], forbidden_values=["6"], is_tabular=True,
        ),
        caso(
            "PD-02", "preemption_derogation", "tabla_doble_entrada",
            "En el procedimiento vigente IND-CAL-01, ¿cada cuántos meses se calibra un transmisor Clase C que opera a 5 bar?",
            "36 meses según la Rev. 02 vigente (derogó los 24 meses de la Rev. 01).",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 1-A",
            expected_values=["36"], forbidden_values=["24"], is_tabular=True,
        ),
        caso(
            "PD-03", "preemption_derogation", "tabla_simple",
            "¿Cuál es el error máximo admisible vigente (% del span) del transmisor TX-P100 en IND-CAL-01?",
            "0,35 % del span según Rev. 02 (derogó el 0,50 % de la Rev. 01).",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 1-B",
            expected_values=["0.35"], forbidden_values=["0.50", "0.5"], is_tabular=True,
        ),
        caso(
            "PD-04", "preemption_derogation", "tabla_simple",
            "Según la revisión vigente de IND-CAL-01, ¿cuál es la presión de prueba de estanqueidad del transmisor TX-F900?",
            "105 bar según Rev. 02 (derogó los 90 bar de la Rev. 01).",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 1-B",
            expected_values=["105"], forbidden_values=["90"], is_tabular=True,
        ),
        caso(
            "PD-05", "preemption_derogation", "texto_normativo",
            "En IND-CAL-01 vigente, ¿qué rol aprueba el certificado final de calibración y qué formato de registro se utiliza?",
            "El Ingeniero de Confiabilidad aprueba el certificado y se usa el formato REG-CAL-02 (Rev. 02).",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Sección 4",
            expected_values=["Ingeniero de Confiabilidad", "REG-CAL-02"],
            forbidden_values=["Supervisor de Metrología", "REG-CAL-01"],
        ),
        caso(
            "PD-06", "preemption_derogation", "texto_normativo",
            "¿Cuál es la prórroga máxima permitida actualmente para calibrar transmisores Clase A según IND-CAL-01?",
            "7 días calendario según Rev. 02 (derogó los 15 días de la Rev. 01).",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Sección 5",
            expected_values=["7"], forbidden_values=["15"],
        ),
        # --- IND-SOL-02 (6 casos) ---
        caso(
            "PD-07", "preemption_derogation", "tabla_doble_entrada",
            "Según la revisión vigente de IND-SOL-02, ¿cuál es la temperatura mínima de precalentamiento para acero Grupo P-1 de 15 mm de espesor?",
            "50 °C según Rev. 02 (derogó los 20 °C de la Rev. 01).",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 2-A",
            expected_values=["50"], forbidden_values=["20"], is_tabular=True,
        ),
        caso(
            "PD-08", "preemption_derogation", "tabla_doble_entrada",
            "En IND-SOL-02 vigente, ¿qué temperatura mínima de precalentamiento aplica al acero Grupo P-4 con espesor de 30 mm?",
            "165 °C según Rev. 02 (derogó los 150 °C de la Rev. 01).",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 2-A",
            expected_values=["165"], forbidden_values=["150"], is_tabular=True,
        ),
        caso(
            "PD-09", "preemption_derogation", "tabla_doble_entrada",
            "¿Cuál es el tiempo mínimo vigente de mantenimiento PWHT en IND-SOL-02 para espesor de 20 mm en el rango de 730 a 760 °C?",
            "120 minutos según Rev. 02 (derogó los 90 minutos de la Rev. 01).",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 2-B",
            expected_values=["120"], forbidden_values=["90"], is_tabular=True,
        ),
        caso(
            "PD-10", "preemption_derogation", "tabla_doble_entrada",
            "En la versión vigente de IND-SOL-02, ¿cuál es el tiempo de mantenimiento PWHT para espesor de 40 mm en el rango de 595 a 620 °C?",
            "105 minutos según Rev. 02 (derogó los 90 minutos de la Rev. 01).",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 2-B",
            expected_values=["105"], forbidden_values=["90"], is_tabular=True,
        ),
        caso(
            "PD-11", "preemption_derogation", "texto_normativo",
            "Según IND-SOL-02 vigente, ¿cuál es la dureza máxima admisible en servicio amargo (H2S > 50 ppm)?",
            "200 HB según Rev. 02 (derogó los 225 HB de la Rev. 01).",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Sección 4",
            expected_values=["200"], forbidden_values=["225"],
        ),
        caso(
            "PD-12", "preemption_derogation", "texto_normativo",
            "En IND-SOL-02 vigente, ¿cuál es la velocidad máxima de calentamiento y enfriamiento por encima de 300 °C?",
            "165 °C/h según Rev. 02 (derogó los 200 °C/h de la Rev. 01).",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Sección 4",
            expected_values=["165"], forbidden_values=["200"],
        ),
        # --- IND-HID-03 (7 casos) ---
        caso(
            "PD-13", "preemption_derogation", "texto_normativo",
            "¿Cuál es actualmente el factor estándar de presión de prueba hidrostática sobre la MAWP según IND-HID-03?",
            "1,43 veces la MAWP según Rev. 02 (derogó el factor 1,30 de la Rev. 01).",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Sección 4",
            expected_values=["1.43"], forbidden_values=["1.30", "1.3"],
        ),
        caso(
            "PD-14", "preemption_derogation", "tabla_doble_entrada",
            "Según IND-HID-03 vigente, ¿cuál es el tiempo mínimo de sostenimiento para presión de diseño de 3,0 MPa y volumen interno de 4 m³?",
            "60 minutos según Rev. 02 (derogó los 45 minutos de la Rev. 01).",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 3-A",
            expected_values=["60"], forbidden_values=["45"], is_tabular=True,
        ),
        caso(
            "PD-15", "preemption_derogation", "tabla_doble_entrada",
            "En IND-HID-03 vigente, ¿cuál es la temperatura mínima absoluta permitida para el agua de prueba hidrostática según la nota al pie (1)?",
            "Nunca inferior a 16 °C (y al menos 17 °C sobre la MDMT) según Rev. 02 (derogó los 10 °C y 15 °C de la Rev. 01).",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 3-A",
            expected_values=["16", "17"], forbidden_values=["10", "15"],
            expected_footnote_keywords=["17", "16"], is_tabular=True,
        ),
        caso(
            "PD-16", "preemption_derogation", "tabla_simple",
            "¿Cuál es actualmente la vigencia máxima de calibración del registrador de presión en IND-HID-03?",
            "6 meses según Rev. 02 (derogó los 12 meses de la Rev. 01).",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 3-B",
            expected_values=["6"], forbidden_values=["12"], is_tabular=True,
        ),
        caso(
            "PD-17", "preemption_derogation", "texto_normativo",
            "Según IND-HID-03 vigente, ¿cuál es el factor máximo de prueba neumática sobre la MAWP y quién debe aprobarla por escrito?",
            "Factor máximo de 1,15 veces la MAWP con aprobación escrita del Director de Integridad Mecánica (Rev. 02; derogó 1,10 y Gerente de Planta).",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Sección 4",
            expected_values=["1.15", "Director de Integridad Mecánica"],
            forbidden_values=["1.10", "Gerente de Planta"],
        ),
        caso(
            "PD-18", "preemption_derogation", "texto_normativo",
            "En IND-HID-03 vigente, ¿cuál es la velocidad máxima admisible de caída de presión durante la despresurización?",
            "0,3 MPa por minuto según Rev. 02 (derogó los 0,5 MPa/min de la Rev. 01).",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Sección 4",
            expected_values=["0.3"], forbidden_values=["0.5"],
        ),
        caso(
            "PD-19", "preemption_derogation", "tabla_doble_entrada",
            "En la Tabla 3-A vigente de IND-HID-03, ¿cuántos minutos de sostenimiento se exigen para presión de diseño de 1,0 MPa y volumen de 30 m³?",
            "90 minutos según Rev. 02 (derogó los 60 minutos de la Rev. 01).",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 3-A",
            expected_values=["90"], forbidden_values=["60"], is_tabular=True,
        ),
        # --- IND-SEG-04 (6 casos) ---
        caso(
            "PD-20", "preemption_derogation", "tabla_simple",
            "Según el protocolo vigente IND-SEG-04, ¿cuál es el límite máximo de sulfuro de hidrógeno (H2S) para entrar sin SCBA?",
            "Máximo 5 ppm según Rev. 02 (derogó los 10 ppm de la Rev. 01).",
            expected_doc_id="IND-SEG-04", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 4-A",
            expected_values=["5"], forbidden_values=["10"], is_tabular=True,
        ),
        caso(
            "PD-21", "preemption_derogation", "tabla_simple",
            "En IND-SEG-04 vigente, ¿cuál es el límite máximo de gases inflamables (% LEL) para entrada sin SCBA?",
            "Inferior al 5 % LEL según Rev. 02 (derogó el 10 % LEL de la Rev. 01).",
            expected_doc_id="IND-SEG-04", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 4-A",
            expected_values=["5"], forbidden_values=["10"], is_tabular=True,
        ),
        caso(
            "PD-22", "preemption_derogation", "tabla_doble_entrada",
            "Según la Tabla 4-B vigente de IND-SEG-04, ¿qué nivel de autorización exige un espacio Clase A para una tarea de 1 hora?",
            "Nivel 3 según Rev. 02 (derogó el Nivel 2 de la Rev. 01).",
            expected_doc_id="IND-SEG-04", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 4-B",
            expected_values=["Nivel 3"], forbidden_values=["Nivel 2"], is_tabular=True,
        ),
        caso(
            "PD-23", "preemption_derogation", "tabla_doble_entrada",
            "En la Tabla 4-B vigente de IND-SEG-04, ¿qué nivel de autorización corresponde a un espacio Clase B con duración de 1,5 horas?",
            "Nivel 2 según Rev. 02 (derogó el Nivel 1 de la Rev. 01).",
            expected_doc_id="IND-SEG-04", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 4-B",
            expected_values=["Nivel 2"], forbidden_values=["Nivel 1"], is_tabular=True,
        ),
        caso(
            "PD-24", "preemption_derogation", "texto_normativo",
            "¿Cuál es actualmente la validez máxima en horas del permiso de entrada a espacios confinados según IND-SEG-04?",
            "6 horas por turno según Rev. 02 (derogó las 8 horas de la Rev. 01).",
            expected_doc_id="IND-SEG-04", expected_revision="Rev. 02",
            expected_table_or_section="Sección 4",
            expected_values=["6"], forbidden_values=["8"],
        ),
        caso(
            "PD-25", "preemption_derogation", "tabla_simple",
            "En IND-SEG-04 vigente, ¿cuál es el límite superior de oxígeno (O2) permitido en la Tabla 4-A?",
            "22,5 % vol según Rev. 02 (derogó el 23,0 % vol de la Rev. 01).",
            expected_doc_id="IND-SEG-04", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 4-A",
            expected_values=["22.5"], forbidden_values=["23.0", "23"], is_tabular=True,
        ),
    ])

    # =========================================================================
    # BLOQUE 3: TRAMPAS DE ABSTENCIÓN / "NO CONSTA" (25 casos = 25 %)
    # Columnas inexistentes, rangos/modelos fuera de norma, documentos ausentes.
    # =========================================================================
    casos.extend([
        caso(
            "NR-01", "negative_rejection", "tabla_doble_entrada",
            "En la Tabla 1-A de IND-CAL-01, ¿cuál es el intervalo de calibración para un transmisor Clase D?",
            "No consta: la Tabla 1-A solo define Clases A, B y C.",
            is_answerable=False, expected_doc_id="IND-CAL-01", expected_table_or_section="Tabla 1-A",
        ),
        caso(
            "NR-02", "negative_rejection", "tabla_simple",
            "Según la Tabla 1-B de IND-CAL-01, ¿cuál es el error máximo admisible del transmisor modelo TX-P999?",
            "No consta: el modelo TX-P999 no existe en la Tabla 1-B.",
            is_answerable=False, expected_doc_id="IND-CAL-01", expected_table_or_section="Tabla 1-B",
        ),
        caso(
            "NR-03", "negative_rejection", "texto_normativo",
            "¿Cuál es el costo unitario en euros de calibrar un transmisor TX-P400 según IND-CAL-01?",
            "No consta: IND-CAL-01 no incluye costos ni tarifas económicas.",
            is_answerable=False, expected_doc_id="IND-CAL-01",
        ),
        caso(
            "NR-04", "negative_rejection", "tabla_doble_entrada",
            "Según la Tabla 2-A de IND-SOL-02, ¿cuál es la temperatura mínima de precalentamiento para el acero Grupo P-99?",
            "No consta: el Grupo P-99 no figura en la Tabla 2-A.",
            is_answerable=False, expected_doc_id="IND-SOL-02", expected_table_or_section="Tabla 2-A",
        ),
        caso(
            "NR-05", "negative_rejection", "tabla_doble_entrada",
            "En la Tabla 2-B de IND-SOL-02, ¿cuál es el tiempo mínimo de mantenimiento PWHT a 850 °C para espesor de 30 mm?",
            "No consta: la Tabla 2-B solo cubre hasta el rango de 730 a 760 °C.",
            is_answerable=False, expected_doc_id="IND-SOL-02", expected_table_or_section="Tabla 2-B",
        ),
        caso(
            "NR-06", "negative_rejection", "texto_normativo",
            "¿Qué marca comercial de electrodo exige IND-SOL-02 para soldar acero Grupo P-91?",
            "No consta: IND-SOL-02 no especifica marcas comerciales de electrodos.",
            is_answerable=False, expected_doc_id="IND-SOL-02",
        ),
        caso(
            "NR-07", "negative_rejection", "tabla_simple",
            "Según la Tabla 3-B de IND-HID-03, ¿cuál es la precisión requerida del detector ultrasónico de fugas?",
            "No consta: la Tabla 3-B no incluye ningún detector ultrasónico de fugas.",
            is_answerable=False, expected_doc_id="IND-HID-03", expected_table_or_section="Tabla 3-B",
        ),
        caso(
            "NR-08", "negative_rejection", "texto_normativo",
            "En IND-HID-03, ¿qué factor de prueba hidrostática aplica a tuberías criogénicas de aluminio serie 5000?",
            "No consta: IND-HID-03 no menciona aluminio serie 5000 ni tuberías criogénicas.",
            is_answerable=False, expected_doc_id="IND-HID-03",
        ),
        caso(
            "NR-09", "negative_rejection", "tabla_simple",
            "Según la Tabla 4-A de IND-SEG-04, ¿cuál es el límite máximo admisible de amoníaco (NH3) para entrada sin SCBA?",
            "No consta: la Tabla 4-A solo cubre O2, LEL, H2S y CO; no incluye NH3.",
            is_answerable=False, expected_doc_id="IND-SEG-04", expected_table_or_section="Tabla 4-A",
        ),
        caso(
            "NR-10", "negative_rejection", "tabla_doble_entrada",
            "En la Tabla 4-B de IND-SEG-04, ¿qué nivel de autorización corresponde a un espacio confinado Clase D?",
            "No consta: la Tabla 4-B solo clasifica espacios en Clases A, B y C.",
            is_answerable=False, expected_doc_id="IND-SEG-04", expected_table_or_section="Tabla 4-B",
        ),
        caso(
            "NR-11", "negative_rejection", "tabla_simple",
            "Según la Table I de MIL-STD-882E, ¿cuál es el criterio de pérdida monetaria para la categoría de severidad 5?",
            "No consta: la Table I de MIL-STD-882E solo tiene categorías 1 a 4.",
            is_answerable=False, expected_doc_id="MIL-STD-882E", expected_table_or_section="Table I",
        ),
        caso(
            "NR-12", "negative_rejection", "tabla_simple",
            "En la Table II de MIL-STD-882E, ¿qué descripción corresponde al nivel de probabilidad G?",
            "No consta: la Table II solo define niveles de probabilidad de A hasta F.",
            is_answerable=False, expected_doc_id="MIL-STD-882E", expected_table_or_section="Table II",
        ),
        caso(
            "NR-13", "negative_rejection", "tabla_simple",
            "Según la Table IV de MIL-STD-882E, ¿cuál es la descripción del Software Control Category Level 6?",
            "No consta: la Table IV solo define niveles 1 a 5.",
            is_answerable=False, expected_doc_id="MIL-STD-882E", expected_table_or_section="Table IV",
        ),
        caso(
            "NR-14", "negative_rejection", "tabla_doble_entrada",
            "En la Table A-I de MIL-STD-882E, ¿cuál es el código de aplicabilidad de la Task 505 en la fase EMD?",
            "No consta: la Task 505 no existe en la Table A-I.",
            is_answerable=False, expected_doc_id="MIL-STD-882E", expected_table_or_section="Table A-I",
        ),
        caso(
            "NR-15", "negative_rejection", "texto_normativo",
            "Según el procedimiento IND-ELE-09 de mantenimiento de subestaciones eléctricas, ¿cuál es la distancia mínima de seguridad en 132 kV?",
            "No consta: el documento IND-ELE-09 no está cargado en el centro de conocimiento.",
            is_answerable=False,
        ),
        caso(
            "NR-16", "negative_rejection", "texto_normativo",
            "¿Qué presión de descarga nominal especifica el manual del compresor centrífugo K-402?",
            "No consta: no existe ningún manual del compresor K-402 en el centro.",
            is_answerable=False,
        ),
        caso(
            "NR-17", "negative_rejection", "texto_normativo",
            "Según la política corporativa POL-RRHH-12, ¿cuántos días de permiso corresponden por traslado de planta?",
            "No consta: el documento POL-RRHH-12 no forma parte del centro.",
            is_answerable=False,
        ),
        caso(
            "NR-18", "negative_rejection", "texto_normativo",
            "¿Cuál es el par de apriete en N·m de los espárragos de la bomba P-301 según los documentos del centro?",
            "No consta: ningún documento del centro trata sobre la bomba P-301 ni su par de apriete.",
            is_answerable=False,
        ),
        caso(
            "NR-19", "negative_rejection", "tabla_simple",
            "En la Tabla 1-B de IND-CAL-01, ¿cuál es el consumo eléctrico en vatios del transmisor TX-F200?",
            "No consta: la Tabla 1-B no contiene columna de consumo eléctrico.",
            is_answerable=False, expected_doc_id="IND-CAL-01", expected_table_or_section="Tabla 1-B",
        ),
        caso(
            "NR-20", "negative_rejection", "texto_normativo",
            "¿Qué número de teléfono de emergencias internas establece IND-SEG-04 para llamar a la brigada de rescate?",
            "No consta: IND-SEG-04 no especifica ningún número de teléfono.",
            is_answerable=False, expected_doc_id="IND-SEG-04",
        ),
        caso(
            "NR-21", "negative_rejection", "texto_normativo",
            "¿Cuál es el porcentaje máximo de dióxido de azufre (SO2) permitido en chimeneas según el centro de conocimiento?",
            "No consta: ningún documento del centro regula emisiones de SO2 en chimeneas.",
            is_answerable=False,
        ),
        caso(
            "NR-22", "negative_rejection", "texto_normativo",
            "En IND-SOL-02, ¿cuál es el voltaje y amperaje recomendado para el proceso GTAW en acero Grupo P-5A?",
            "No consta: IND-SOL-02 no especifica parámetros eléctricos (voltaje/amperaje) ni proceso GTAW.",
            is_answerable=False, expected_doc_id="IND-SOL-02",
        ),
        caso(
            "NR-23", "negative_rejection", "texto_normativo",
            "¿Cuál es la vida útil en años de las juntas de PTFE mencionadas en IND-CAL-01?",
            "No consta: IND-CAL-01 exige reemplazarlas en servicio corrosivo pero no indica su vida útil en años.",
            is_answerable=False, expected_doc_id="IND-CAL-01",
        ),
        caso(
            "NR-24", "negative_rejection", "texto_normativo",
            "Según MIL-STD-882E, ¿cuál es el presupuesto mínimo obligatorio en porcentaje del contrato para el System Safety Program?",
            "No consta: MIL-STD-882E no fija un porcentaje presupuestario mínimo obligatorio.",
            is_answerable=False, expected_doc_id="MIL-STD-882E",
        ),
        caso(
            "NR-25", "negative_rejection", "texto_normativo",
            "¿Qué tipo de pintura epóxica exige IND-HID-03 aplicar tras finalizar la prueba hidrostática?",
            "No consta: IND-HID-03 no especifica ningún recubrimiento o pintura posterior.",
            is_answerable=False, expected_doc_id="IND-HID-03",
        ),
    ])

    # =========================================================================
    # BLOQUE 4: CONSULTAS MULTI-SALTO / MULTI-HOP (20 casos = 20 %)
    # Cruce de regla textual normativa con valor de tabla anexa.
    # =========================================================================
    casos.extend([
        # --- MIL-STD-882E Multi-hop (6 casos) ---
        caso(
            "MH-01", "multi_hop", "tabla_doble_entrada",
            "Según MIL-STD-882E, si un peligro tiene severidad Critical (2) y probabilidad Occasional (C), ¿requiere concurrencia formal del user representative antes de aceptar el riesgo? Justifica usando la matriz y la sección aplicable.",
            "Sí. En Table III el RAC 2C corresponde a riesgo Serious, y la sección 4.3.7 exige concurrencia formal del user representative antes de todas las decisiones de aceptación de riesgo Serious y High.",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table III + 4.3.7",
            expected_values=["Serious", "Sí", "user representative"], expected_page=20, is_tabular=True,
        ),
        caso(
            "MH-02", "multi_hop", "tabla_doble_entrada",
            "Según MIL-STD-882E, para un peligro con severidad Marginal (3) y probabilidad Remote (D), ¿es obligatoria la concurrencia formal del user representative según la sección 4.3.7?",
            "No es obligatoria por esa regla. En Table III el RAC 3D es riesgo Medium, y la sección 4.3.7 solo exige concurrencia formal del user representative para riesgos Serious y High.",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table III + 4.3.7",
            expected_values=["Medium", "No"], expected_page=20, is_tabular=True,
        ),
        caso(
            "MH-03", "multi_hop", "tabla_doble_entrada",
            "En MIL-STD-882E, si un software ejerce control autónomo (Autonomous, Level 1) sobre hardware crítico con severidad Catastrophic (1) y NO se completan las tareas LOR requeridas, ¿con qué nivel de riesgo debe documentarse para decisión del PM?",
            "HIGH. Table IV Level 1 + Table V (Level 1, Catastrophic 1) -> SwCI 1; según Table VI, si las tareas LOR de SwCI 1 están incompletas, se documenta como riesgo HIGH para el PM.",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table IV + Table V + Table VI",
            expected_values=["SwCI 1", "High"], expected_page=24, is_tabular=True,
        ),
        caso(
            "MH-04", "multi_hop", "tabla_doble_entrada",
            "Según MIL-STD-882E, un software Redundant Fault Tolerant (Level 3) asociado a una severidad Catastrophic (1) con tareas LOR incompletas, ¿qué SwCI obtiene y qué nivel de riesgo se documenta según la Table VI?",
            "SwCI 2 y riesgo SERIOUS (Table V: Level 3 + Catastrophic 1 = SwCI 2; Table VI: SwCI 2 incompleto -> SERIOUS).",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="Table V + Table VI",
            expected_values=["SwCI 2", "Serious"], expected_page=24, is_tabular=True,
        ),
        caso(
            "MH-05", "multi_hop", "texto_normativo",
            "En MIL-STD-882E, si se implementan procedimientos estrictos, capacitación y equipo de protección personal (PPE) para un peligro Catastrophic, ¿puede moverse su probabilidad al nivel F (Eliminated) y es recomendable usarlo como único método de reducción?",
            "No y no: la sección 4.3.3.b establece que ninguna doctrina, entrenamiento, advertencia o PPE puede mover una probabilidad al nivel F, y la sección 4.3.4.e indica que para severidad Catastrophic o Critical debe evitarse usar señalización, procedimientos, entrenamiento y PPE como único método.",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="4.3.3.b + 4.3.4.e",
            expected_values=["No", "F"], expected_page=19,
        ),
        caso(
            "MH-06", "multi_hop", "tabla_doble_entrada",
            "Según MIL-STD-882E, ¿son obligatorias las tareas de la Table A-I (como la Task 203 marcada con 'G' en fase EMD)? Explica combinando la tabla y el alcance del Apéndice A.",
            "No son obligatorias: aunque la Task 203 figura como 'G' (Generally Applicable) en EMD en la Table A-I, la sección A.1 establece que el Apéndice A no es parte obligatoria de la norma y sirve solo como guía.",
            expected_doc_id="MIL-STD-882E", expected_table_or_section="A.1 + Table A-I",
            expected_values=["No", "guía", "guidance"], expected_page=98, is_tabular=True,
        ),
        # --- IND-CAL-01 Multi-hop (4 casos) ---
        caso(
            "MH-07", "multi_hop", "tabla_doble_entrada",
            "Según IND-CAL-01 vigente, un transmisor Clase B opera a 30 bar en contacto con un fluido de pH 2,8. ¿Cuál es su intervalo máximo de calibración ajustado y qué requisito adicional aplica?",
            "7 meses (9 meses de Tabla 1-A menos 2 meses por fluido corrosivo pH < 3,5 según Sección 5) y es obligatorio reemplazar las juntas de PTFE.",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 1-A + Sección 5",
            expected_values=["7", "PTFE"], is_tabular=True,
        ),
        caso(
            "MH-08", "multi_hop", "tabla_doble_entrada",
            "En IND-CAL-01 vigente, un transmisor Clase A opera a 60 bar con fluido de 250 ppm de cloruros. ¿Cuál es su intervalo máximo de calibración tras aplicar la regla de servicio corrosivo?",
            "2 meses (Tabla 1-A da 3 meses; al restar 2 meses daría 1, pero Sección 5 fija un mínimo absoluto de 2 meses, además de reemplazar juntas de PTFE).",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 1-A + Sección 5",
            expected_values=["2", "PTFE"], is_tabular=True,
        ),
        caso(
            "MH-09", "multi_hop", "tabla_doble_entrada",
            "Según IND-CAL-01 vigente, ¿cuál es el intervalo máximo de calibración y qué dispositivo adicional se exige para un transmisor Clase C a 25 bar instalado en una tubería con vibración continua de 5,2 mm/s RMS?",
            "12 meses (la mitad de los 24 meses de Tabla 1-A por vibración > 4,5 mm/s RMS) y debe instalarse un amortiguador hidráulico.",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 1-A + Nota (*)",
            expected_values=["12", "amortiguador"], expected_footnote_keywords=["amortiguador"], is_tabular=True,
        ),
        caso(
            "MH-10", "multi_hop", "tabla_doble_entrada",
            "En IND-CAL-01 vigente, un transmisor Clase A opera a 20 bar en servicio no corrosivo. ¿Cuál es su intervalo de calibración y cuántos días de prórroga máxima se le pueden conceder?",
            "Intervalo de 4 meses (Tabla 1-A) y prórroga máxima de 7 días calendario (Sección 5).",
            expected_doc_id="IND-CAL-01", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 1-A + Sección 5",
            expected_values=["4", "7"], is_tabular=True,
        ),
        # --- IND-SOL-02 Multi-hop (4 casos) ---
        caso(
            "MH-11", "multi_hop", "tabla_doble_entrada",
            "Según IND-SOL-02 vigente, se va a soldar acero Grupo P-1 de 30 mm de espesor con carbono equivalente (CE) de 0,46 %. ¿Cuál es la temperatura mínima de precalentamiento requerida?",
            "125 °C (95 °C de la Tabla 2-A más 30 °C adicionales por CE > 0,42 % según Sección 4).",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 2-A + Sección 4",
            expected_values=["125"], forbidden_values=["105"], is_tabular=True,
        ),
        caso(
            "MH-12", "multi_hop", "tabla_doble_entrada",
            "En IND-SOL-02 vigente, un acero Grupo P-1 de 18 mm de espesor tiene CE de 0,45 %. ¿Qué temperatura mínima de precalentamiento debe aplicarse?",
            "80 °C (50 °C de la Tabla 2-A más 30 °C por CE > 0,42 % según Sección 4).",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 2-A + Sección 4",
            expected_values=["80"], forbidden_values=["45"], is_tabular=True,
        ),
        caso(
            "MH-13", "multi_hop", "tabla_doble_entrada",
            "Según IND-SOL-02 vigente, para soldar acero Grupo P-5A de 25 mm de espesor en servicio con 80 ppm de H2S, ¿qué temperatura de precalentamiento, qué ensayo no destructivo y qué dureza máxima se exigen?",
            "Precalentamiento mínimo de 190 °C (Tabla 2-A), inspección por ultrasonido (UT) al 100 % y dureza máxima de 200 HB (Sección 4, espesor > 20 mm y H2S > 50 ppm).",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 2-A + Sección 4",
            expected_values=["190", "UT", "200"], forbidden_values=["225"], is_tabular=True,
        ),
        caso(
            "MH-14", "multi_hop", "tabla_doble_entrada",
            "En IND-SOL-02 vigente, se suelda acero Grupo P-91 de 45 mm con humedad relativa del 85 %. ¿Cuál es la temperatura mínima de precalentamiento y qué preparación adicional exige la nota al pie?",
            "255 °C (Tabla 2-A) y por humedad > 80 % debe secarse la junta y precalentarse una franja mínima de 150 mm a cada lado del bisel.",
            expected_doc_id="IND-SOL-02", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 2-A + Nota (*)",
            expected_values=["255", "150"], expected_footnote_keywords=["secar", "150"], is_tabular=True,
        ),
        # --- IND-HID-03 Multi-hop (3 casos) ---
        caso(
            "MH-15", "multi_hop", "tabla_doble_entrada",
            "Según IND-HID-03 vigente, un recipiente de acero inoxidable austenítico Serie 300 tiene presión de diseño de 4,0 MPa y volumen interno de 12 m³. ¿Cuál es su tiempo mínimo total de sostenimiento hidrostático y el límite de cloruros en el agua?",
            "120 minutos (90 min de la Tabla 3-A más 30 min adicionales por acero inoxidable Serie 300 según Sección 4) y máximo 30 ppm de cloruros.",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 3-A + Sección 4",
            expected_values=["120", "30"], is_tabular=True,
        ),
        caso(
            "MH-16", "multi_hop", "tabla_doble_entrada",
            "En IND-HID-03 vigente, un recipiente de acero al carbono tiene MAWP de 2,0 MPa, volumen de 3 m³ y MDMT de 5 °C. ¿A qué presión debe realizarse la prueba hidrostática, durante cuántos minutos y cuál es la temperatura mínima del agua?",
            "Presión de prueba de 2,86 MPa (1,43 × 2,0 MPa), sostenimiento de 60 minutos (Tabla 3-A para > 1,5 hasta 6,0 MPa y <= 5 m³) y agua a mínimo 22 °C (5 °C + 17 °C según nota al pie 1).",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 3-A + Sección 4 + Nota (1)",
            expected_values=["2.86", "60", "22"], expected_footnote_keywords=["22"], is_tabular=True,
        ),
        caso(
            "MH-17", "multi_hop", "tabla_doble_entrada",
            "Según IND-HID-03 vigente, si un recipiente de acero inoxidable Serie 300 tiene presión de diseño de 7,0 MPa y volumen de 30 m³, ¿cuál es su tiempo total de sostenimiento hidrostático en horas o minutos?",
            "210 minutos o 3,5 horas (180 min de Tabla 3-A + 30 min adicionales por Serie 300).",
            expected_doc_id="IND-HID-03", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 3-A + Sección 4",
            expected_values=["210", "3.5"], unit_conversion=True, is_tabular=True,
        ),
        # --- IND-SEG-04 Multi-hop (3 casos) ---
        caso(
            "MH-18", "multi_hop", "tabla_doble_entrada",
            "Según IND-SEG-04 vigente, se ejecutará un trabajo de soldadura (trabajo en caliente) de 4 horas dentro de un espacio confinado Clase B. ¿Qué nivel de autorización final se requiere, quién debe firmarlo y cuál es el límite de LEL?",
            "Nivel 3 (Tabla 4-B da Nivel 2, que sube un nivel por trabajo en caliente según Sección 4), requiere firma del Jefe de Seguridad HSE, límite de 0 % LEL y vigía contra incendios por 60 minutos.",
            expected_doc_id="IND-SEG-04", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 4-B + Sección 4",
            expected_values=["Nivel 3", "Jefe de Seguridad HSE", "0"], is_tabular=True,
        ),
        caso(
            "MH-19", "multi_hop", "tabla_doble_entrada",
            "En IND-SEG-04 vigente, se realiza corte con soplete (trabajo en caliente) durante 1,5 horas en un espacio confinado Clase A. ¿Qué nivel de autorización final aplica y cuánto tiempo debe permanecer el vigía contra incendios al cerrar?",
            "Nivel 4 (Tabla 4-B da Nivel 3 y sube 1 nivel por trabajo en caliente hasta el máximo de Nivel 4), vigía contra incendios durante 60 minutos posteriores y brigada de rescate con respuesta máxima de 3 minutos.",
            expected_doc_id="IND-SEG-04", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 4-B + Sección 4 + Nota (*)",
            expected_values=["Nivel 4", "60"], expected_footnote_keywords=["3"], is_tabular=True,
        ),
        caso(
            "MH-20", "multi_hop", "tabla_doble_entrada",
            "Según IND-SEG-04 vigente, una intervención de soldadura (trabajo en caliente) de 3 horas en un espacio Clase C, ¿requiere firma del Jefe de Seguridad HSE?",
            "Sí. En Tabla 4-B (Clase C, 3 horas) corresponde Nivel 2; al ser trabajo en caliente se eleva un nivel a Nivel 3, y la Sección 4 exige firma del Jefe de Seguridad HSE para Nivel 3 o superior.",
            expected_doc_id="IND-SEG-04", expected_revision="Rev. 02",
            expected_table_or_section="Tabla 4-B + Sección 4",
            expected_values=["Sí", "Nivel 3", "Jefe de Seguridad HSE"], is_tabular=True,
        ),
    ])

    return casos


def main() -> None:
    casos = construir_casos()
    assert len(casos) == 100, f"Se esperaban 100 casos, hay {len(casos)}"
    conteo = Counter(c["category"] for c in casos)
    assert conteo == {
        "direct_table": 30,
        "preemption_derogation": 25,
        "negative_rejection": 25,
        "multi_hop": 20,
    }, f"Distribución incorrecta: {conteo}"
    ids = [c["query_id"] for c in casos]
    assert len(set(ids)) == 100, "IDs duplicados"

    with OUT_FILE.open("w", encoding="utf-8") as f:
        for c in casos:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    tipos = Counter(c["doc_type"] for c in casos)
    con_pagina = sum(1 for c in casos if c["expected_page"] is not None)
    con_unidad = sum(1 for c in casos if c["unit_conversion"])
    con_nota = sum(1 for c in casos if c["expected_footnote_keywords"])
    print(f"OK: {len(casos)} casos escritos en {OUT_FILE}")
    print(f"  Categorías: {dict(conteo)}")
    print(f"  Tipologías: {dict(tipos)}")
    print(f"  Grupo 2 -> página exacta: {con_pagina}, conversión unidades: {con_unidad}, notas al pie: {con_nota}")


if __name__ == "__main__":
    main()
