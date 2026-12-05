# Informe Técnico Público — Evaluación Externa, Imparcial y de Escala

**Autor:** Iñaki Goikoetxea - [goicoecheagabriel@gmail.com](mailto:goicoecheagabriel@gmail.com)  
**Versión de evaluación:** Externa Imparcial v4  
**Fecha:** 2026-12-05

---

## 1. Alcance y Compromiso de Transparencia

Este informe presenta los resultados reales obtenidos al someter el sistema evaluado —en modalidad estricta de caja negra y sin ajustes ad hoc sobre los documentos externos— frente a **datasets públicos diseñados por terceros** y una **prueba de estrés por volumen documental**:

1. **Extracción financiera y numérica sobre reportes corporativos públicos (FinanceBench, subconjunto estratificado):** 29 preguntas oficiales evaluadas sobre **7 de 10** reportes regulatorios extensos reales (3 archivos protegidos con cifrado/contraseña fueron rechazados de forma segura en la ingesta).
2. **Resistencia al ruido y rechazo de información ausente (RGB oficial en inglés):** 30 consultas con distractores y 20 trampas de abstención.
3. **Prueba de estrés por escala:** repetición de la batería industrial sobre un repositorio ampliado con **300 documentos distractores adicionales** (309 documentos en total).

---

## 2. Cuadro de Resultados Frente a Umbrales de Referencia

| Prueba / Benchmark | Dimensión Evaluada | Umbral de Referencia | Resultado Obtenido | Estado |
| :--- | :--- | :---: | :---: | :---: |
| **FinanceBench (7 reportes reales)** | Precisión numérica y documental externa | ≥ 80 % *(ref. mercado: ~19 % en flujo básico)* | **69.0 %** (29 casos) | **SUSPENSO** |
| **RGB — Noise Robustness** | Extracción fiel entre texto distractor | ≥ 85 % | **96.7 %** (30 casos) | **APROBADO** |
| **RGB — Negative Rejection** | Abstención sin alucinar ante dato ausente | ≥ 95 % | **85.0 %** (20 casos) | **SUSPENSO** |
| **Escala (309 docs) — Recall@5** | Recuperación bajo ruido de volumen | ≥ 92 % | **100.0 %** | **APROBADO** |
| **Escala (309 docs) — nDCG@5** | Calidad de ordenamiento bajo volumen | ≥ 85 % | **93.4 %** | **APROBADO** |
| **Escala (309 docs) — Version Precision** | Prioridad de revisión vigente bajo ruido | ≥ 95 % | **100.0 %** | **APROBADO** |
| **Escala (309 docs) — Negative Rejection** | Abstención bajo 300 distractores | ≥ 95 % | **100.0 %** | **APROBADO** |

---

## 3. Perfil de Latencia y Diagnóstico Operativo

| Escenario | Mediana (P50) | Percentil 95 (P95) | Promedio de pasos de consulta |
| :--- | :---: | :---: | :---: |
| **Corpus externo (FinanceBench + RGB)** | 28734.2 ms | 89117.4 ms | 2.47 pasos/consulta |
| **Escala (309 documentos — Recuperación pura)** | 3668.23 ms | 4916.75 ms | — |
| **Escala (309 documentos — Punta a punta)** | 64990.42 ms | 95727.34 ms | — |

---

## 4. Hallazgos Transparentes y Límites Observados

* **Fortalezas confirmadas en datos ajenos:** la separación entre consulta estructurada y recuperación documental mantiene alta resistencia al ruido (**96.7 %** en RGB) y precisión de recuperación del **100 % en Recall@5** incluso con 300 documentos distractores adicionales (donde la inspección manual de trazas confirmó **24/24** respuestas válidas). En FinanceBench superó ampliamente el flujo básico de referencia (**69.0 %** vs ~19 %).
* **Áreas de mejora identificadas con transparencia:**
  1. **Documentos protegidos y reportes extensos (3/10 rechazados, 6/7 con aviso de lectura):** los PDFs con protección/cifrado se rechazan por seguridad en la ingesta, y reportes financieros muy densos dispararon avisos preventivos de lectura parcial. Los fallos de precisión en FinanceBench se concentraron en tablas contables multi-página y desambiguación de periodos fiscales.
  2. **Abstención estricta en datos externos (85.0 % vs ≥ 95 %):** en RGB se observaron 3 falsos positivos sobre 20 trampas de abstención por inferencia excesiva ante ruido cercano.
  3. **Latencia y sobrecarga de catálogo a escala:** al pasar a 309 documentos, la recuperación pura subió de **791 ms** a **3668.23 ms** P50 (efecto directo del volumen). En la latencia punta a punta (**64990.42 ms** P50, **56463.0 tokens** medios), influyen tanto la enumeración completa del catálogo como el modo de ejecución por subproceso utilizado en esta batería (que ya promediaba **28734.2 ms** P50 en el corpus externo más pequeño).
