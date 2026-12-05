"""Crea centros aislados e ingesta FinanceBench y RGB usando la suscripción (`claude -p`).

Elimina explícitamente `ANTHROPIC_API_KEY` del entorno del subproceso para garantizar que
`claude -p` utilice la sesión OAuth de la suscripción y 0 saldo de la API.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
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


def ejecutar_cli(binario: Path, args: list[str], config_dir: Path, timeout_s: int = 1800) -> dict:
    cmd = [str(binario), *args, "--json"]
    res = subprocess.run(
        cmd,
        env=entorno_suscripcion(config_dir),
        cwd=str(config_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout_s,
    )
    if res.returncode != 0:
        raise RuntimeError(f"CLI error ({res.returncode}): {res.stderr or res.stdout}")
    return json.loads(res.stdout)


def preparar_centro(binario: Path, centro_id: str, config_dir: Path, archivos: list[Path], log_path: Path) -> None:
    config_dir.mkdir(parents=True, exist_ok=True)
    centro_dir = config_dir / "centros" / centro_id

    ya_hechos: set[str] = set()
    registros: list[dict] = []
    if log_path.is_file():
        prev = json.loads(log_path.read_text(encoding="utf-8"))
        registros = prev.get("documentos", [])
        ya_hechos = {d["archivo"] for d in registros if d.get("respuesta", {}).get("ok")}

    if not centro_dir.exists():
        print(f"[setup] Creando centro '{centro_id}' en {centro_dir}...")
        ejecutar_cli(binario, ["--crear-centro", centro_id, str(centro_dir)], config_dir, 120)
        ejecutar_cli(binario, ["--activar", centro_id], config_dir, 120)
    else:
        print(f"[setup] Reanudando centro '{centro_id}' (ya ingeridos: {len(ya_hechos)})...")

    t0 = time.perf_counter()
    for idx, archivo in enumerate(archivos, start=1):
        if archivo.name in ya_hechos:
            continue
        print(f"[{idx}/{len(archivos)}] Ingestando {archivo.name} vía claude -p...", end=" ", flush=True)
        td = time.perf_counter()
        try:
            resp = ejecutar_cli(binario, ["--ingest", str(archivo), "--centro", centro_id], config_dir, 1800)
            dur = round(time.perf_counter() - td, 2)
            estado = resp.get("estado_contenido", "?")
            print(f"OK ({dur}s, doc_id={resp.get('doc_id')}, estado={estado})")
            registros.append({
                "archivo": archivo.name,
                "duracion_s": dur,
                "respuesta": resp,
            })
        except Exception as exc:
            dur = round(time.perf_counter() - td, 2)
            print(f"ERROR ({dur}s): {str(exc)[:180]}")
            registros.append({
                "archivo": archivo.name,
                "duracion_s": dur,
                "error": str(exc)[:500],
                "respuesta": {"ok": False},
            })
            ya_hechos.add(archivo.name)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text(
            json.dumps({"centro_id": centro_id, "documentos": registros}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    print(f"[setup] Centro '{centro_id}' listo en {round(time.perf_counter() - t0, 1)}s.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--objetivo", choices=["financebench", "rgb", "ambos"], default="ambos")
    parser.add_argument("--binario", type=Path, default=BINARIO)
    args = parser.parse_args()

    if not args.binario.is_file():
        raise SystemExit(f"Binario no encontrado: {args.binario}")

    if args.objetivo in ("financebench", "ambos"):
        pdfs = sorted((BASE_DIR / "corpus_financebench").glob("*.pdf"))
        preparar_centro(
            args.binario,
            "ext_financebench_v1",
            BASE_DIR / "isolated_env" / "financebench_config",
            pdfs,
            BASE_DIR / "outputs" / "setup_financebench_log.json",
        )

    if args.objetivo in ("rgb", "ambos"):
        mds = sorted((BASE_DIR / "corpus_rgb").glob("*.md"))
        preparar_centro(
            args.binario,
            "ext_rgb_v1",
            BASE_DIR / "isolated_env" / "rgb_config",
            mds,
            BASE_DIR / "outputs" / "setup_rgb_log.json",
        )


if __name__ == "__main__":
    main()
