"""Prepara el centro aislado exclusivo del benchmark industrial e ingesta el corpus de dos capas.

Solo invoca el binario compilado en modo caja negra; nunca modifica código de producción ni toca
los centros reales del usuario.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks"))

from lakehouse.cli import ClienteCli, comando_de_binario  # noqa: E402

BINARIO_CLI = ROOT / "dist" / "main" / "lakehouse_rag_cli.exe"
PDF_PUBLICO = ROOT / "benchmarks" / ".cache" / "datasets" / "mil-std-882e-c1.pdf"
SHA256_ESPERADO_PDF = "ba0fa5334a2cd5e3f796367ee50509ecd0bb8f0ecb64e206b5dac8393d652341"

EVAL_DIR = Path(__file__).resolve().parent
CORPUS_DIR = EVAL_DIR / "corpus"
ISOLATED_DIR = EVAL_DIR / "isolated_env"
CENTRO_ID = "bench_industrial_v1"

ORDEN_INGESTA = [
    PDF_PUBLICO,
    CORPUS_DIR / "IND-CAL-01_rev01.md",
    CORPUS_DIR / "IND-CAL-01_rev02.md",
    CORPUS_DIR / "IND-SOL-02_rev01.md",
    CORPUS_DIR / "IND-SOL-02_rev02.md",
    CORPUS_DIR / "IND-HID-03_rev01.md",
    CORPUS_DIR / "IND-HID-03_rev02.md",
    CORPUS_DIR / "IND-SEG-04_rev01.md",
    CORPUS_DIR / "IND-SEG-04_rev02.md",
]


def sha256_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--binario", type=Path, default=BINARIO_CLI)
    parser.add_argument("--isolated-dir", type=Path, default=ISOLATED_DIR)
    parser.add_argument("--log", type=Path, default=EVAL_DIR / "outputs" / "setup_center_log.json")
    args = parser.parse_args()

    binario_cli = args.binario
    isolated_dir = args.isolated_dir

    if not binario_cli.is_file():
        raise SystemExit(f"Binario no encontrado: {binario_cli}")
    if not PDF_PUBLICO.is_file():
        raise SystemExit(f"PDF público no encontrado: {PDF_PUBLICO}")
    sha_actual = sha256_archivo(PDF_PUBLICO)
    if sha_actual != SHA256_ESPERADO_PDF:
        raise SystemExit(f"SHA-256 inválido en PDF público: {sha_actual}")

    config_dir = isolated_dir / "config"
    centro_dir = isolated_dir / "config" / "centros" / CENTRO_ID
    config_dir.mkdir(parents=True, exist_ok=True)

    cli = ClienteCli(comando_de_binario(binario_cli), config_dir, timeout_ingesta_s=1800)

    registro = []
    t0 = time.perf_counter()

    print(f"[setup] Creando y activando centro aislado '{CENTRO_ID}' en {centro_dir}...")
    try:
        res_crear = cli.crear_centro(CENTRO_ID, centro_dir)
        print(f"  crear_centro: ok ({res_crear.get('ok')})")
    except Exception as exc:
        print(f"  crear_centro aviso (puede ya existir): {exc}")

    res_act = cli.activar(CENTRO_ID)
    print(f"  activar: ok ({res_act.get('ok')})")

    for archivo in ORDEN_INGESTA:
        if not archivo.is_file():
            raise SystemExit(f"Falta archivo de corpus: {archivo}")
        print(f"[setup] Ingestando {archivo.name}...")
        t_doc = time.perf_counter()
        res = cli.ingestar(archivo, CENTRO_ID)
        dur = time.perf_counter() - t_doc
        print(f"  -> {archivo.name} OK en {dur:.1f}s (doc_id={res.get('doc_id')}, rev={res.get('revision')})")
        registro.append({
            "archivo": archivo.name,
            "sha256": sha256_archivo(archivo),
            "duracion_s": round(dur, 2),
            "respuesta": res,
        })

    # Verificar integridad del centro
    integridad = cli._invocar(["--integridad", CENTRO_ID], 120)[0]
    resumen = {
        "centro_id": CENTRO_ID,
        "config_dir": str(config_dir),
        "binario": str(binario_cli),
        "total_duracion_s": round(time.perf_counter() - t0, 2),
        "documentos": registro,
        "integridad": integridad,
    }
    out_path = args.log
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[setup] COMPLETADO en {resumen['total_duracion_s']}s. Log en {out_path}")


if __name__ == "__main__":
    main()
