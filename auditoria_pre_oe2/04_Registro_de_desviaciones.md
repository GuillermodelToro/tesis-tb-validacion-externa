# 04. Registro de desviaciones y propuestas de enmienda (M02, M03)

Fecha: 01/12/2026. **Nada de lo que sigue está aprobado.** El estado se actualiza solo con una evidencia real: un acta o un correo del asesor (`plantillas/Acta_registro_de_decisiones_asesor.md`).

## 1. Procedencia del protocolo histórico (M03, O42)

| Documento | Fecha y evidencia | Contenido preespecificado |
|---|---|---|
| `docs/PLAN_DESARROLLO_HERMES_v1.2.md` | Commit `9ad101f`. La API de GitHub registra la creación de la rama el **03/11/2026 a las 06:20 UTC**, antes de cualquier dato procesado | Partición, duplicados (pHash con Hamming ≤ 5 y confirmación visual), protocolo de entrenamiento, regla de selección, regla de τ y τ′, congelamiento y H3 |
| Informe original anterior al desarrollo (`Informe_de_Tesis_TB_HNERM (1).docx`, 31/10/2026 según el auditor del plan) | Archivo de los tesistas | Las mismas reglas de selección y de τ |
| Plan actual (`PLAN DE TRABAJO HNERMSSS.docx`) | Metadatos: **creado el 29/11/2026** (autor del archivo: «Juan Orlando Salazar Campos», heredado de la plantilla), sin fecha ni versión internas | Reconstrucción en el formato USIL **posterior** al desarrollo. Sus reglas coinciden literalmente con las preespecificadas, pero el archivo no prueba su antigüedad |

**Declaración:** la preespecificación se acredita con el plan de desarrollo v1.2, publicado en GitHub el 03/11/2026, y con el informe original. El .docx del plan no acredita fecha por sí mismo, y no se inventa ninguna fecha ni aprobación.

Los originales se conservan, con SHA-256, en `00_respaldos/`.

## 2. Desviaciones de la ejecución respecto del protocolo

| ID | Desviación | Previsto | Ejecutado | Evidencia | Impacto | Estado |
|---|---|---|---|---|---|---|
| DEV-01 (D01, O09) | Confirmación de duplicados | Confirmación visual de cada candidato | 126 confirmados por SHA-256 y 29 por SSIM ≥ 0,99; pre-revisión visual asistida de 100 pares, con 38 confirmados por la regla D-H10 y 62 descartados sin validación humana individual; 2 585 descartados por regla | `05_Auditoria_de_datos.md`, manifiesto por par | Riesgo residual de pares entre conjuntos sin detectar (1 304 candidatos no confirmados) | Documentada. Los tesistas declaran (01/12/2026) que todos los candidatos se revisaron por personas |
| DEV-02 (D03, D04) | Recursos | Una PC | PC y laptop propias; presupuesto actualizado | Anexo B | Costo económico +S/ 193,24; desembolso sin cambio | Documentada en el informe |
| DEV-03 (D05, O38) | Prototipo web | Solo prototipo local | Se añade una versión web pública con el modelo cifrado (D-H12) | Repositorio web; `modelo_web.json` | Ampliación tecnológica; no interviene en los resultados | Documentada |
| DEV-04 (D06) | Criterio de paridad | < 1e-4 entre el prototipo y el módulo de evaluación | ONNX frente a PyTorch FP32: ≤ 3,3e-5 en 8 imágenes y ≤ 2,5e-4 en 1 265 (7 > 1e-4; 0 cambios de clase). Navegador frente a PyTorch ≤ 5e-4. Gradio (FP32) frente al módulo (AMP) ≤ 0,031 | `06` §5 | Los prototipos no cumplen el criterio original frente al módulo AMP; no producen resultados | Documentada; tolerancia web como ampliación, **pendiente de aprobación** |
| DEV-05 (D09) | Cronograma | Fases según el Gantt del plan | F2–F3 y parte de F4 adelantadas (3–22/11/2026); F1 (protocolo ético) no presentada | Git y API de GitHub | Ninguno sobre la validez; sí sobre la secuencia ética (D07) | Documentada |
| DEV-06 (D07) | Secuencia ética | Procedimiento numerado con las aprobaciones como paso 1; el plan permite avanzar con datos públicos | Desarrollo con datos públicos antes de iniciar los trámites | Tabla 26 | Coherente con datos públicos anonimizados; falta confirmar si la USIL exige exoneración | Documentada; según los tesistas, existe exoneración ética (01/12/2026) |
| DEV-07 (N18) | Empate de Youden | No especificado en el plan v1.4 | Código: ante empate, el mayor umbral (`umbrales.py`, commit `be7a692` del 22/11, anterior al cálculo) | Git | Precisión técnica fijada antes de ver los datos; no cambia τ′ (no hubo empate) | Documentada |
| DEV-08 (D10) | Exposición de datos de contingencia | Contingencia con Shenzhen/Montgomery sin uso previo | 16 radiografías usadas en demostraciones, con puntuaciones vistas | Manifiesto D10 | Compromete su independencia si no se excluyen | **EN-03 pendiente** |
| DEV-09 (H3) | Constancia H3 | El plan v1.4 (paso 3.3) pide archivar `registros/constancia_H3.pdf` antes de evaluar la prueba interna | Los tesistas declaran que el asesor recibió y aprobó el registro y pidió continuar; la constancia firmada se entregará después. Se evalúa con `registros/H3_declaracion_provisional.json`, publicado en GitHub antes de la evaluación | Declaración provisional (hora de push en GitHub) | La anterioridad de H3 depende de la declaración hasta que llegue la constancia. Si la constancia tiene fecha posterior al inicio de la evaluación, se registrará como desviación sin repetir la evaluación | **Abierta: falta la constancia** |

## 3. Propuestas de enmienda (requieren aprobación antes de ejecutarse)

| ID | Propuesta | Motivo | ¿Antes de OE2? | Estado |
|---|---|---|---|---|
| **EN-01** | La inferencia oficial (OE2/OE3) usará el mismo modo numérico que generó τ: `predecir()` con autocast FP16 en GPU. La puntuación se **redondeará a 6 decimales antes de compararla** con τ = 0,898767 y τ′ = 0,051942, y se conservará también sin redondear. Las puntuaciones no finitas (NaN) se registrarán como incidencia, sin excluir el caso en silencio | Con precisión completa, `tb0166` (0,8987666) y `tb1043` (0,0519416) caen bajo sus umbrales; FP32 frente a AMP difiere hasta 0,031 | **Sí** | **Aprobada el 01/12/2026 y verificada**: es el procedimiento congelado, con 0 diferencias en 1 265 × 3 modelos. No es una desviación |
| **EN-02** (D02) | Grad-CAM: los mapas de desarrollo son solo ilustrativos; el análisis sistemático queda en OE4 (hospital). No se generarán mapas de la prueba interna salvo registro previo | Coherencia con el plan | No | **Ampliada el 01/12/2026 con autorización expresa de los tesistas:** Grad-CAM exploratorio sobre la prueba interna (paso 4.3) después de la evaluación única; el análisis sistemático sigue en OE4 (`oe2/16_GradCAM_prueba_interna.md`) |
| **EN-03** (D10) | Excluir de cualquier evaluación de contingencia las 16 radiografías de Shenzhen/Montgomery (y las 4 de DA/DB) usadas en demostraciones, por exposición previa y no por su resultado | Independencia | No | Pendiente |
| **EN-04** (O02) | Ajustar PE1 para que incluya la selección del umbral: «¿qué arquitectura… y con qué umbral de operación…?» | Correspondencia PE1/OE1 | No | Pendiente |
| **EN-05** (O17, O18, M06) | Reglas de adjudicación bacteriológica y del antecedente de TB (`documentos/Preparacion_hospitalaria.md` §2) | Categorías solapadas en la Tabla 6 | No (fase hospitalaria) | Pendiente; decide el tutor clínico |
| **EN-06** (O19–O21, O33, O34) | Completar el plan de análisis con: análisis de sensibilidad por indeterminados (ambos sentidos); denominadores y «no estimable» en subgrupos; piloto con tabla de concordancia, acuerdo observado y kappa con IC; tratamiento de la varianza DeLong nula, de los IC degenerados y de la separación en la calibración (informar como no estimable, sin cambiar de método) | Casos límite no previstos | Recomendado antes de OE2 para O33/O34 | **O33/O34 aprobados el 01/12/2026** (`configs/evaluacion.yaml`); el resto, pendiente |
| **EN-07** (plan, formal) | Correcciones de redacción del plan que tocan su contenido: «antes de cualquier evaluación» → «antes de evaluar la prueba interna»; sustituir «abrir» por «evaluar»; lenguaje causal → «diferencia asociada al ámbito»; restituir «Hamming ≤ 5» (N15); título uniforme (D08) | Precisión; coherencia con el informe | No | Pendiente; detalle en `documentos/Propuestas_de_enmienda_plan.csv` |
| **EN-08** (O09, DEV-01) | Adjudicación humana (dos revisores, ciegos a predicciones) de los 158 pares priorizados antes de OE2; si se confirmaran pares entre el entrenamiento y la prueba interna, detener y decidir sobre la partición | Riesgo residual | **Recomendado** | **Resuelto el 01/12/2026 por declaración de los tesistas** (revisión humana de todos los candidatos; sin registro individual por par) |

## 4. Decisiones previas que se mantienen (D-H1 a D-H12)

Están registradas en `docs/PLAN_DESARROLLO_HERMES_v1.4.md` y `docs/ESTADO.md`. No se modifican. Las que afectan a la validez son:
- D-H4 v1.4, D-H9 y D-H10 (duplicados: DEV-01);
- D-H8 (duplicados dentro de la prueba interna: 15 eliminadas de la validación oficial);
- D-H11 (congelar sin cambiar la regla);
- D-H12 (modelo cifrado público).
