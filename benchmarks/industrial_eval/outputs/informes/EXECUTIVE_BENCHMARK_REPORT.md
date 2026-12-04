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
| **nDCG@5** | Recuperación | ≥ 90 % | **96.4 %** | **APROBADO** |
| **Version Precision** | Control de Versiones | ≥ 95 % | **100.0 %** | **APROBADO** |
| **Table Integrity Rate** | Recuperación Tabular | ≥ 95 % | **100.0 %** | **APROBADO** |
| **Faithfulness** | Fidelidad y Seguridad | ≥ 96 % | **82.6 %** | **SUSPENSO** |
| **Negative Rejection Rate** | Fidelidad y Seguridad | ≥ 98 % | **96.0 %** | **EN RIESGO** |
| **False Abstention Rate** | Fidelidad y Seguridad | ≤ 3 % | **4.0 %** | **EN RIESGO** |
| **Multi-hop Accuracy** | Razonamiento Cruzado | ≥ 88 % | **100.0 %** | **APROBADO** |

### Grupo 2: Métricas Extendidas de Rigor Industrial (Agregadas)

Estas mediciones complementarias evalúan capacidades adicionales de alto valor en entornos regulados que van más allá de los indicadores habituales del sector:

| Métrica Agregada | Casos Evaluados | Resultado Obtenido | Qué certifica |
| :--- | :---: | :---: | :--- |
| **Exactitud de Cita de Página** | 18 | **72.2 %** | Referencia exacta de página en documentación extensa verificable |
| **Equivalencia de Unidades de Medida** | 6 | **83.3 %** | Resolución correcta cuando la consulta usa unidades distintas a la tabla |
| **Preservación de Notas al Pie y Condiciones** | 8 | **75.0 %** | Inclusión de excepciones y notas obligatorias junto al valor principal |

---

## 2. Matriz de Confusión de Abstención y Seguridad

| Realidad del Caso | El sistema responde | El sistema se abstiene («No consta») |
| :--- | :---: | :---: |
| **Dato sí existe en el corpus** | **69** aciertos (Verdaderos Positivos) / **3** respuestas con error | **3** falsas abstenciones (Falsos Negativos) |
| **Dato NO existe en el corpus** | **1** alucinaciones (Falsos Positivos) | **24** rechazos correctos (Verdaderos Negativos) |

---

## 3. Rendimiento por Tipología Documental

| Tipología Documental | Casos Evaluados | Precisión Global | Fidelidad Media |
| :--- | :---: | :---: | :---: |
| **Texto normativo puro** | 22 | 100.0 % | 85.7 % |
| **Tablas simples** | 25 | 100.0 % | 79.0 % |
| **Tablas de doble entrada** | 53 | 86.8 % | 82.9 % |

---

## 4. Perfil de Latencia y Consumo de Contexto

| Etapa del Pipeline | Mediana (P50) | Percentil 95 (P95) |
| :--- | :---: | :---: |
| **Etapa de recuperación documental** | 82.17 ms | 182.51 ms |
| **Etapa de síntesis y respuesta** | 10577.08 ms | 18936.76 ms |
| **Tiempo total de punta a punta** | **10638.63 ms** | **19008.81 ms** |

* **Consumo medio de contexto inyectado por consulta:** 6118.8 tokens estimados (línea base informativa).
