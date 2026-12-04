"""Validador de lista negra para garantizar que los informes públicos no filtren detalles técnicos.

Cualquier término de librerías, lenguajes, motores, bases de datos, arquitectura o herramientas
internas provoca un error duro que impide emitir el documento público contaminado.
"""

from __future__ import annotations

import re

TERMINOS_PROHIBIDOS = [
    # Arquitectura, producto interno y lenguaje
    r"\blakehouse\b",
    r"\brust\b",
    r"\bcargo\b",
    r"\btauri\b",
    r"\bwebview2?\b",
    r"\bpython\b",
    r"\btokio\b",
    r"\bratatui\b",
    r"\bcrossterm\b",
    r"\bserde\b",
    # Almacenamiento, motores de consulta y grafo
    r"\blancedb\b",
    r"\blance\b",
    r"\bdatafusion\b",
    r"\barrow\b",
    r"\bapache\b",
    r"\bpetgraph\b",
    r"\bsqlite\b",
    r"\bpostgres(?:ql)?\b",
    r"\bathena\b",
    r"\bsql\b",
    # Embeddings, indexación y algoritmos internos
    r"\bfastembed\b",
    r"\bonnx\b",
    r"\bbge-?m3\b",
    r"\bmultilingual-?e5\b",
    r"\bbm25\b",
    r"\brrf\b",
    r"\bivf-?pq\b",
    r"\bhnsw\b",
    r"\bembedding(?:s)?\b",
    r"\bvector(?:ial|es)?\b",
    r"\bpdfium\b",
    # Proveedores y modelos LLM / protocolos
    r"\bclaude\b",
    r"\banthropic\b",
    r"\bsonnet\b",
    r"\bhaiku\b",
    r"\bopus\b",
    r"\bfreellmapi\b",
    r"\bmcp\b",
    r"\bjson-?rpc\b",
    r"\bllm-?as-?a-?judge\b",
    # Nombres internos de arquitectura, tablas y herramientas
    r"\bstair\b",
    r"\barn[eé]s\b",
    r"\bguard\b",
    r"\b0[1-7]_[a-z_]+\b",
    r"\bsearch_normative_context\b",
    r"\blookup_double_entry_table\b",
    r"\bquery_operational_matrix\b",
    r"\bexecute_athena_sql\b",
    r"\btraverse_normative_graph\b",
    r"\binspect_lakehouse_catalog\b",
    r"\bstair_navigate_toc\b",
    r"\bstair_get_subtree_context\b",
]

PATRONES_COMPILADOS = [re.compile(p, re.IGNORECASE) for p in TERMINOS_PROHIBIDOS]


class SanitizationError(RuntimeError):
    """Se lanza si un documento público contiene términos técnicos prohibidos."""


def detectar_fugas(texto: str) -> list[dict]:
    """Devuelve lista de incidencias `{linea, termino, fragmento}`."""
    fugas: list[dict] = []
    for num_linea, linea in enumerate(texto.splitlines(), start=1):
        for patron in PATRONES_COMPILADOS:
            for match in patron.finditer(linea):
                fugas.append({
                    "linea": num_linea,
                    "termino": match.group(0),
                    "fragmento": linea.strip()[:140],
                })
    return fugas


def validar_texto_publico(texto: str, nombre_documento: str = "documento público") -> None:
    """Valida que el texto no contenga ningún término prohibido; si lo contiene, falla duro."""
    fugas = detectar_fugas(texto)
    if fugas:
        detalle = "\n".join(
            f"  - Línea {f['linea']}: '{f['termino']}' en \"{f['fragmento']}\""
            for f in fugas[:20]
        )
        raise SanitizationError(
            f"BLOQUEO DE CONFIDENCIALIDAD en {nombre_documento}: "
            f"se detectaron {len(fugas)} menciones prohibidas:\n{detalle}"
        )
