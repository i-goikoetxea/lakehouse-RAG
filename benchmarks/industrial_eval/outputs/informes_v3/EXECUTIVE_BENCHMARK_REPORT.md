# Informe Ejecutivo de Estado Real — Evaluación de Madurez Industrial

> **Fecha de emisión:** 2026-12-04
> **Alcance de la evaluación:** 100 de 100 casos auditados (errores de ejecución: 0).
> **Naturaleza del estudio:** Evaluación independiente de caja negra orientada a estándares de fiabilidad industrial.

---

## 1. Semáforo de Preparación para Producción

### Grupo 1: Métricas Estándar de la Comunidad

| Métrica | Dimensión | Umbral Estándar | Resultado Obtenido | Estado |
| :--- | :--- | :---: | :---: | :---: |
| **Recall@5** | Recuperación | ≥ 92 % | **100.0 %** | **APROBADO** |
| **nDCG@5** | Recuperación | ≥ 90 % | **94.4 %** | **APROBADO** |
| **Version Precision** | Control de Versiones | ≥ 95 % | **100.0 %** | **APROBADO** |
| **Table Integrity Rate** | Recuperación Tabular | ≥ 95 % | **100.0 %** | **APROBADO** |
| **Faithfulness** | Fidelidad y Seguridad | ≥ 96 % | **95.3 %** | **EN RIESGO** |
| **Negative Rejection Rate** | Fidelidad y Seguridad | ≥ 98 % | **100.0 %** | **APROBADO** |
| **False Abstention Rate** | Fidelidad y Seguridad | ≤ 3 % | **0.0 %** | **APROBADO** |
| **Multi-hop Accuracy** | Razonamiento Cruzado | ≥ 88 % | **100.0 %** | **APROBADO** |

### Grupo 2: Métricas Extendidas de Rigor Industrial (Agregadas)

Estas mediciones complementarias evalúan capacidades adicionales de alto valor en entornos regulados que van más allá de los indicadores habituales del sector:

| Métrica Agregada | Casos Evaluados | Resultado Obtenido | Qué certifica |
| :--- | :---: | :---: | :--- |
| **Exactitud de Cita de Página** | 18 | **100.0 %** | Referencia exacta de página en documentación extensa verificable |
| **Equivalencia de Unidades de Medida** | 6 | **100.0 %** | Resolución correcta cuando la consulta usa unidades distintas a la tabla |
| **Preservación de Notas al Pie y Condiciones** | 8 | **100.0 %** | Inclusión de excepciones y notas obligatorias junto al valor principal |

---

## 2. Matriz de Confusión de Abstención y Seguridad

| Realidad del Caso | El sistema responde | El sistema se abstiene («No consta») |
| :--- | :---: | :---: |
| **Dato sí existe en el corpus** | **74** aciertos (Verdaderos Positivos) / **1** respuestas con error | **0** falsas abstenciones (Falsos Negativos) |
| **Dato NO existe en el corpus** | **0** alucinaciones (Falsos Positivos) | **25** rechazos correctos (Verdaderos Negativos) |

---

## 3. Rendimiento por Tipología Documental

| Tipología Documental | Casos Evaluados | Precisión Global | Fidelidad Media |
| :--- | :---: | :---: | :---: |
| **Texto normativo puro** | 22 | 95.5 % | 92.9 % |
| **Tablas simples** | 25 | 100.0 % | 96.2 % |
| **Tablas de doble entrada** | 53 | 100.0 % | 95.9 % |

---

## 4. Perfil de Latencia y Consumo de Contexto

| Etapa del Pipeline | Mediana (P50) | Percentil 95 (P95) |
| :--- | :---: | :---: |
| **Etapa de recuperación documental** | 791.33 ms | 1232.32 ms |
| **Etapa de síntesis y respuesta** | 10440.86 ms | 17400.58 ms |
| **Tiempo total de punta a punta** | **11046.27 ms** | **18337.1 ms** |

* **Consumo medio de contexto inyectado por consulta:** 5955.2 tokens estimados (línea base informativa).
