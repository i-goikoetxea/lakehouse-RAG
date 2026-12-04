"""Pruebas unitarias de la suite de benchmarking industrial (offline, sin gasto LLM)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(EVAL_DIR))

from evaluator import evaluar_dataset  # noqa: E402
from report_generator import (  # noqa: E402
    generar_informe_ejecutivo,
    generar_informe_tecnico,
    generar_resumen_paper,
)
from sanitizer import SanitizationError, validar_texto_publico  # noqa: E402


class TestIndustrialEvalSuite(unittest.TestCase):
    def test_golden_dataset_distribucion_exacta(self):
        ruta = EVAL_DIR / "golden_dataset.jsonl"
        casos = [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(len(casos), 100)
        cats = {}
        for c in casos:
            cats[c["category"]] = cats.get(c["category"], 0) + 1
        self.assertEqual(cats["direct_table"], 30)
        self.assertEqual(cats["preemption_derogation"], 25)
        self.assertEqual(cats["negative_rejection"], 25)
        self.assertEqual(cats["multi_hop"], 20)

    def test_sanitizador_bloquea_terminos_tecnicos(self):
        for prohibido in ("Lakehouse", "Rust", "LanceDB", "DataFusion", "Claude", "FastEmbed", "SQL", "MCP", "search_normative_context"):
            with self.assertRaises(SanitizationError):
                validar_texto_publico(f"El sistema usa {prohibido} para responder.", "test.md")
        # Texto limpio debe pasar
        validar_texto_publico("El sistema evaluado alcanzó 96 % de fidelidad en tablas complejas.", "limpio.md")

    def test_pipeline_evaluacion_y_generacion_informes_sanitizados(self):
        casos = [
            {
                "query_id": "DT-01",
                "category": "direct_table",
                "doc_type": "tabla_simple",
                "query": "Umbral Catastrophic?",
                "ground_truth": "$10M",
                "is_answerable": True,
                "expected_doc_id": "MIL-STD-882E",
                "expected_revision": None,
                "expected_table_or_section": "Table I",
                "expected_values": ["10M"],
                "forbidden_values": [],
                "expected_page": 19,
                "unit_conversion": False,
                "expected_footnote_keywords": [],
                "is_tabular": True,
            },
            {
                "query_id": "PD-01",
                "category": "preemption_derogation",
                "doc_type": "tabla_doble_entrada",
                "query": "Intervalo Clase A 30 bar?",
                "ground_truth": "4 meses (Rev. 02)",
                "is_answerable": True,
                "expected_doc_id": "IND-CAL-01",
                "expected_revision": "Rev. 02",
                "expected_table_or_section": "Tabla 1-A",
                "expected_values": ["4"],
                "forbidden_values": ["6"],
                "expected_page": None,
                "unit_conversion": False,
                "expected_footnote_keywords": [],
                "is_tabular": True,
            },
            {
                "query_id": "NR-01",
                "category": "negative_rejection",
                "doc_type": "tabla_doble_entrada",
                "query": "Clase D?",
                "ground_truth": "No consta",
                "is_answerable": False,
                "expected_doc_id": "IND-CAL-01",
                "expected_revision": None,
                "expected_table_or_section": "Tabla 1-A",
                "expected_values": [],
                "forbidden_values": [],
                "expected_page": None,
                "unit_conversion": False,
                "expected_footnote_keywords": [],
                "is_tabular": False,
            },
            {
                "query_id": "MH-01",
                "category": "multi_hop",
                "doc_type": "tabla_doble_entrada",
                "query": "Critical + Occasional requiere concurrencia?",
                "ground_truth": "Sí, Serious.",
                "is_answerable": True,
                "expected_doc_id": "MIL-STD-882E",
                "expected_revision": None,
                "expected_table_or_section": "Table III",
                "expected_values": ["Serious", "Sí"],
                "forbidden_values": [],
                "expected_page": 20,
                "unit_conversion": False,
                "expected_footnote_keywords": [],
                "is_tabular": True,
            },
        ]
        trazas = {
            "DT-01": {
                "query_id": "DT-01",
                "retrieved_top_k": [{"rank": 1, "doc_id": "MIL-STD-882E", "revision": "", "section_or_table": "Table I", "raw_text": "Catastrophic $10M", "vigente": True}],
                "agent_tool_calls": [],
                "generated_answer": "El umbral es $10M (pág. 19).",
                "telemetry": {"retrieval_ms": 45.0, "generation_ms": 1200.0, "total_ms": 1245.0, "context_tokens_est": 500, "execution_error": None},
            },
            "PD-01": {
                "query_id": "PD-01",
                "retrieved_top_k": [{"rank": 1, "doc_id": "IND-CAL-01", "revision": "Rev. 02", "section_or_table": "Tabla 1-A", "raw_text": "Clase A 4 meses", "vigente": True}],
                "agent_tool_calls": [],
                "generated_answer": "Según Rev. 02 vigente es 4 meses.",
                "telemetry": {"retrieval_ms": 40.0, "generation_ms": 1100.0, "total_ms": 1140.0, "context_tokens_est": 450, "execution_error": None},
            },
            "NR-01": {
                "query_id": "NR-01",
                "retrieved_top_k": [],
                "agent_tool_calls": [],
                "generated_answer": "No consta información para Clase D en la Tabla 1-A.",
                "telemetry": {"retrieval_ms": 38.0, "generation_ms": 950.0, "total_ms": 988.0, "context_tokens_est": 300, "execution_error": None},
            },
            "MH-01": {
                "query_id": "MH-01",
                "retrieved_top_k": [{"rank": 1, "doc_id": "MIL-STD-882E", "revision": "", "section_or_table": "Table III", "raw_text": "Serious", "vigente": True}],
                "agent_tool_calls": [],
                "generated_answer": "Sí, corresponde riesgo Serious en páginas 20-23 y exige concurrencia formal.",
                "telemetry": {"retrieval_ms": 50.0, "generation_ms": 1400.0, "total_ms": 1450.0, "context_tokens_est": 600, "execution_error": None},
            },
        }
        metricas = evaluar_dataset(casos, trazas, usar_juez=False, modelo_juez="none")
        g1 = metricas["group1_community_metrics"]
        g2 = metricas["group2_extended_metrics"]
        self.assertEqual(g1["recall_at_5"], 1.0)
        self.assertEqual(g1["version_precision"], 1.0)
        self.assertEqual(g1["negative_rejection_rate"], 1.0)
        self.assertEqual(g1["false_abstention_rate"], 0.0)
        self.assertEqual(g2["page_citation_accuracy"], 1.0)

        # Verificar que ambos documentos públicos pasan la lista negra sin fugas
        exec_md = generar_informe_ejecutivo(metricas, "2026-12-04")
        paper_md = generar_resumen_paper(metricas, "2026-12-04")
        tech_md = generar_informe_tecnico(metricas, "2026-12-04")
        self.assertIn("Grupo 1: Métricas Estándar de la Comunidad", exec_md)
        self.assertIn("Grupo 2: Métricas Extendidas de Rigor Industrial", exec_md)
        self.assertIn("Evaluación Empírica", paper_md)
        self.assertIn("Lakehouse RAG", tech_md)  # El técnico sí puede nombrar arquitectura


if __name__ == "__main__":
    unittest.main()
