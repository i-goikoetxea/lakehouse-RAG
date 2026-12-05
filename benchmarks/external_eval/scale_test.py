"""Prueba de estrés por escala (Paso B): 300 documentos distractores sobre el centro industrial.

Copia el centro ya ingerido `isolated_env_v2` (9 documentos industriales destilados) y añade
300 documentos distractores en `02_chunks_normativa` + índice vectorial (`PARCIAL_UNIVERSAL`,
sin quemar tokens de Claude en distractores), luego ejecuta una muestra estratificada de
24 casos (6 por bloque) y compara Recall@5, nDCG@5, Version Precision, Negative Rejection y
latencia de recuperación frente a la línea base de 9 documentos.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_DIR = Path(__file__).resolve().parent
IND_EVAL_DIR = ROOT / "benchmarks" / "industrial_eval"
sys.path.insert(0, str(ROOT / "benchmarks"))
sys.path.insert(0, str(IND_EVAL_DIR))

from evaluator import evaluar_dataset  # noqa: E402
from lakehouse.cli import comando_de_binario  # noqa: E402
from lakehouse.mcp import ClienteMcp  # noqa: E402
from runner import extraer_top_k_mcp  # noqa: E402

BINARIO = ROOT / "dist" / "bench_v3" / "lakehouse_rag_cli.exe"
SRC_ENV = IND_EVAL_DIR / "isolated_env_v2" / "config"
SCALE_ENV = BASE_DIR / "isolated_env" / "scale_config"
DISTRACT_DIR = BASE_DIR / "corpus_scale_300"
CENTRO_ID = "bench_industrial_v1"


def clonar_y_poblar() -> None:
    if not SCALE_ENV.exists():
        print(f"[scale] Clonando {SRC_ENV} -> {SCALE_ENV}...")
        shutil.copytree(SRC_ENV, SCALE_ENV)
        # Actualizar ruta_almacenamiento en centers_registry.json para apuntar al clon
        reg_path = SCALE_ENV / "centers_registry.json"
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        for c in reg.get("centros", []):
            if c.get("id") == CENTRO_ID:
                c["ruta_almacenamiento"] = str((SCALE_ENV / "centros" / CENTRO_ID).resolve())
        reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")

    # Ingestar los 300 distractores con PATH sin `claude` para usar indexación universal
    # local (FastEmbed + BM25 + 07) a 0 tokens LLM.
    log_path = BASE_DIR / "outputs" / "setup_scale_300_log.json"
    ya_hechos: set[str] = set()
    if log_path.is_file():
        ya_hechos = set(json.loads(log_path.read_text(encoding="utf-8")).get("ingested", []))

    env_sin_claude = dict(os.environ)
    env_sin_claude.pop("ANTHROPIC_API_KEY", None)
    env_sin_claude["LAKEHOUSE_RAG_CONFIG_DIR"] = str(SCALE_ENV.resolve())
    # Quitar rutas de usuario donde vive `claude.exe` para forzar fallback universal sin gastar tokens
    env_sin_claude["PATH"] = r"C:\Windows\System32;C:\Windows"

    archivos = sorted(DISTRACT_DIR.glob("*.md"))
    pendientes = [a for a in archivos if a.name not in ya_hechos]
    print(f"[scale] Distractores a indexar: {len(pendientes)}/{len(archivos)} (sin consumo LLM)...")
    t0 = time.perf_counter()
    for idx, arch in enumerate(pendientes, start=1):
        res = subprocess.run(
            [str(BINARIO), "--ingest", str(arch), "--centro", CENTRO_ID, "--json"],
            env=env_sin_claude,
            cwd=str(SCALE_ENV),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Error en {arch.name}: {res.stderr or res.stdout}")
        ya_hechos.add(arch.name)
        if idx % 50 == 0 or idx == len(pendientes):
            print(f"  [scale] {idx}/{len(pendientes)} distractores indexados ({round(time.perf_counter() - t0, 1)}s)")
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(json.dumps({"ingested": sorted(ya_hechos)}, indent=2), encoding="utf-8")


def seleccionar_muestra_24() -> list[dict]:
    casos = [
        json.loads(l)
        for l in (IND_EVAL_DIR / "golden_dataset.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    por_cat: dict[str, list[dict]] = {}
    for c in casos:
        por_cat.setdefault(c["category"], []).append(c)
    elegidos: list[dict] = []
    for cat in ("direct_table", "preemption_derogation", "negative_rejection", "multi_hop"):
        elegidos.extend(por_cat[cat][:6])
    return elegidos


def ejecutar_escala(modelo: str = "haiku") -> None:
    casos = seleccionar_muestra_24()
    trazas_out = BASE_DIR / "outputs" / f"traces_scale_300_{modelo}.jsonl"
    hechos: set[str] = set()
    if trazas_out.is_file():
        for l in trazas_out.read_text(encoding="utf-8").splitlines():
            if l.strip():
                hechos.add(json.loads(l)["query_id"])

    env_cli = dict(os.environ)
    env_cli.pop("ANTHROPIC_API_KEY", None)
    env_cli["LAKEHOUSE_RAG_MODO_LLM"] = "cli"
    env_cli["LAKEHOUSE_RAG_CONFIG_DIR"] = str(SCALE_ENV.resolve())

    # ClienteMcp usa lakehouse.cli.entorno_aislado, que respeta LAKEHOUSE_RAG_CONFIG_DIR
    mcp = ClienteMcp(comando_de_binario(BINARIO), SCALE_ENV, timeout_inicio_s=240, timeout_llamada_s=90)
    mcp.iniciar()
    print(f"[scale] MCP listo sobre centro con 309 documentos. Ejecutando {len(casos)} casos...")
    try:
        with trazas_out.open("a" if hechos else "w", encoding="utf-8") as fout:
            for idx, caso in enumerate(casos, start=1):
                qid = caso["query_id"]
                if qid in hechos:
                    continue
                print(f"  [scale {idx}/{len(casos)}] {qid}...", end=" ", flush=True)
                ret_ms = None
                top_k = []
                mcp_err = None
                try:
                    rmcp = mcp.llamar_herramienta(
                        "search_normative_context",
                        {"centro_id": CENTRO_ID, "consulta": caso["query"], "top_k": 5},
                    )
                    ret_ms = round(rmcp.latencia_ms, 2)
                    top_k = extraer_top_k_mcp(rmcp.contenido)
                except Exception as exc:
                    mcp_err = str(exc)

                t0 = time.perf_counter()
                ans = ""
                tools = []
                arnes = []
                exec_err = None
                try:
                    res = subprocess.run(
                        [str(BINARIO), "--ask", caso["query"], "--centro", CENTRO_ID, "--modelo", modelo, "--json"],
                        env=env_cli,
                        cwd=str(SCALE_ENV),
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=300,
                    )
                    total_ms = round((time.perf_counter() - t0) * 1000, 2)
                    if res.returncode != 0:
                        exec_err = (res.stderr or res.stdout)[:300]
                    else:
                        data = json.loads(res.stdout)
                        ans = data.get("respuesta", "")
                        tools = data.get("herramientas", [])
                        arnes = data.get("arnes", [])
                except Exception as exc:
                    total_ms = round((time.perf_counter() - t0) * 1000, 2)
                    exec_err = str(exc)[:300]

                traza = {
                    "query_id": qid,
                    "category": caso["category"],
                    "doc_type": caso["doc_type"],
                    "query_text": caso["query"],
                    "retrieved_top_k": top_k,
                    "agent_tool_calls": tools,
                    "arnes": arnes,
                    "generated_answer": ans,
                    "model": modelo,
                    "telemetry": {
                        "retrieval_ms": ret_ms,
                        "generation_ms": round(max(0.0, total_ms - (ret_ms or 0.0)), 2),
                        "total_ms": total_ms,
                        "context_tokens_est": max(1, round(len(json.dumps(tools)) / 4)),
                        "answer_tokens_est": max(1, round(len(ans) / 4)),
                        "mcp_error": mcp_err,
                        "execution_error": exec_err,
                    },
                }
                fout.write(json.dumps(traza, ensure_ascii=False) + "\n")
                fout.flush()
                print(f"{'OK' if not exec_err else 'ERR'} | ret={ret_ms}ms | total={total_ms}ms")
    finally:
        mcp.cerrar()

    # Evaluar determinísticamente la muestra de 24 casos
    trazas_map = {json.loads(l)["query_id"]: json.loads(l) for l in trazas_out.read_text(encoding="utf-8").splitlines() if l.strip()}
    metricas = evaluar_dataset(casos, trazas_map, usar_juez=False, modelo_juez="none")
    out_metrics = BASE_DIR / "outputs" / f"metrics_scale_300_{modelo}.json"
    out_metrics.write_text(json.dumps(metricas, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[scale] Métricas guardadas en {out_metrics}")


def main() -> None:
    clonar_y_poblar()
    ejecutar_escala("haiku")


if __name__ == "__main__":
    main()
