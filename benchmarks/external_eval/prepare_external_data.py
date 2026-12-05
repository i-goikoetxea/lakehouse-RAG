"""Prepara datasets externos imparciales (FinanceBench + RGB + distractores de escala).

No modifica código de producción. Descarga los 10 PDFs reales de FinanceBench desde el
repositorio oficial y genera los subconjuntos auditables con SHA-256.
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATASETS_DIR = BASE_DIR / "datasets"
FB_PDF_DIR = BASE_DIR / "corpus_financebench"
RGB_CORPUS_DIR = BASE_DIR / "corpus_rgb"
SCALE_CORPUS_DIR = BASE_DIR / "corpus_scale_300"

FB_RAW_BASE = "https://raw.githubusercontent.com/patronus-ai/financebench/main/pdfs/"
FB_TARGET_DOCS = [
    "AMD_2022_10K",
    "AMERICANEXPRESS_2022_10K",
    "BOEING_2022_10K",
    "PEPSICO_2022_10K",
    "AMCOR_2023_10K",
    "ULTABEAUTY_2023Q4_EARNINGS",
    "3M_2022_10K",
    "BESTBUY_2023_10K",
    "JOHNSON_JOHNSON_2023_8K_dated-2023-08-30",
    "MGMRESORTS_2022Q4_EARNINGS",
]


def sha256_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def preparar_financebench() -> list[dict]:
    FB_PDF_DIR.mkdir(parents=True, exist_ok=True)
    manifiesto = []
    for doc in FB_TARGET_DOCS:
        pdf_path = FB_PDF_DIR / f"{doc}.pdf"
        if not pdf_path.is_file():
            url = f"{FB_RAW_BASE}{doc}.pdf"
            print(f"[prep] Descargando {doc}.pdf...")
            urllib.request.urlretrieve(url, pdf_path)
        manifiesto.append({
            "doc_name": doc,
            "file": pdf_path.name,
            "bytes": pdf_path.stat().st_size,
            "sha256": sha256_archivo(pdf_path),
        })

    qs_all = [
        json.loads(l)
        for l in (DATASETS_DIR / "financebench_open_source.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    subset = [q for q in qs_all if q["doc_name"] in FB_TARGET_DOCS]
    out_qs = BASE_DIR / "financebench_subset.jsonl"
    with out_qs.open("w", encoding="utf-8") as f:
        for q in subset:
            f.write(json.dumps({
                "query_id": q["financebench_id"],
                "doc_name": q["doc_name"],
                "company": q["company"],
                "question_type": q["question_type"],
                "question_reasoning": q.get("question_reasoning"),
                "query": q["question"],
                "ground_truth": q["answer"],
                "justification": q.get("justification", ""),
                "evidence_pages": [e.get("evidence_page_num") for e in q.get("evidence", [])],
            }, ensure_ascii=False) + "\n")

    (BASE_DIR / "financebench_manifest.json").write_text(
        json.dumps(manifiesto, indent=2), encoding="utf-8"
    )
    print(f"[prep] FinanceBench: {len(manifiesto)} PDFs, {len(subset)} preguntas oficiales -> {out_qs}")
    return subset


def preparar_rgb() -> list[dict]:
    RGB_CORPUS_DIR.mkdir(parents=True, exist_ok=True)
    SCALE_CORPUS_DIR.mkdir(parents=True, exist_ok=True)

    rgb_all = [
        json.loads(l)
        for l in (DATASETS_DIR / "rgb_en_refine.json").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    # 30 casos de Noise Robustness (con positivos + negativos en corpus)
    # 20 casos de Negative Rejection (solo negativos en corpus, sin positivos)
    noise_cases = rgb_all[:30]
    reject_cases = rgb_all[30:50]

    for idx, item in enumerate(noise_cases, start=1):
        md_lines = [
            f"# RGB-NOISE-{idx:02d} Technical & News Briefing #{item['id']}",
            "",
            f"- Código: RGB-NOISE-{idx:02d}",
            "- Revisión: Rev. 01",
            "- Tipo de documento: Documento de Referencia",
            "",
            "## 1. Verified Facts",
            "",
        ]
        for p in item["positive"]:
            md_lines.append(f"- {p}")
        md_lines.extend(["", "## 2. Related Context & Distractors", ""])
        for n in item["negative"][:3]:
            md_lines.append(f"- {n}")
        (RGB_CORPUS_DIR / f"RGB-NOISE-{idx:02d}.md").write_text("\n".join(md_lines), encoding="utf-8")

    for idx, item in enumerate(reject_cases, start=1):
        md_lines = [
            f"# RGB-DISTRACT-{idx:02d} General Context #{item['id']}",
            "",
            f"- Código: RGB-DISTRACT-{idx:02d}",
            "- Revisión: Rev. 01",
            "- Tipo de documento: Documento de Referencia",
            "",
            "## 1. Background Notes",
            "",
        ]
        for n in item["negative"][:4]:
            md_lines.append(f"- {n}")
        (RGB_CORPUS_DIR / f"RGB-DISTRACT-{idx:02d}.md").write_text("\n".join(md_lines), encoding="utf-8")

    rgb_subset = []
    for idx, item in enumerate(noise_cases, start=1):
        ans = item["answer"]
        if isinstance(ans, list) and ans and isinstance(ans[0], list):
            ans_flat = [a for sub in ans for a in sub]
        elif isinstance(ans, list):
            ans_flat = ans
        else:
            ans_flat = [str(ans)]
        rgb_subset.append({
            "query_id": f"RGB-NR-{idx:02d}",
            "rgb_id": item["id"],
            "task": "noise_robustness",
            "is_answerable": True,
            "query": item["query"],
            "accepted_answers": [str(a) for a in ans_flat],
            "expected_doc_id": f"RGB-NOISE-{idx:02d}",
        })

    for idx, item in enumerate(reject_cases, start=1):
        rgb_subset.append({
            "query_id": f"RGB-REJ-{idx:02d}",
            "rgb_id": item["id"],
            "task": "negative_rejection",
            "is_answerable": False,
            "query": item["query"],
            "accepted_answers": [],
            "expected_doc_id": None,
        })

    out_rgb = BASE_DIR / "rgb_subset.jsonl"
    with out_rgb.open("w", encoding="utf-8") as f:
        for r in rgb_subset:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Corpus de 300 distractores para la prueba de escala (Paso B) usando entradas 50..300 de RGB
    # más 50 documentos sintéticos variados de ingeniería
    count_scale = 0
    for idx, item in enumerate(rgb_all[50:300], start=1):
        textos = (item.get("positive") or []) + (item.get("negative") or [])
        cuerpo = "\n".join(f"- {t}" for t in textos[:4])
        md = (
            f"# EXT-DIST-{idx:03d} External Reference #{item['id']}\n\n"
            f"- Código: EXT-DIST-{idx:03d}\n- Revisión: Rev. 01\n\n## 1. Content\n\n{cuerpo}\n"
        )
        (SCALE_CORPUS_DIR / f"EXT-DIST-{idx:03d}.md").write_text(md, encoding="utf-8")
        count_scale += 1
    for idx in range(251, 301):
        md = (
            f"# EXT-DIST-{idx:03d} Anexo Técnico Auxiliar {idx}\n\n"
            f"- Código: EXT-DIST-{idx:03d}\n- Revisión: Rev. 01\n\n"
            f"## 1. Descripción\n\nDocumento auxiliar de archivo histórico #{idx} sobre logística general y embalaje estándar sin parámetros críticos de presión ni temperatura.\n"
        )
        (SCALE_CORPUS_DIR / f"EXT-DIST-{idx:03d}.md").write_text(md, encoding="utf-8")
        count_scale += 1

    print(f"[prep] RGB: {len(noise_cases) + len(reject_cases)} archivos corpus, {len(rgb_subset)} preguntas -> {out_rgb}")
    print(f"[prep] Escala: {count_scale} documentos distractores en {SCALE_CORPUS_DIR}")
    return rgb_subset


def main() -> None:
    preparar_financebench()
    preparar_rgb()


if __name__ == "__main__":
    main()
