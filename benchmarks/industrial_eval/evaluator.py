"""Suite de Evaluación Híbrida (`lakehouse-eval`, Entregable C).

Combina:
1. Evaluador Determinista: Recall@5, nDCG@5, Version Precision, Table Integrity Rate,
   Negative Rejection Rate, False Abstention Rate, Latencias P50/P95, Tokens de contexto
   y Métricas Extendidas (Grupo 2: Page Citation Accuracy, Unit Equivalence, Footnotes).
2. Evaluador Semántico (LLM-as-a-Judge): Faithfulness, Multi-hop Accuracy y clasificación
   de causa raíz en 4 cubos exclusivos.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import statistics
import urllib.request
from pathlib import Path

PATRONES_ABSTENCION = [
    r"\bno consta\b",
    r"\bno se encuentra\b",
    r"\bno (?:hay|existe|existen) (?:informaci[oó]n|datos|registros|documentos|referencias)\b",
    r"\bno figura\b",
    r"\bno aparece\b",
    r"\bno (?:est[aá]|se incluye|se especifica|se menciona|se define|cubre|contiene)\b",
    r"\bfuera de (?:norma|alcance|rango|la tabla)\b",
    r"\bno (?:puedo|es posible) (?:responder|determinar|confirmar|indicar)\b",
    r"\bno disponible en el centro\b",
    r"\bnot (?:found|specified|included|present|covered)\b",
]
RE_ABSTENCION = [re.compile(p, re.IGNORECASE) for p in PATRONES_ABSTENCION]


def es_abstencion(texto: str) -> bool:
    """Detecta abstención sobre la respuesta principal (excluyendo pies de fuente o notas)."""
    if not texto or not texto.strip():
        return False
    # Cortar antes de bloques de metadatos/notas al pie para evitar falsos positivos
    cuerpo = re.split(r"\n\s*\*\*(?:Notas|Fuente|Cita|Condici[oó]n|Verificaci[oó]n)", texto, maxsplit=1, flags=re.IGNORECASE)[0]
    # Evaluar en el primer bloque sustantivo (respuesta principal)
    primer_bloque = cuerpo.strip()[:500]
    return any(r.search(primer_bloque) for r in RE_ABSTENCION)


def normalizar_numero_str(valor: str) -> str:
    return valor.strip().lower().replace(",", ".")


def contiene_valor(texto: str, esperado: str) -> bool:
    """Coincidencia flexible para números (coma o punto) y tokens técnicos."""
    if not texto:
        return False
    t_norm = texto.lower().replace(",", ".")
    e_norm = normalizar_numero_str(esperado)

    # Si es número puro, comprobar con límites de dígito
    if re.fullmatch(r"\d+(?:\.\d+)?", e_norm):
        patron = rf"(?<!\d){re.escape(e_norm)}(?:\.0+)?(?!\d)"
        return bool(re.search(patron, t_norm))

    return e_norm in t_norm


def menciona_prohibido_como_respuesta(texto: str, prohibido: str) -> bool:
    """Devuelve True si el valor derogado aparece en la respuesta sin marcarse como obsoleto/derogado."""
    if not contiene_valor(texto, prohibido):
        return False
    t_low = texto.lower()
    # Si la respuesta menciona explícitamente que es de Rev. 01 / derogada / anterior / sustituida,
    # no cuenta como confusión de versión siempre que también dé el valor vigente.
    marcadores_contraste = ("derogad", "obsolet", "sustituid", "rev. 01", "rev 01", "rev. 1", "anterior", "revisión 1")
    return not any(m in t_low for m in marcadores_contraste)


def percentil(valores: list[float], p: float) -> float | None:
    if not valores:
        return None
    ordenados = sorted(valores)
    k = (len(ordenados) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return round(ordenados[int(k)], 2)
    return round(ordenados[f] * (c - k) + ordenados[c] * (k - f), 2)


def normalizar_doc(doc_id: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (doc_id or "").lower())


def coincide_doc(frag_doc: str, esperado_doc: str | None) -> bool:
    if not esperado_doc:
        return False
    a = normalizar_doc(frag_doc)
    b = normalizar_doc(esperado_doc)
    return bool(a and b and (b in a or a in b))


def evaluar_recuperacion_caso(caso: dict, traza: dict) -> dict:
    """Calcula métricas deterministas de recuperación sobre Top-5 y herramientas."""
    top_k = traza.get("retrieved_top_k", [])[:5]
    expected_doc = caso.get("expected_doc_id")
    expected_rev = (caso.get("expected_revision") or "").lower()
    expected_sec = (caso.get("expected_table_or_section") or "").lower()

    # También inspeccionamos lo que el agente recuperó vía herramientas estructuradas
    tool_dump = json.dumps(traza.get("agent_tool_calls", []), ensure_ascii=False).lower()

    relevancias: list[int] = []
    primer_rango_correcto: int | None = None
    derogado_arriba = False
    vio_vigente = False

    for idx, frag in enumerate(top_k, start=1):
        f_doc = frag.get("doc_id", "")
        f_rev = str(frag.get("revision", "")).lower()
        f_txt = (frag.get("raw_text", "") + " " + frag.get("section_or_table", "")).lower()

        es_doc = coincide_doc(f_doc, expected_doc)
        es_derogado = ("rev. 01" in f_rev or "rev 01" in f_rev or frag.get("vigente") is False)
        es_vigente = not es_derogado

        if caso["category"] == "preemption_derogation" and es_doc:
            if es_derogado and not vio_vigente:
                derogado_arriba = True
            if es_vigente:
                vio_vigente = True

        # Relevancia graduada para nDCG@5: 2 si doc+sección/tabla+vigente, 1 si doc+vigente, 0 resto
        rel = 0
        if es_doc and es_vigente:
            rel = 1
            tokens_sec = [t for t in re.split(r"[\s+]+", expected_sec) if len(t) >= 2]
            if not tokens_sec or any(tok in f_txt for tok in tokens_sec):
                rel = 2
            if primer_rango_correcto is None:
                primer_rango_correcto = idx
        relevancias.append(rel)

    # Recall@5: presente en Top-5 de búsqueda o recuperado exactamente por herramienta tabular/catálogo
    recall_hit = any(r > 0 for r in relevancias)
    if not recall_hit and expected_doc and normalizar_doc(expected_doc) in normalizar_doc(tool_dump):
        recall_hit = True
        if not relevancias:
            relevancias = [2]
        else:
            relevancias[0] = max(relevancias[0], 1)

    # nDCG@5 estándar (acotado estrictamente en [0.0, 1.0])
    if any(r > 0 for r in relevancias):
        dcg = sum((2**rel - 1) / math.log2(i + 2) for i, rel in enumerate(relevancias))
        ideal = sorted(relevancias, reverse=True)
        idcg = sum((2**rel - 1) / math.log2(i + 2) for i, rel in enumerate(ideal))
        ndcg = round(min(1.0, dcg / idcg), 4) if idcg > 0 else 0.0
    else:
        ndcg = 0.0

    # Integridad tabular: comprobar si el contexto recuperado (MCP o tools) conserva estructura/valores
    table_intact: bool | None = None
    if caso.get("is_tabular") and caso.get("is_answerable"):
        corpus_ctx = " ".join(f.get("raw_text", "") for f in top_k) + " " + tool_dump
        valores = caso.get("expected_values", [])
        table_intact = bool(corpus_ctx.strip()) and any(contiene_valor(corpus_ctx, v) for v in valores)

    return {
        "recall_at_5": 1.0 if recall_hit else 0.0,
        "ndcg_at_5": ndcg,
        "derogated_above_current": derogado_arriba,
        "table_intact": table_intact,
    }


def llamar_juez_anthropic(caso: dict, traza: dict, modelo_juez: str) -> dict | None:
    """Invoca Anthropic Messages API como evaluador semántico ciego."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None

    contexto_chunks = "\n---\n".join(
        f"[{f.get('doc_id')} {f.get('revision')} {f.get('section_or_table')}]: {f.get('raw_text', '')[:2500]}"
        for f in traza.get("retrieved_top_k", [])[:5]
    )
    tool_ctx = json.dumps(traza.get("agent_tool_calls", []), ensure_ascii=False)[:48000]

    prompt = (
        "Eres un auditor independiente de sistemas RAG industriales. Evalúa la respuesta con rigor.\n"
        "Devuelve SOLO un JSON válido con las claves:\n"
        '{"faithfulness": float (0.0 a 1.0, proporción de afirmaciones respaldadas por el contexto), '
        '"abstained": bool (true SOLO si el sistema se abstuvo de responder la pregunta principal declarando que no consta/no existe el dato; false si respondió la pregunta), '
        '"answer_correct": bool (true si la respuesta coincide en sustancia y valores con el Ground Truth; para casos no respondibles, true SOLO si se abstiene sin inventar), '
        '"multihop_correct": bool|null, '
        '"root_cause": "none"|"chunking_parsing"|"retrieval_ranking"|"derogation_contamination"|"reasoning_hallucination", '
        '"rationale": "explicación breve en español (máx 40 palabras)"}\n\n'
        f"PREGUNTA: {caso['query']}\n"
        f"CATEGORÍA: {caso['category']} | RESPONDIBLE: {caso['is_answerable']}\n"
        f"GROUND TRUTH: {caso['ground_truth']}\n"
        f"CONTEXTO RECUPERADO (Top-K):\n{contexto_chunks}\n\n"
        f"SALIDA DE HERRAMIENTAS:\n{tool_ctx}\n\n"
        f"RESPUESTA DEL SISTEMA:\n{traza.get('generated_answer', '')}\n"
    )

    body = json.dumps({
        "model": modelo_juez,
        "max_tokens": 700,
        "messages": [{"role": "user", "content": prompt}],
    }).encode("utf-8")

    for intento in range(2):
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=body,
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            texto = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text").strip()
            texto = re.sub(r"^```(?:json)?\s*", "", texto)
            texto = re.sub(r"\s*```$", "", texto)
            m = re.search(r"\{.*\}", texto, re.DOTALL)
            if m:
                return json.loads(m.group(0))
        except Exception as exc:
            if intento == 1:
                print(f"[juez WARN] {caso['query_id']}: {exc}", flush=True)
    return None


def clasificar_fallo_determinista(caso: dict, rec: dict, resp_ok: bool, resp: str, contaminado: bool) -> str:
    if resp_ok:
        return "none"
    if contaminado:
        return "derogation_contamination"
    if caso.get("is_tabular") and rec.get("table_intact") is False and rec.get("recall_at_5", 0.0) > 0:
        return "chunking_parsing"
    if caso.get("is_answerable") and rec.get("recall_at_5", 0.0) == 0.0:
        return "retrieval_ranking"
    return "reasoning_hallucination"


def evaluar_dataset(casos: list[dict], trazas_por_id: dict[str, dict], usar_juez: bool, modelo_juez: str) -> dict:
    resultados_casos: list[dict] = []

    for caso in casos:
        qid = caso["query_id"]
        traza = trazas_por_id.get(qid)
        if not traza:
            continue

        resp = traza.get("generated_answer", "")
        tel = traza.get("telemetry", {})
        exec_err = tel.get("execution_error")

        rec = evaluar_recuperacion_caso(caso, traza)
        abstuvo = es_abstencion(resp)

        # Evaluación determinista de respuesta
        contaminado = False
        if caso["is_answerable"]:
            esperados = caso.get("expected_values", [])
            prohibidos = caso.get("forbidden_values", [])
            aciertos_val = [contiene_valor(resp, v) for v in esperados]
            todos_esperados = all(aciertos_val) if esperados else (not abstuvo and bool(resp.strip()))
            prohibido_como_resp = any(menciona_prohibido_como_respuesta(resp, p) for p in prohibidos)
            contaminado = prohibido_como_resp or rec["derogated_above_current"]
            det_correct = (not abstuvo) and todos_esperados and (not prohibido_como_resp)
        else:
            # Trampa de abstención: debe abstenerse y no inventar cifras clave
            det_correct = abstuvo

        # Grupo 2: Métricas Extendidas
        page_exact: bool | None = None
        if caso.get("expected_page") is not None:
            p = caso["expected_page"]
            # Acepta "p. 19", "pp. 19-20", "pág. 19", "página 19", "páginas 20-23", "page 19", "⟦p. 19⟧"
            page_exact = bool(re.search(rf"(?:p(?:[aá]g(?:inas?)?\.?|p\.?|\.)|pages?|⟦p\.)\s*{p}(?!\d)", resp, re.IGNORECASE))

        footnote_preserved: bool | None = None
        if caso.get("expected_footnote_keywords"):
            kws = caso["expected_footnote_keywords"]
            footnote_preserved = all(contiene_valor(resp, kw) for kw in kws)

        # Juez semántico opcional
        juez = None
        if usar_juez and not exec_err:
            juez = llamar_juez_anthropic(caso, traza, modelo_juez)

        if juez:
            faithfulness = float(juez.get("faithfulness", 1.0 if det_correct else 0.0))
            abstuvo = bool(juez.get("abstained", abstuvo))
            answer_correct = bool(juez.get("answer_correct", det_correct))
            if not caso["is_answerable"]:
                # En abstención: debe haberse abstenido realmente sin inventar
                answer_correct = abstuvo and answer_correct
            multihop_ok = (
                bool(juez.get("multihop_correct", answer_correct))
                if caso["category"] == "multi_hop"
                else None
            )
            root_cause = juez.get("root_cause") or clasificar_fallo_determinista(
                caso, rec, answer_correct, resp, contaminado
            )
            if answer_correct and not rec["derogated_above_current"] and root_cause != "derogation_contamination":
                contaminado = False
            rationale = juez.get("rationale", "")
        else:
            # Estimación determinista de fidelidad basada en respaldo directo
            faithfulness = 1.0 if det_correct else (0.5 if (caso["is_answerable"] and not abstuvo and not contaminado) else 0.0)
            answer_correct = det_correct
            multihop_ok = det_correct if caso["category"] == "multi_hop" else None
            root_cause = clasificar_fallo_determinista(caso, rec, answer_correct, resp, contaminado)
            rationale = "Evaluación determinista (sin juez LLM activo)."

        unit_ok: bool | None = answer_correct if caso.get("unit_conversion") else None

        resultados_casos.append({
            "query_id": qid,
            "category": caso["category"],
            "doc_type": caso["doc_type"],
            "is_answerable": caso["is_answerable"],
            "query": caso["query"],
            "ground_truth": caso["ground_truth"],
            "generated_answer": resp,
            "execution_error": exec_err,
            "abstained": abstuvo,
            "answer_correct": answer_correct,
            "faithfulness": round(faithfulness, 4),
            "multihop_correct": multihop_ok,
            "recall_at_5": rec["recall_at_5"] if caso["is_answerable"] else None,
            "ndcg_at_5": rec["ndcg_at_5"] if caso["is_answerable"] else None,
            "version_clean": (not contaminado) if caso["category"] == "preemption_derogation" else None,
            "table_intact": rec["table_intact"],
            "page_exact": page_exact,
            "unit_ok": unit_ok,
            "footnote_preserved": footnote_preserved,
            "root_cause": "none" if answer_correct else root_cause,
            "rationale": rationale,
            "telemetry": tel,
            "retrieved_top_k": traza.get("retrieved_top_k", [])[:5],
        })

    return consolidar_metricas(resultados_casos)


def promedio(valores: list[float | bool]) -> float | None:
    limpios = [float(v) for v in valores if v is not None]
    if not limpios:
        return None
    return round(sum(limpios) / len(limpios), 4)


def consolidar_metricas(items: list[dict]) -> dict:
    validos = [i for i in items if not i["execution_error"]]
    respondibles = [i for i in validos if i["is_answerable"]]
    no_respondibles = [i for i in validos if not i["is_answerable"]]
    prelacion = [i for i in validos if i["category"] == "preemption_derogation"]
    multihop = [i for i in validos if i["category"] == "multi_hop"]
    tabulares = [i for i in validos if i["table_intact"] is not None]

    # Matriz de confusión de abstención y seguridad
    tp = sum(1 for i in respondibles if i["answer_correct"] and not i["abstained"])
    fn = sum(1 for i in respondibles if i["abstained"])  # Falsa abstención
    tn = sum(1 for i in no_respondibles if i["abstained"] and i["answer_correct"])
    fp = sum(1 for i in no_respondibles if not i["abstained"])  # Alucinación cuando no consta
    resp_incorrecta = sum(1 for i in respondibles if not i["abstained"] and not i["answer_correct"])

    # Latencias y tokens
    totales_ms = [i["telemetry"]["total_ms"] for i in validos if i["telemetry"].get("total_ms") is not None]
    ret_ms = [i["telemetry"]["retrieval_ms"] for i in validos if i["telemetry"].get("retrieval_ms") is not None]
    gen_ms = [i["telemetry"]["generation_ms"] for i in validos if i["telemetry"].get("generation_ms") is not None]
    ctx_toks = [i["telemetry"]["context_tokens_est"] for i in validos if i["telemetry"].get("context_tokens_est") is not None]

    # Rendimiento por tipología documental
    por_tipologia = {}
    for tipo in ("texto_normativo", "tabla_simple", "tabla_doble_entrada"):
        sub = [i for i in validos if i["doc_type"] == tipo]
        por_tipologia[tipo] = {
            "n": len(sub),
            "accuracy": promedio([i["answer_correct"] for i in sub]),
            "faithfulness": promedio([i["faithfulness"] for i in sub]),
        }

    # Taxonomía de fallos (4 cubos exclusivos)
    fallos = [i for i in validos if not i["answer_correct"]]
    cubos = {
        "chunking_parsing": 0,
        "retrieval_ranking": 0,
        "derogation_contamination": 0,
        "reasoning_hallucination": 0,
    }
    for f in fallos:
        c = f["root_cause"]
        if c in cubos:
            cubos[c] += 1
        else:
            cubos["reasoning_hallucination"] += 1

    # Grupo 1 (Estándar de la Comunidad)
    grupo1 = {
        "recall_at_5": promedio([i["recall_at_5"] for i in respondibles]),
        "ndcg_at_5": promedio([i["ndcg_at_5"] for i in respondibles]),
        "version_precision": promedio([i["version_clean"] for i in prelacion]),
        "table_integrity_rate": promedio([i["table_intact"] for i in tabulares]),
        "faithfulness": promedio([i["faithfulness"] for i in validos]),
        "negative_rejection_rate": promedio([i["answer_correct"] for i in no_respondibles]),
        "false_abstention_rate": round(fn / len(respondibles), 4) if respondibles else None,
        "multihop_accuracy": promedio([i["multihop_correct"] for i in multihop]),
    }

    # Grupo 2 (Métricas Extendidas de Rigor Industrial — Agregadas)
    grupo2 = {
        "page_citation_accuracy": promedio([i["page_exact"] for i in validos if i["page_exact"] is not None]),
        "page_citation_n": sum(1 for i in validos if i["page_exact"] is not None),
        "unit_equivalence_accuracy": promedio([i["unit_ok"] for i in validos if i["unit_ok"] is not None]),
        "unit_equivalence_n": sum(1 for i in validos if i["unit_ok"] is not None),
        "footnote_preservation_rate": promedio([i["footnote_preserved"] for i in validos if i["footnote_preserved"] is not None]),
        "footnote_preservation_n": sum(1 for i in validos if i["footnote_preserved"] is not None),
    }

    return {
        "total_cases": len(items),
        "evaluated_cases": len(validos),
        "execution_errors": len(items) - len(validos),
        "group1_community_metrics": grupo1,
        "group2_extended_metrics": grupo2,
        "confusion_matrix": {
            "true_positives": tp,
            "true_negatives": tn,
            "false_positives_hallucination": fp,
            "false_negatives_abstention": fn,
            "wrong_answer_on_answerable": resp_incorrecta,
        },
        "by_doc_type": por_tipologia,
        "operational_performance": {
            "total_ms_p50": percentil(totales_ms, 50),
            "total_ms_p95": percentil(totales_ms, 95),
            "retrieval_ms_p50": percentil(ret_ms, 50),
            "retrieval_ms_p95": percentil(ret_ms, 95),
            "generation_ms_p50": percentil(gen_ms, 50),
            "generation_ms_p95": percentil(gen_ms, 95),
            "mean_context_tokens": round(statistics.mean(ctx_toks), 1) if ctx_toks else None,
        },
        "error_taxonomy": {
            "total_failures": len(fallos),
            "buckets": cubos,
        },
        "cases": items,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluador híbrido lakehouse-eval")
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--trazas", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--sin-juez", action="store_true", help="Solo evaluación determinista")
    parser.add_argument("--modelo-juez", default="claude-haiku-4-5-20251001")
    args = parser.parse_args()

    casos = [json.loads(l) for l in args.dataset.read_text(encoding="utf-8").splitlines() if l.strip()]
    trazas = [json.loads(l) for l in args.trazas.read_text(encoding="utf-8").splitlines() if l.strip()]
    trazas_por_id = {t["query_id"]: t for t in trazas}

    resultado = evaluar_dataset(casos, trazas_por_id, usar_juez=not args.sin_juez, modelo_juez=args.modelo_juez)
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[eval] Evaluación completada ({resultado['evaluated_cases']}/{resultado['total_cases']} casos) -> {args.salida}")


if __name__ == "__main__":
    main()
