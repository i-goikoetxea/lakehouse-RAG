//! Lado del proceso hijo de la extracción de PDF con pdfium (`ssd_generalidad_4_piezas.md` §1.2).
//!
//! `lakehouse_rag_cli --extraer-texto-pdf` lee el PDF por stdin y escribe por stdout un JSON con el
//! texto crudo de cada página. pdfium es C++: un PDF hostil que explote un fallo solo compromete
//! este proceso, que no tiene acceso al estado de la app. El padre (`pdf_parser.rs`) limita su
//! tiempo y su memoria.
//!
//! - La DLL se carga solo por **ruta absoluta** (junto al ejecutable o en `LAKEHOUSE_RAG_PDFIUM`),
//!   nunca por la ruta de búsqueda del sistema, y solo si su sha256 es el fijado aquí.
//! - La versión es la de `pdfium-binaries` fijada en `VERSION_PDFIUM`; la descarga
//!   `scripts/obtener_pdfium.ps1`.

use std::io::{Read, Write};
use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

/// Argumento oculto del binario de consola que arranca el proceso hijo
pub const ARGUMENTO_EXTRAER_TEXTO_PDF: &str = "--extraer-texto-pdf";
/// Ruta absoluta alternativa de la DLL (por ejemplo, para los tests)
pub const VARIABLE_RUTA_PDFIUM: &str = "LAKEHOUSE_RAG_PDFIUM";
/// Publicación de `bblanchon/pdfium-binaries`, la misma que los bindings `pdfium_8125`
pub const VERSION_PDFIUM: &str = "chromium/8125";
pub const NOMBRE_BIBLIOTECA_PDFIUM: &str = "pdfium.dll";
/// sha256 de `bin/pdfium.dll` de `pdfium-win-x64.tgz` (`VERSION_PDFIUM`)
pub const SHA256_PDFIUM: &str = "4b0dec92555d69437bef0df37be630181ab3e83a6823ca264ede355a4f2ef994";
/// Un PDF más grande se rechaza antes de leerlo entero
pub const MAX_BYTES_PDF: u64 = 1 << 30;
pub const INSTRUCCION_OBTENER_PDFIUM: &str =
    "ejecuta scripts/obtener_pdfium.ps1 y vuelve a compilar, o fija LAKEHOUSE_RAG_PDFIUM";

/// Respuesta del proceso hijo, en una sola línea JSON por stdout
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum RespuestaExtraccion {
    Paginas(Vec<PaginaExtraida>),
    Error(String),
}

/// Texto crudo de una página (base 1); `None` si pdfium no pudo leerla
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct PaginaExtraida {
    pub pagina: u32,
    pub texto: Option<String>,
}

/// Punto de entrada del subcomando oculto. Devuelve el código de salida del proceso
pub fn ejecutar_extraccion_por_stdio() -> i32 {
    let respuesta = match leer_pdf_de_stdin() {
        Ok(bytes) => extraer_con_pdfium(&bytes),
        Err(motivo) => RespuestaExtraccion::Error(motivo),
    };
    let codigo = i32::from(matches!(respuesta, RespuestaExtraccion::Error(_)));
    let linea = serde_json::to_string(&respuesta)
        .unwrap_or_else(|_| r#"{"error":"no se pudo serializar la respuesta"}"#.to_string());
    let mut salida = std::io::stdout().lock();
    if writeln!(salida, "{linea}")
        .and_then(|()| salida.flush())
        .is_err()
    {
        return 2;
    }
    codigo
}

fn leer_pdf_de_stdin() -> Result<Vec<u8>, String> {
    let mut bytes = Vec::new();
    std::io::stdin()
        .lock()
        .take(MAX_BYTES_PDF + 1)
        .read_to_end(&mut bytes)
        .map_err(|e| format!("no se pudo leer el PDF: {e}"))?;
    if bytes.len() as u64 > MAX_BYTES_PDF {
        return Err("el PDF supera el tamaño máximo".to_string());
    }
    Ok(bytes)
}

/// Ruta absoluta de la DLL: `LAKEHOUSE_RAG_PDFIUM` o junto al ejecutable. Nunca un nombre suelto,
/// que Windows buscaría en la ruta de búsqueda del sistema
pub fn ruta_biblioteca_pdfium() -> Result<PathBuf, String> {
    let ruta = match std::env::var_os(VARIABLE_RUTA_PDFIUM) {
        Some(valor) if !valor.is_empty() => PathBuf::from(valor),
        _ => std::env::current_exe()
            .map_err(|e| format!("no se pudo localizar el ejecutable: {e}"))?
            .parent()
            .ok_or("el ejecutable no tiene carpeta")?
            .join(NOMBRE_BIBLIOTECA_PDFIUM),
    };
    if !ruta.is_absolute() {
        return Err(format!(
            "{VARIABLE_RUTA_PDFIUM} debe ser una ruta absoluta: {}",
            ruta.display()
        ));
    }
    Ok(ruta)
}

/// Comprueba que la DLL existe y que su sha256 es el fijado
pub fn verificar_biblioteca(ruta: &Path) -> Result<(), String> {
    let bytes = std::fs::read(ruta).map_err(|_| {
        format!(
            "falta la biblioteca pdfium ({VERSION_PDFIUM}) en {}: {INSTRUCCION_OBTENER_PDFIUM}",
            ruta.display()
        )
    })?;
    let huella = format!("{:x}", Sha256::digest(&bytes));
    if huella != SHA256_PDFIUM {
        return Err(format!(
            "la biblioteca pdfium de {} no es la versión fijada {VERSION_PDFIUM} (sha256 {huella}): \
             {INSTRUCCION_OBTENER_PDFIUM}",
            ruta.display()
        ));
    }
    Ok(())
}

/// Segmento de texto con geometría en puntos PDF (origen abajo-izquierda)
#[derive(Debug, Clone, PartialEq)]
pub struct SegmentoVisual {
    pub texto: String,
    pub x0: f32,
    pub x1: f32,
    pub y_centro: f32,
}

/// Agrupa segmentos por fila visual y reconstruye bloques tabulares vectoriales (≥ 3 filas y
/// ≥ 3 columnas separadas por > 8 pt) en tablas Markdown (`| col |`). Devuelve `None` si la
/// página no contiene ningún bloque tabular claro, preservando así el texto crudo original.
pub fn reconstruir_pagina_con_tablas(segmentos: &[SegmentoVisual]) -> Option<String> {
    const TOL_Y_FILA: f32 = 3.5;
    const GAP_COLUMNA: f32 = 8.0;
    const TOL_X_COLUMNA: f32 = 14.0;
    const MIN_COLUMNAS: usize = 3;
    const MIN_FILAS_TABLA: usize = 3;

    let mut ordenados: Vec<&SegmentoVisual> = segmentos
        .iter()
        .filter(|s| !s.texto.trim().is_empty())
        .collect();
    if ordenados.is_empty() {
        return None;
    }
    ordenados.sort_by(|a, b| {
        b.y_centro
            .total_cmp(&a.y_centro)
            .then_with(|| a.x0.total_cmp(&b.x0))
    });

    // 1. Agrupar en filas visuales y fusionar palabras cercanas de la misma celda
    let mut filas: Vec<Vec<(f32, f32, String)>> = Vec::new();
    let mut y_ref: Vec<f32> = Vec::new();
    for seg in ordenados {
        let idx = y_ref
            .iter()
            .position(|&y| (y - seg.y_centro).abs() <= TOL_Y_FILA);
        let fila = match idx {
            Some(i) => &mut filas[i],
            None => {
                y_ref.push(seg.y_centro);
                filas.push(Vec::new());
                filas.last_mut().expect("fila recién creada")
            }
        };
        fila.push((seg.x0, seg.x1, seg.texto.trim().to_string()));
    }

    let filas_celdas: Vec<Vec<(f32, String)>> = filas
        .into_iter()
        .map(|mut fila| {
            fila.sort_by(|a, b| a.0.total_cmp(&b.0));
            let mut celdas: Vec<(f32, f32, String)> = Vec::new();
            for (x0, x1, txt) in fila {
                if let Some(prev) = celdas.last_mut()
                    && x0 - prev.1 <= GAP_COLUMNA
                {
                    if !prev.2.ends_with('-') {
                        prev.2.push(' ');
                    }
                    prev.2.push_str(&txt);
                    prev.1 = prev.1.max(x1);
                    continue;
                }
                celdas.push((x0, x1, txt));
            }
            celdas
                .into_iter()
                .map(|(x0, _, txt)| (x0, txt.replace('|', "/")))
                .collect()
        })
        .collect();

    // 2. Detectar rachas contiguas de filas multicolumna
    let mut salida: Vec<String> = Vec::with_capacity(filas_celdas.len());
    let mut detecto_tabla = false;
    let mut i = 0;
    while i < filas_celdas.len() {
        if filas_celdas[i].len() >= MIN_COLUMNAS {
            let mut j = i;
            while j < filas_celdas.len() && filas_celdas[j].len() >= MIN_COLUMNAS {
                j += 1;
            }
            if j - i >= MIN_FILAS_TABLA {
                let bloque = &filas_celdas[i..j];
                // Calcular anclas de columna por agrupamiento de x0
                let mut todas_x: Vec<f32> = bloque
                    .iter()
                    .flat_map(|f| f.iter().map(|(x, _)| *x))
                    .collect();
                todas_x.sort_by(f32::total_cmp);
                let mut anclas: Vec<f32> = Vec::new();
                for x in todas_x {
                    if anclas
                        .last()
                        .is_none_or(|&prev| (x - prev).abs() > TOL_X_COLUMNA)
                    {
                        anclas.push(x);
                    }
                }
                if anclas.len() >= MIN_COLUMNAS {
                    detecto_tabla = true;
                    for (fila_idx, fila) in bloque.iter().enumerate() {
                        let mut cols = vec![String::new(); anclas.len()];
                        for (x, txt) in fila {
                            let col_idx = anclas
                                .iter()
                                .enumerate()
                                .min_by(|(_, a), (_, b)| (*a - x).abs().total_cmp(&(*b - x).abs()))
                                .map_or(0, |(idx, _)| idx);
                            if !cols[col_idx].is_empty() {
                                cols[col_idx].push(' ');
                            }
                            cols[col_idx].push_str(txt);
                        }
                        salida.push(format!("| {} |", cols.join(" | ")));
                        if fila_idx == 0 {
                            let sep = vec!["---"; anclas.len()].join(" | ");
                            salida.push(format!("| {sep} |"));
                        }
                    }
                    i = j;
                    continue;
                }
            }
        }
        let linea = filas_celdas[i]
            .iter()
            .map(|(_, t)| t.as_str())
            .collect::<Vec<_>>()
            .join(" ");
        salida.push(linea);
        i += 1;
    }

    detecto_tabla.then(|| salida.join("\n"))
}

fn extraer_con_pdfium(bytes: &[u8]) -> RespuestaExtraccion {
    use pdfium_render::prelude::Pdfium;

    let ruta = match ruta_biblioteca_pdfium() {
        Ok(ruta) => ruta,
        Err(motivo) => return RespuestaExtraccion::Error(motivo),
    };
    if let Err(motivo) = verificar_biblioteca(&ruta) {
        return RespuestaExtraccion::Error(motivo);
    }
    let enlaces = match Pdfium::bind_to_library(&ruta) {
        Ok(enlaces) => enlaces,
        Err(e) => {
            return RespuestaExtraccion::Error(format!(
                "no se pudo cargar pdfium de {}: {e}",
                ruta.display()
            ));
        }
    };
    let pdfium = Pdfium::new(enlaces);
    let documento = match pdfium.load_pdf_from_byte_slice(bytes, None) {
        Ok(documento) => documento,
        Err(e) => return RespuestaExtraccion::Error(format!("pdfium no pudo abrirlo ({e})")),
    };
    let paginas = documento.pages();
    let total = paginas.len().max(0);
    RespuestaExtraccion::Paginas(
        (0..total)
            .map(|indice| PaginaExtraida {
                pagina: u32::try_from(indice + 1).unwrap_or(u32::MAX),
                texto: paginas
                    .get(indice)
                    .and_then(|pagina| {
                        pagina.text().map(|texto| {
                            let segmentos: Vec<SegmentoVisual> = texto
                                .segments()
                                .iter()
                                .map(|seg| {
                                    let b = seg.bounds();
                                    SegmentoVisual {
                                        texto: seg.text(),
                                        x0: b.left().value,
                                        x1: b.right().value,
                                        y_centro: (b.top().value + b.bottom().value) * 0.5,
                                    }
                                })
                                .collect();
                            reconstruir_pagina_con_tablas(&segmentos).unwrap_or_else(|| texto.all())
                        })
                    })
                    .ok()
                    .map(|texto| traducir_artefactos_pdfium(&texto)),
            })
            .collect(),
    )
}

/// Convenciones propias de la salida de pdfium, que no son texto del documento:
/// - los saltos de línea son `\r\n`;
/// - un guion de corte de palabra sale como `U+0002`, y pdfium une a esa línea la siguiente.
///   Se restauran el guion y el salto, como en la página: si no, un encabezado numerado seguido
///   de un párrafo cortado se convierte en una línea larga que ya no parece un encabezado.
///
/// El resto de controles se conserva: la compuerta de legibilidad los mide.
pub fn traducir_artefactos_pdfium(texto: &str) -> String {
    texto
        .replace("\r\n", "\n")
        .replace('\r', "\n")
        .replace("\u{0002}\n", "\u{0002}")
        .replace('\u{0002}', "-\n")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_los_saltos_de_pdfium_pasan_a_saltos_de_linea() {
        assert_eq!(
            traducir_artefactos_pdfium("uno\r\ndos\rtres\n"),
            "uno\ndos\ntres\n"
        );
    }

    #[test]
    fn test_reconstruye_tabla_vectorial_a_markdown_preservando_columnas() {
        let segs = vec![
            // Encabezado (y=700)
            SegmentoVisual {
                texto: "Task".into(),
                x0: 40.0,
                x1: 70.0,
                y_centro: 700.0,
            },
            SegmentoVisual {
                texto: "MSA".into(),
                x0: 200.0,
                x1: 225.0,
                y_centro: 700.0,
            },
            SegmentoVisual {
                texto: "TD".into(),
                x0: 260.0,
                x1: 275.0,
                y_centro: 700.0,
            },
            SegmentoVisual {
                texto: "EMD".into(),
                x0: 310.0,
                x1: 335.0,
                y_centro: 700.0,
            },
            // Fila 1 (y=680)
            SegmentoVisual {
                texto: "201".into(),
                x0: 40.0,
                x1: 60.0,
                y_centro: 680.0,
            },
            SegmentoVisual {
                texto: "G".into(),
                x0: 202.0,
                x1: 212.0,
                y_centro: 680.0,
            },
            SegmentoVisual {
                texto: "S".into(),
                x0: 262.0,
                x1: 270.0,
                y_centro: 680.0,
            },
            SegmentoVisual {
                texto: "S".into(),
                x0: 312.0,
                x1: 320.0,
                y_centro: 680.0,
            },
            // Fila 2 (y=660)
            SegmentoVisual {
                texto: "202".into(),
                x0: 40.0,
                x1: 60.0,
                y_centro: 660.0,
            },
            SegmentoVisual {
                texto: "S".into(),
                x0: 202.0,
                x1: 210.0,
                y_centro: 660.0,
            },
            SegmentoVisual {
                texto: "G".into(),
                x0: 262.0,
                x1: 272.0,
                y_centro: 660.0,
            },
            SegmentoVisual {
                texto: "S".into(),
                x0: 312.0,
                x1: 320.0,
                y_centro: 660.0,
            },
        ];
        let md = reconstruir_pagina_con_tablas(&segs).expect("debe detectar la tabla");
        assert!(md.contains("| Task | MSA | TD | EMD |"));
        assert!(md.contains("| --- | --- | --- | --- |"));
        assert!(md.contains("| 202 | S | G | S |"));
    }

    #[test]
    fn test_pagina_narrativa_sin_rejilla_devuelve_none() {
        let segs = vec![
            SegmentoVisual {
                texto: "Párrafo narrativo normal".into(),
                x0: 40.0,
                x1: 240.0,
                y_centro: 700.0,
            },
            SegmentoVisual {
                texto: "Segunda línea del párrafo".into(),
                x0: 40.0,
                x1: 250.0,
                y_centro: 680.0,
            },
        ];
        assert!(reconstruir_pagina_con_tablas(&segs).is_none());
    }

    #[test]
    fn test_el_guion_de_corte_de_pdfium_vuelve_a_ser_un_guion_al_final_de_su_linea() {
        // pdfium une la línea siguiente a la cortada: se restaura el salto, como en la página
        assert_eq!(
            traducir_artefactos_pdfium("8.2 Theorem. fol\u{0002}lowing property.\r\nNext"),
            "8.2 Theorem. fol-\nlowing property.\nNext"
        );
        assert_eq!(
            traducir_artefactos_pdfium("subse\u{0002}\r\nquent"),
            "subse-\nquent"
        );
    }

    #[test]
    fn test_los_demas_controles_se_conservan_para_la_compuerta() {
        assert_eq!(
            traducir_artefactos_pdfium("de\u{000C}ne\u{FFFD}"),
            "de\u{000C}ne\u{FFFD}"
        );
    }

    #[test]
    fn test_una_dll_inexistente_da_un_error_accionable() {
        let motivo = verificar_biblioteca(Path::new("C:/no/existe/pdfium.dll")).unwrap_err();
        assert!(motivo.contains("obtener_pdfium.ps1"), "{motivo}");
        assert!(motivo.contains(VERSION_PDFIUM), "{motivo}");
    }

    #[test]
    fn test_una_dll_con_otro_sha256_se_rechaza() {
        let carpeta = tempfile::tempdir().unwrap();
        let falsa = carpeta.path().join(NOMBRE_BIBLIOTECA_PDFIUM);
        std::fs::write(&falsa, b"MZ no es pdfium").unwrap();
        let motivo = verificar_biblioteca(&falsa).unwrap_err();
        assert!(motivo.contains("no es la versión fijada"), "{motivo}");
    }

    #[test]
    fn test_la_respuesta_del_hijo_viaja_en_json() {
        let respuesta = RespuestaExtraccion::Paginas(vec![
            PaginaExtraida {
                pagina: 1,
                texto: Some("α\u{000C}".to_string()),
            },
            PaginaExtraida {
                pagina: 2,
                texto: None,
            },
        ]);
        let linea = serde_json::to_string(&respuesta).unwrap();
        assert_eq!(
            serde_json::from_str::<RespuestaExtraccion>(&linea).unwrap(),
            respuesta
        );
        let error: RespuestaExtraccion = serde_json::from_str(r#"{"error":"x"}"#).unwrap();
        assert_eq!(error, RespuestaExtraccion::Error("x".to_string()));
    }
}
