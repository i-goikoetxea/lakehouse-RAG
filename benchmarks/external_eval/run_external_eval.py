"""Ejecutor de caja negra para benchmarks externos (FinanceBench y RGB) vía suscripción (`claude -p`).

Elimina explícitamente `ANTHROPIC_API_KEY` del entorno para usar la suscripción OAuth.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_DIR = Path(__file__).resolve().parent
BINARIO = ROOT / "dist" / "bench_v3" / "lakehouse_rag_cli.exe"


def entorno_suscripcion(config_dir: Path) -> dict[str, str]:
    env = dict(os.environ)
    env.pop("ANTHROPIC_API_KEY", None)
    env["LAKEHOUSE_RAG_MODO_LLM"] = "cli"
    env["LAKEHOUSE_RAG_CONFIG_DIR"] = str(config_dir.resolve())
    return env


def cargar_hechos(salida: Path) -> set[str]:
    if not salida.is_file():
        return set()
    hechos = set()
    for linea in salida.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        try:
            hechos.add(json.loads(linea)["query_id"])
        except Exception:
            pass
    return hechos


def correr_lote(
    *,
    binario: Path,
    dataset_path: Path,
    centro_id: str,
    config_dir: Path,
    modelo: str,
    salida: Path,
    limite: int | None = None,
) -> None:
    casos = [json.loads(l) for l in dataset_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    if limite is not None:
        casos = casos[:limite]
    hechos = cargar_hechos(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    env = entorno_suscripcion(config_dir)

    print(f"[ext-runner] Centro={centro_id} | Modelo={modelo} (cli) | Casos={len(casos)} (omitidos={len(hechos)})")
    with salida.open("a" if hechos else "w", encoding="utf-8") as fout:
        for idx, caso in enumerate(casos, start=1):
            qid = caso["query_id"]
            if qid in hechos:
                continue
            print(f"  [{idx}/{len(casos)}] {qid}...", end=" ", flush=True)
            t0 = time.perf_counter()
            err = None
            resp_texto = ""
            herramientas = []
            arnes = []
            try:
                res = subprocess.run(
                    [str(binario), "--ask", caso["query"], "--centro", centro_id, "--modelo", modelo, "--json"],
                    env=env,
                    cwd=str(config_dir),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=360,
                )
                lat_ms = round((time.perf_counter() - t0) * 1000, 2)
                if res.returncode != 0:
                    err = f"codigo_{res.returncode}: {(res.stderr or res.stdout)[:300]}"
                else:
                    data = json.loads(res.stdout)
                    if not data.get("ok"):
                        err = f"ok_falso: {str(data.get('error'))[:300]}"
                    else:
                        resp_texto = data.get("respuesta", "")
                        herramientas = data.get("herramientas", [])
                        arnes = data.get("arnes", [])
            except Exception as exc:
                lat_ms = round((time.perf_counter() - t0) * 1000, 2)
                err = str(exc)[:300]

            traza = {
                "query_id": qid,
                "query_text": caso["query"],
                "generated_answer": resp_texto,
                "agent_tool_calls": herramientas,
                "arnes": arnes,
                "telemetry": {
                    "total_ms": lat_ms,
                    "tool_calls_count": len(herramientas),
                    "tool_names": [h.get("nombre") for h in herramientas if isinstance(h, dict)],
                    "execution_error": err,
                },
            }
            fout.write(json.dumps(traza, ensure_ascii=False) + "\n")
            fout.flush()
            print(f"{'OK' if not err else 'ERR'} ({lat_ms}ms, tools={len(herramientas)})")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--objetivo", choices=["financebench", "rgb", "ambos"], required=True)
    parser.add_argument("--modelo", default="haiku")
    parser.add_argument("--binario", type=Path, default=BINARIO)
    parser.add_argument("--dataset-fb", type=Path, default=BASE_DIR / "financebench_subset.jsonl")
    parser.add_argument("--limite", type=int, default=None)
    args = parser.parse_args()

    if args.objetivo in ("financebench", "ambos"):
        correr_lote(
            binario=args.binario,
            dataset_path=args.dataset_fb,
            centro_id="ext_financebench_v1",
            config_dir=BASE_DIR / "isolated_env" / "financebench_config",
            modelo=args.modelo,
            salida=BASE_DIR / "outputs" / f"traces_financebench_{args.modelo}.jsonl",
            limite=args.limite,
        )

    if args.objetivo in ("rgb", "ambos"):
        correr_lote(
            binario=args.binario,
            dataset_path=BASE_DIR / "rgb_subset.jsonl",
            centro_id="ext_rgb_v1",
            config_dir=BASE_DIR / "isolated_env" / "rgb_config",
            modelo=args.modelo,
            salida=BASE_DIR / "outputs" / f"traces_rgb_{args.modelo}.jsonl",
            limite=args.limite,
        )


if __name__ == "__main__":
    main()
