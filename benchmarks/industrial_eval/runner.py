"""Ejecutor de caja negra del Benchmark Industrial (Entregable A).

Invoca únicamente el binario compilado (`lakehouse_rag_cli.exe`) en modo solo lectura sobre el
centro aislado, combinando:
1. Recuperación directa Top-K por servidor MCP (`search_normative_context`) para medir Recall@5,
   nDCG@5, Version Precision y latencia pura de recuperación (`retrieval_ms`).
2. Consulta end-to-end por CLI (`--ask ... --json`) para registrar respuesta literal, herramientas
   invocadas, contexto inyectado y latencia total (`total_ms`).

Soporta reanudación (`--resume`) y modo piloto (`--piloto`, 12 casos = 3 por categoría).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks"))

from lakehouse.cli import ClienteCli, FalloEjecucion, comando_de_binario  # noqa: E402
from lakehouse.mcp import ClienteMcp  # noqa: E402

EVAL_DIR = Path(__file__).resolve().parent
BINARIO_POR_DEFECTO = ROOT / "dist" / "main" / "lakehouse_rag_cli.exe"
DATASET_POR_DEFECTO = EVAL_DIR / "golden_dataset.jsonl"
CONFIG_AISLADA = EVAL_DIR / "isolated_env" / "config"
CENTRO_POR_DEFECTO = "bench_industrial_v1"


def estimar_tokens(texto: str) -> int:
    if not texto:
        return 0
    return max(1, round(len(texto) / 4))


def extraer_top_k_mcp(contenido_mcp: object) -> list[dict]:
    """Normaliza la salida de `search_normative_context` a una lista ordenada Top-K uniforme."""
    items: list[dict] = []
    if not isinstance(contenido_mcp, dict):
        return items

    # La herramienta agrupa en `resultados` o `grupos` según versión del esquema
    candidatos = []
    if isinstance(contenido_mcp.get("resultados"), list):
        candidatos = contenido_mcp["resultados"]
    elif isinstance(contenido_mcp.get("grupos"), list):
        for grupo in contenido_mcp["grupos"]:
            if isinstance(grupo, dict) and isinstance(grupo.get("resultados"), list):
                candidatos.extend(grupo["resultados"])
            elif isinstance(grupo, dict) and isinstance(grupo.get("fragmentos"), list):
                candidatos.extend(grupo["fragmentos"])
            elif isinstance(grupo, dict):
                candidatos.append(grupo)
    elif isinstance(contenido_mcp.get("fragmentos"), list):
        candidatos = contenido_mcp["fragmentos"]

    for idx, frag in enumerate(candidatos[:10], start=1):
        if not isinstance(frag, dict):
            continue
        cita = frag.get("cita") if isinstance(frag.get("cita"), dict) else {}
        doc_id = frag.get("doc_id") or cita.get("doc_id") or ""
        revision = frag.get("revision") or cita.get("revision") or ""
        seccion = (
            frag.get("breadcrumb")
            or frag.get("seccion")
            or cita.get("breadcrumb")
            or cita.get("seccion")
            or ""
        )
        pagina = (
            frag.get("pagina")
            or cita.get("pagina")
            or cita.get("pagina_inicio")
            or frag.get("pagina_inicio")
        )
        texto = frag.get("texto") or frag.get("contenido") or frag.get("extracto") or ""
        score = frag.get("score") or frag.get("puntuacion") or frag.get("relevancia")
        vigente = frag.get("vigente") if isinstance(frag.get("vigente"), bool) else frag.get("prevalece")
        items.append({
            "rank": idx,
            "doc_id": str(doc_id),
            "revision": str(revision),
            "section_or_table": str(seccion),
            "page": pagina,
            "raw_text": str(texto),
            "score": float(score) if isinstance(score, (int, float)) else None,
            "vigente": vigente if isinstance(vigente, bool) else None,
        })
    return items


def seleccionar_piloto(casos: list[dict], por_categoria: int = 3) -> list[dict]:
    por_cat: dict[str, list[dict]] = {}
    for c in casos:
        por_cat.setdefault(c["category"], []).append(c)
    elegidos: list[dict] = []
    for cat in ("direct_table", "preemption_derogation", "negative_rejection", "multi_hop"):
        elegidos.extend(por_cat.get(cat, [])[:por_categoria])
    return elegidos


def cargar_ids_existentes(ruta: Path) -> set[str]:
    if not ruta.is_file():
        return set()
    ids: set[str] = set()
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        try:
            ids.add(json.loads(linea)["query_id"])
        except Exception:
            pass
    return ids


def main() -> None:
    parser = argparse.ArgumentParser(description="Runner de caja negra para Benchmark Industrial")
    parser.add_argument("--binario", type=Path, default=BINARIO_POR_DEFECTO)
    parser.add_argument("--dataset", type=Path, default=DATASET_POR_DEFECTO)
    parser.add_argument("--config-dir", type=Path, default=CONFIG_AISLADA)
    parser.add_argument("--centro", default=CENTRO_POR_DEFECTO)
    parser.add_argument("--modelo", default="sonnet")
    parser.add_argument("--modo-llm", choices=["cli", "api", "freellmapi"], default=None)
    parser.add_argument("--piloto", action="store_true", help="Ejecuta solo 12 casos (3 por bloque)")
    parser.add_argument("--limite", type=int, default=None, help="Límite máximo de consultas")
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--resume", action="store_true", help="Omite query_ids ya escritos en --salida")
    args = parser.parse_args()

    if args.modo_llm:
        os.environ["LAKEHOUSE_RAG_MODO_LLM"] = args.modo_llm

    casos = [
        json.loads(line)
        for line in args.dataset.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if args.piloto:
        casos = seleccionar_piloto(casos, por_categoria=3)
    if args.limite is not None:
        casos = casos[: args.limite]

    ya_hechos = cargar_ids_existentes(args.salida) if args.resume else set()
    args.salida.parent.mkdir(parents=True, exist_ok=True)

    cmd_base = comando_de_binario(args.binario)
    cli = ClienteCli(cmd_base, args.config_dir, timeout_consulta_s=300)
    mcp = ClienteMcp(cmd_base, args.config_dir, timeout_inicio_s=180, timeout_llamada_s=90)

    print(f"[runner] Iniciando servidor MCP aislado sobre '{args.centro}'...")
    mcp.iniciar()
    herramientas_mcp = mcp.listar_herramientas()
    print(f"[runner] MCP listo ({len(herramientas_mcp)} herramientas). Casos a ejecutar: {len(casos)} (omitidos: {len(ya_hechos)})")

    modo_apertura = "a" if args.resume else "w"
    try:
        with args.salida.open(modo_apertura, encoding="utf-8") as fout:
            for idx, caso in enumerate(casos, start=1):
                qid = caso["query_id"]
                if qid in ya_hechos:
                    continue

                print(f"[{idx}/{len(casos)}] {qid} ({caso['category']})...", end=" ", flush=True)

                # 1. Recuperación directa Top-K vía MCP
                retrieved_top_k: list[dict] = []
                retrieval_ms: float | None = None
                mcp_error: str | None = None
                try:
                    res_mcp = mcp.llamar_herramienta(
                        "search_normative_context",
                        {"centro_id": args.centro, "consulta": caso["query"], "top_k": 5},
                    )
                    retrieval_ms = round(res_mcp.latencia_ms, 2)
                    retrieved_top_k = extraer_top_k_mcp(res_mcp.contenido)
                except Exception as exc:
                    mcp_error = str(exc)

                # 2. Generación E2E vía CLI `--ask --json`
                t0 = time.perf_counter()
                generated_answer = ""
                agent_tools: list = []
                arnes: list = []
                modelo_usado = args.modelo
                exec_error: str | None = None
                try:
                    resp = cli.preguntar(caso["query"], args.centro, args.modelo)
                    generated_answer = resp.texto
                    agent_tools = resp.herramientas
                    arnes = resp.arnes
                    modelo_usado = resp.modelo or args.modelo
                    total_ms = round(resp.latencia_ms, 2)
                except FalloEjecucion as err:
                    total_ms = round((time.perf_counter() - t0) * 1000, 2)
                    exec_error = f"{err.tipo}: {err.mensaje}"

                generation_ms = (
                    round(max(0.0, total_ms - retrieval_ms), 2)
                    if retrieval_ms is not None
                    else total_ms
                )
                contexto_serializado = json.dumps(agent_tools, ensure_ascii=False)
                traza = {
                    "query_id": qid,
                    "category": caso["category"],
                    "doc_type": caso["doc_type"],
                    "query_text": caso["query"],
                    "retrieved_top_k": retrieved_top_k,
                    "agent_tool_calls": agent_tools,
                    "arnes": arnes,
                    "generated_answer": generated_answer,
                    "model": modelo_usado,
                    "telemetry": {
                        "retrieval_ms": retrieval_ms,
                        "generation_ms": generation_ms,
                        "total_ms": total_ms,
                        "context_tokens_est": estimar_tokens(contexto_serializado),
                        "answer_tokens_est": estimar_tokens(generated_answer),
                        "mcp_error": mcp_error,
                        "execution_error": exec_error,
                    },
                }
                fout.write(json.dumps(traza, ensure_ascii=False) + "\n")
                fout.flush()
                estado = "OK" if not exec_error else f"ERROR({exec_error[:60]})"
                print(f"{estado} | ret={retrieval_ms}ms | total={total_ms}ms")
    finally:
        mcp.cerrar()
    print(f"[runner] Trazas guardadas en {args.salida}")


if __name__ == "__main__":
    main()
