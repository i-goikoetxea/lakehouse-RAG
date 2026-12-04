# Evaluación Empírica de Fiabilidad en Sistemas de Consulta Documental Industrial

**Autor:** Iñaki Goikoetxea - [goicoecheagabriel@gmail.com](mailto:goicoecheagabriel@gmail.com)  
**Revisión:** Rev. 3.0  
**Fecha:** 2026-12-04

---

## Resumen (Abstract)

En entornos industriales regulados, una respuesta aproximada o desactualizada en un asistente documental no es una molestia menor: puede traducirse en errores de operación, incumplimientos normativos o riesgos de seguridad. En este trabajo diseñamos y ejecutamos una evaluación estandarizada de **100 escenarios reales y controlados** para medir, con evidencia reproducible y sin sesgos, si nuestro sistema de consulta documental alcanza el nivel de fiabilidad que exige la industria. El resultado muestra el desempeño exacto del sistema en precisión sobre tablas complejas, respeto por revisiones vigentes frente a documentos derogados, honestidad para declarar «no consta» cuando un dato no existe y razonamiento cruzado entre reglas y matrices técnicas.

---

## 1. Por qué importa medir esto

La mayoría de las pruebas populares de asistentes documentales utilizan artículos enciclopédicos sencillos. Sin embargo, el trabajo industrial real plantea cuatro desafíos mucho más exigentes:

1. **Tablas densas y de doble entrada:** donde un número solo es correcto si se cruza la fila y la columna exactas, sin perder notas al pie.
2. **Documentos vivos con revisiones:** donde una norma antigua y su actualización conviven en el archivo, pero responder con el valor obsoleto es inaceptable.
3. **Límites claros de conocimiento:** donde el sistema debe saber decir *«no consta»* con firmeza antes que inventar o extrapolar un valor.
4. **Reglas condicionadas (*multi-salto*):** donde una cláusula en una página modifica el número que aparece en una tabla en otra sección.

Medir únicamente «si la respuesta suena bien» oculta estos riesgos. Por eso adoptamos un protocolo de auditoría separado por dimensiones que distingue si un acierto o error ocurre al localizar la información, al filtrar versiones o al redactar la respuesta final.

---

## 2. Qué hicimos y cómo lo diseñamos

Para garantizar una medición justa y representativa de lo que espera la comunidad industrial:

* **Evaluación de caja negra e inmutable:** el sistema fue evaluado tal cual está en operación, sin realizar ajustes ni correcciones ad hoc durante la prueba.
* **Corpus limpio en dos capas:** creamos un entorno aislado que combina documentación técnica pública de referencia internacional (verificable por cualquier tercero) junto con un conjunto industrial controlado que incluye pares explícitos de revisiones derogadas y vigentes, tablas de doble entrada y condiciones técnicas cruzadas.
* **Batería de 100 casos auditados:** distribuidos en un 30 % de consultas directas sobre tablas vigentes, 25 % de trampas de prelación y derogación, 25 % de trampas de abstención («no consta») y 20 % de consultas de razonamiento cruzado.
* **Doble calificación:** métricas matemáticas objetivas sobre la información recuperada y las respuestas exactas, complementadas con auditoría semántica de fidelidad afirmación por afirmación.

---

## 3. Qué conseguimos (Resultados Clave)

### Grupo 1: Métricas Estándar de la Comunidad

| Categoría | Métrica | Umbral Estándar | Resultado Obtenido | Estado |
| :--- | :--- | :---: | :---: | :---: |
| Recuperación | **Recall@5** | ≥ 92 % | **100.0 %** | **APROBADO** |
| Recuperación | **nDCG@5** | ≥ 90 % | **94.4 %** | **APROBADO** |
| Control de Versiones | **Version Precision** | ≥ 95 % | **100.0 %** | **APROBADO** |
| Recuperación Tabular | **Table Integrity Rate** | ≥ 95 % | **100.0 %** | **APROBADO** |
| Fidelidad y Seguridad | **Faithfulness** | ≥ 96 % | **95.3 %** | **EN RIESGO** |
| Fidelidad y Seguridad | **Negative Rejection Rate** | ≥ 98 % | **100.0 %** | **APROBADO** |
| Fidelidad y Seguridad | **False Abstention Rate** | ≤ 3 % | **0.0 %** | **APROBADO** |
| Razonamiento Cruzado | **Multi-hop Accuracy** | ≥ 88 % | **100.0 %** | **APROBADO** |

### Grupo 2: Métricas Extendidas de Rigor Industrial (Agregadas)

| Categoría | Métrica Agregada | Casos | Resultado Obtenido |
| :--- | :--- | :---: | :---: |
| Trazabilidad | **Exactitud de Cita de Página** | 18 | **100.0 %** |
| Rigor Técnico | **Equivalencia de Unidades de Medida** | 6 | **100.0 %** |
| Integridad Normativa | **Preservación de Notas al Pie y Condiciones** | 8 | **100.0 %** |

### Perfil Operativo

* **Tiempo de recuperación documental:** mediana **791.33 ms** (P95: 1232.32 ms).
* **Tiempo total de punta a punta:** mediana **11046.27 ms** (P95: 18337.1 ms).

---

## 4. Conclusión

Esta evaluación establece una línea base auditable, transparente y comparable con los estándares que exige la industria. Más allá de las cifras puntuales, deja instalado un procedimiento repetible que permite certificar cada evolución futura del sistema con evidencia objetiva, protegiendo la confiabilidad operativa en escenarios críticos.
