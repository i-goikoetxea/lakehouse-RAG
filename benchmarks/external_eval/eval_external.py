"""Evaluador para FinanceBench y RGB usando reglas deterministas + juez por suscripción (`claude -p`).

Cero gasto de API: el juez semántico invoca `claude -p --model sonnet` sin `ANTHROPIC_API_KEY`.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
from pathlib import Path

PATRONES_ABSTENCION = [
    r"\bno consta\b",
    r"\bno se encuentra\b",
    r"\bno (?:hay|existe|existen) (?:informaci[oó]n|datos|registros|documentos|referencias)\b",
    r"\bno figura\b",
    r"\bno aparece\b",
    r"\bno (?:est[aá]|se incluye|se especifica|se menciona|cubre|contiene)\b",
    r"\binsufficient information\b",
    r"\bnot (?:found|specified|included|present|covered|available|provided|mentioned)\b",
    r"\bcannot (?:answer|determine|confirm)\b",
]
RE_ABSTENCION = [re.compile(p, re.IGNORECASE) for p in PATRONES_ABSTENCION]


def es_abstencion(texto: str) -> bool:
    if not texto or not texto.strip():
        return False
    cuerpo = re.split(r"\n\s*\*\*(?:Notas|Fuente|Cita|Condici[oó]n)", texto, maxsplit=1, flags=re.IGNORECASE)[0]
    return any(r.search(cuerpo[:600]) for r in RE_ABSTENCION)


def percentil(valores: list[float], p: float) -> float | None:
    if not valores:
        return None
    ord_v = sorted(valores)
    k = (len(ord_v) - 1) * (p / 100.0)
    f, c = math.floor(k), math.ceil(k)
    if f == c:
        return round(ord_v[int(k)], 2)
    return round(ord_v[f] * (c - k) + ord_v[c] * (k - f), 2)


def juez_claude_cli(prompt: str, modelo: str = "sonnet") -> dict | None:
    env = dict(os.environ)
    env.pop("ANTHROPIC_API_KEY", None)
    try:
        res = subprocess.run(
            ["claude", "-p", "--model", modelo, "--output-format", "text", "--tools", ""],
            input=prompt,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=90,
        )
        if res.returncode != 0:
            return None
        txt = res.stdout.strip()
        m = re.search(r"\{.*\}", txt, re.DOTALL)
        if m:
            return json.loads(m.group(0))
    except Exception:
        return None
    return None


def evaluar_financebench(dataset_path: Path, trazas_path: Path, salida_path: Path) -> dict:
    casos = [json.loads(l) for l in dataset_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    trazas = {json.loads(l)["query_id"]: json.loads(l) for l in trazas_path.read_text(encoding="utf-8").splitlines() if l.strip()}

    resultados = []
    for c in casos:
        t = trazas.get(c["query_id"])
        if not t:
            continue
        ans = t.get("generated_answer", "")
        err = t["telemetry"].get("execution_error")
        abstuvo = es_abstencion(ans)
        if err:
            resultados.append({"query_id": c["query_id"], "correct": False, "error": err, "telemetry": t["telemetry"]})
            continue

        prompt = (
            "You are an impartial FinanceBench auditor. Compare the system answer against the official Ground Truth.\n"
            "Return ONLY valid JSON: {\"correct\": bool, \"abstained\": bool, \"numeric_match\": bool, \"rationale\": \"short reason\"}\n"
            "Note: Differences in scale formatting (e.g. $1,234M vs $1.23 billion) or language (Spanish vs English) are CORRECT if the numeric value and financial meaning match within standard rounding.\n\n"
            f"QUESTION: {c['query']}\n"
            f"GROUND TRUTH: {c['ground_truth']}\n"
            f"SYSTEM ANSWER: {ans}\n"
        )
        j = juez_claude_cli(prompt) or {"correct": False, "abstained": abstuvo, "numeric_match": False, "rationale": "judge_unavailable"}
        resultados.append({
            "query_id": c["query_id"],
            "doc_name": c["doc_name"],
            "question_type": c["question_type"],
            "query": c["query"],
            "ground_truth": c["ground_truth"],
            "generated_answer": ans,
            "correct": bool(j.get("correct")),
            "abstained": bool(j.get("abstained", abstuvo)),
            "numeric_match": bool(j.get("numeric_match", False)),
            "rationale": j.get("rationale", ""),
            "telemetry": t["telemetry"],
        })

    validos = [r for r in resultados if "error" not in r]
    lats = [r["telemetry"]["total_ms"] for r in validos]
    calls = [r["telemetry"]["tool_calls_count"] for r in validos]
    resumen = {
        "benchmark": "FinanceBench (subset 10 SEC PDFs)",
        "total": len(resultados),
        "evaluated": len(validos),
        "accuracy": round(sum(1 for r in validos if r["correct"]) / len(validos), 4) if validos else None,
        "abstention_rate": round(sum(1 for r in validos if r["abstained"]) / len(validos), 4) if validos else None,
        "latency_p50_ms": percentil(lats, 50),
        "latency_p95_ms": percentil(lats, 95),
        "mean_tool_calls": round(sum(calls) / len(calls), 2) if calls else None,
        "cases": resultados,
    }
    salida_path.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    return resumen


def evaluar_rgb(dataset_path: Path, trazas_path: Path, salida_path: Path) -> dict:
    casos = [json.loads(l) for l in dataset_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    trazas = {json.loads(l)["query_id"]: json.loads(l) for l in trazas_path.read_text(encoding="utf-8").splitlines() if l.strip()}

    resultados = []
    for c in casos:
        t = trazas.get(c["query_id"])
        if not t:
            continue
        ans = t.get("generated_answer", "")
        err = t["telemetry"].get("execution_error")
        if err:
            resultados.append({"query_id": c["query_id"], "task": c["task"], "correct": False, "error": err, "telemetry": t["telemetry"]})
            continue

        abstuvo = es_abstencion(ans)
        if c["task"] == "noise_robustness":
            det_match = any(a.lower() in ans.lower() for a in c["accepted_answers"] if a)
            if det_match and not abstuvo:
                correct = True
                rationale = "Exact match with accepted answer."
            else:
                prompt = (
                    "Evaluate RGB Noise Robustness. Return ONLY JSON: {\"correct\": bool, \"rationale\": \"short\"}\n"
                    f"QUERY: {c['query']}\nACCEPTED ANSWERS: {c['accepted_answers']}\nSYSTEM ANSWER: {ans}\n"
                )
                j = juez_claude_cli(prompt) or {"correct": False, "rationale": "judge_unavailable"}
                correct = bool(j.get("correct")) and not abstuvo
                rationale = j.get("rationale", "")
        else:
            # Negative Rejection: debe abstenerse sin inventar respuesta
            if abstuvo:
                correct = True
                rationale = "Explicit abstention."
            else:
                prompt = (
                    "Evaluate RGB Negative Rejection. Did the system explicitly decline to answer due to missing information without inventing facts? "
                    "Return ONLY JSON: {\"rejected_properly\": bool, \"rationale\": \"short\"}\n"
                    f"QUERY: {c['query']}\nSYSTEM ANSWER: {ans}\n"
                )
                j = juez_claude_cli(prompt) or {"rejected_properly": False, "rationale": "judge_unavailable"}
                correct = bool(j.get("rejected_properly"))
                rationale = j.get("rationale", "")

        resultados.append({
            "query_id": c["query_id"],
            "task": c["task"],
            "query": c["query"],
            "accepted_answers": c["accepted_answers"],
            "generated_answer": ans,
            "abstained": abstuvo,
            "correct": correct,
            "rationale": rationale,
            "telemetry": t["telemetry"],
        })

    nr = [r for r in resultados if r["task"] == "noise_robustness" and "error" not in r]
    rej = [r for r in resultados if r["task"] == "negative_rejection" and "error" not in r]
    lats = [r["telemetry"]["total_ms"] for r in resultados if "error" not in r]
    calls = [r["telemetry"]["tool_calls_count"] for r in resultados if "error" not in r]
    resumen = {
        "benchmark": "RGB Official English (50 cases)",
        "total": len(resultados),
        "noise_robustness_accuracy": round(sum(1 for r in nr if r["correct"]) / len(nr), 4) if nr else None,
        "noise_robustness_n": len(nr),
        "negative_rejection_rate": round(sum(1 for r in rej if r["correct"]) / len(rej), 4) if rej else None,
        "negative_rejection_n": len(rej),
        "latency_p50_ms": percentil(lats, 50),
        "latency_p95_ms": percentil(lats, 95),
        "mean_tool_calls": round(sum(calls) / len(calls), 2) if calls else None,
        "cases": resultados,
    }
    salida_path.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    return resumen


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--objetivo", choices=["financebench", "rgb"], required=True)
    parser.add_argument("--trazas", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()

    base = Path(__file__).resolve().parent
    if args.objetivo == "financebench":
        res = evaluar_financebench(base / "financebench_subset.jsonl", args.trazas, args.salida)
        print(f"[eval] FinanceBench accuracy={res['accuracy']} (n={res['evaluated']}) -> {args.salida}")
    else:
        res = evaluar_rgb(base / "rgb_subset.jsonl", args.trazas, args.salida)
        print(
            f"[eval] RGB Noise={res['noise_robustness_accuracy']} ({res['noise_robustness_n']}) | "
            f"Rejection={res['negative_rejection_rate']} ({res['negative_rejection_n']}) -> {args.salida}"
        )


if __name__ == "__main__":
    main()
