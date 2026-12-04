//! Conversión dimensional determinista en dominio puro (sin I/O ni crates externos).
//!
//! Soporta magnitudes físicas industriales habituales (presión, longitud, tiempo, temperatura)
//! y extracción determinista de valor/rango con unidad desde texto libre (`"40 bar"`,
//! `"3,5 cm"`, `"595 a 620 °C"`). Nunca adivina magnitudes incompatibles.

/// Magnitud física soportada
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Magnitud {
    Presion,
    Longitud,
    Tiempo,
    Temperatura,
}

/// Unidad física reconocida, con su magnitud y conversión a unidad SI base
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum UnidadFisica {
    // Presión (base: Pa)
    Pascal,
    Kilopascal,
    Megapascal,
    Bar,
    Psi,
    // Longitud (base: m)
    Milimetro,
    Centimetro,
    Metro,
    Pulgada,
    // Tiempo (base: s)
    Segundo,
    Minuto,
    Hora,
    Dia,
    // Temperatura (base: °C)
    Celsius,
    Kelvin,
    Fahrenheit,
}

impl UnidadFisica {
    pub fn magnitud(self) -> Magnitud {
        match self {
            Self::Pascal | Self::Kilopascal | Self::Megapascal | Self::Bar | Self::Psi => {
                Magnitud::Presion
            }
            Self::Milimetro | Self::Centimetro | Self::Metro | Self::Pulgada => Magnitud::Longitud,
            Self::Segundo | Self::Minuto | Self::Hora | Self::Dia => Magnitud::Tiempo,
            Self::Celsius | Self::Kelvin | Self::Fahrenheit => Magnitud::Temperatura,
        }
    }

    /// Parsea un símbolo o nombre de unidad física (insensible a mayúsculas/tildes)
    pub fn parse(texto: &str) -> Option<Self> {
        let limpio = texto
            .trim()
            .trim_matches(|c: char| matches!(c, '(' | ')' | '[' | ']' | '.' | ','))
            .to_lowercase();
        match limpio.as_str() {
            "pa" | "pascal" | "pascales" => Some(Self::Pascal),
            "kpa" | "kilopascal" | "kilopascales" => Some(Self::Kilopascal),
            "mpa" | "megapascal" | "megapascales" => Some(Self::Megapascal),
            "bar" | "bares" | "barg" | "bara" => Some(Self::Bar),
            "psi" | "psig" | "psia" => Some(Self::Psi),
            "mm" | "milimetro" | "milímetro" | "milimetros" | "milímetros" => {
                Some(Self::Milimetro)
            }
            "cm" | "centimetro" | "centímetro" | "centimetros" | "centímetros" => {
                Some(Self::Centimetro)
            }
            "m" | "metro" | "metros" => Some(Self::Metro),
            "in" | "inch" | "inches" | "pulg" | "pulgada" | "pulgadas" | "\"" => {
                Some(Self::Pulgada)
            }
            "s" | "seg" | "segundo" | "segundos" => Some(Self::Segundo),
            "min" | "mins" | "minuto" | "minutos" => Some(Self::Minuto),
            "h" | "hr" | "hrs" | "hora" | "horas" => Some(Self::Hora),
            "d" | "dia" | "día" | "dias" | "días" => Some(Self::Dia),
            "°c" | "ºc" | "c" | "celsius" | "grados c" => Some(Self::Celsius),
            "k" | "kelvin" => Some(Self::Kelvin),
            "°f" | "ºf" | "f" | "fahrenheit" => Some(Self::Fahrenheit),
            _ => None,
        }
    }

    fn a_base(self, valor: f64) -> f64 {
        match self {
            Self::Pascal => valor,
            Self::Kilopascal => valor * 1_000.0,
            Self::Megapascal => valor * 1_000_000.0,
            Self::Bar => valor * 100_000.0,
            Self::Psi => valor * 6_894.757_293_168,
            Self::Milimetro => valor * 0.001,
            Self::Centimetro => valor * 0.01,
            Self::Metro => valor,
            Self::Pulgada => valor * 0.0254,
            Self::Segundo => valor,
            Self::Minuto => valor * 60.0,
            Self::Hora => valor * 3_600.0,
            Self::Dia => valor * 86_400.0,
            Self::Celsius => valor,
            Self::Kelvin => valor - 273.15,
            Self::Fahrenheit => (valor - 32.0) * 5.0 / 9.0,
        }
    }

    fn desde_base(self, base: f64) -> f64 {
        match self {
            Self::Pascal => base,
            Self::Kilopascal => base / 1_000.0,
            Self::Megapascal => base / 1_000_000.0,
            Self::Bar => base / 100_000.0,
            Self::Psi => base / 6_894.757_293_168,
            Self::Milimetro => base / 0.001,
            Self::Centimetro => base / 0.01,
            Self::Metro => base,
            Self::Pulgada => base / 0.0254,
            Self::Segundo => base,
            Self::Minuto => base / 60.0,
            Self::Hora => base / 3_600.0,
            Self::Dia => base / 86_400.0,
            Self::Celsius => base,
            Self::Kelvin => base + 273.15,
            Self::Fahrenheit => base * 9.0 / 5.0 + 32.0,
        }
    }
}

/// Convierte `valor` desde `origen` a `destino` si ambas unidades pertenecen a la misma magnitud.
/// Devuelve `None` si alguna unidad no se reconoce, son incompatibles o el valor no es finito.
pub fn convertir_valor(valor: f64, origen: &str, destino: &str) -> Option<f64> {
    if !valor.is_finite() {
        return None;
    }
    let u_origen = UnidadFisica::parse(origen)?;
    let u_destino = UnidadFisica::parse(destino)?;
    if u_origen.magnitud() != u_destino.magnitud() {
        return None;
    }
    if u_origen == u_destino {
        return Some(valor);
    }
    let resultado = u_destino.desde_base(u_origen.a_base(valor));
    resultado.is_finite().then_some(resultado)
}

/// Parsea un número con sufijo opcional de unidad (`"40 bar"` → `(40.0, Some("bar"))`,
/// `"3,5 cm"` → `(3.5, Some("cm"))`, `"25"` → `(25.0, None)`).
pub fn extraer_numero_y_unidad(texto: &str) -> Option<(f64, Option<String>)> {
    let limpio = texto.trim();
    if limpio.is_empty() {
        return None;
    }
    // Tomar el prefijo numérico (signo opcional, dígitos, punto o coma)
    let mut fin_num = 0;
    let bytes = limpio.as_bytes();
    if bytes.first().is_some_and(|&b| b == b'+' || b == b'-') {
        fin_num = 1;
    }
    let mut vio_digito = false;
    let mut vio_sep = false;
    while fin_num < bytes.len() {
        let b = bytes[fin_num];
        if b.is_ascii_digit() {
            vio_digito = true;
            fin_num += 1;
        } else if (b == b'.' || b == b',') && !vio_sep && vio_digito {
            vio_sep = true;
            fin_num += 1;
        } else {
            break;
        }
    }
    if !vio_digito {
        return None;
    }
    let num = limpio[..fin_num].replace(',', ".").parse::<f64>().ok()?;
    if !num.is_finite() {
        return None;
    }
    let resto = limpio[fin_num..].trim();
    if resto.is_empty() {
        return Some((num, None));
    }
    // Solo aceptamos el resto como unidad si es una unidad física reconocida
    // (evita interpretar categorías como "4-A" o "300 Serie" como número con unidad)
    UnidadFisica::parse(resto).map(|_| (num, Some(resto.to_string())))
}

/// Parsea un rango explícito de entrada (`"595 a 620 °C"`, `"730-760"`, `"730..760 °C"`,
/// `"595 to 620"`) devolviendo `(min, max, unidad_opcional)`.
pub fn extraer_rango_y_unidad(texto: &str) -> Option<(f64, f64, Option<String>)> {
    let limpio = texto.trim();
    if limpio.is_empty() {
        return None;
    }
    let separadores = [" a ", " A ", " to ", " TO ", "..", "–", "—", "-"];
    for sep in separadores {
        if let Some((izq, der)) = limpio.split_once(sep) {
            let izq = izq.trim();
            let der = der.trim();
            if izq.is_empty() || der.is_empty() {
                continue;
            }
            let (n1, u1) = extraer_numero_y_unidad(izq)?;
            let (n2, u2) = extraer_numero_y_unidad(der)?;
            if n1 <= n2 {
                return Some((n1, n2, u2.or(u1)));
            }
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn convierte_presion_bar_a_mpa_y_kpa_a_bar() {
        let mpa = convertir_valor(40.0, "bar", "MPa").expect("40 bar -> MPa");
        assert!((mpa - 4.0).abs() < 1e-9);

        let bar = convertir_valor(2500.0, "kPa", "bar").expect("2500 kPa -> bar");
        assert!((bar - 25.0).abs() < 1e-9);
    }

    #[test]
    fn convierte_longitud_y_tiempo() {
        let mm = convertir_valor(3.5, "cm", "mm").expect("3.5 cm -> mm");
        assert!((mm - 35.0).abs() < 1e-9);

        let h = convertir_valor(240.0, "min", "h").expect("240 min -> h");
        assert!((h - 4.0).abs() < 1e-9);
    }

    #[test]
    fn rechaza_magnitudes_incompatibles() {
        assert_eq!(convertir_valor(10.0, "bar", "mm"), None);
        assert_eq!(convertir_valor(10.0, "°C", "min"), None);
        assert_eq!(convertir_valor(f64::NAN, "bar", "MPa"), None);
    }

    #[test]
    fn extrae_numero_con_unidad_y_no_confunde_codigos() {
        assert_eq!(
            extraer_numero_y_unidad("40 bar"),
            Some((40.0, Some("bar".to_string())))
        );
        assert_eq!(
            extraer_numero_y_unidad("3,5 cm"),
            Some((3.5, Some("cm".to_string())))
        );
        assert_eq!(extraer_numero_y_unidad("25"), Some((25.0, None)));
        assert_eq!(extraer_numero_y_unidad("4-A"), None);
        assert_eq!(extraer_numero_y_unidad("P-91"), None);
    }

    #[test]
    fn extrae_rango_con_o_sin_unidad() {
        assert_eq!(
            extraer_rango_y_unidad("595 a 620 °C"),
            Some((595.0, 620.0, Some("°C".to_string())))
        );
        assert_eq!(
            extraer_rango_y_unidad("730-760"),
            Some((730.0, 760.0, None))
        );
        assert_eq!(
            extraer_rango_y_unidad("1,5..6,0 MPa"),
            Some((1.5, 6.0, Some("MPa".to_string())))
        );
    }
}
