# Formato de acta o registro de decisiones con el asesor (M07)

> Plantilla en blanco. **No se completa sin una reunión o comunicación real.** Un registro por decisión. Las decisiones aprobadas se copian a `04_Registro_de_desviaciones.md` con su evidencia.

| Campo | Contenido |
|---|---|
| N.° de acta o registro | [PENDIENTE] |
| Fecha y hora | [PENDIENTE] |
| Modalidad (presencial, virtual, correo) | [PENDIENTE] |
| Asistentes | [PENDIENTE] |
| Tema (marcar uno) | ☐ Desviación ☐ Interpretación de la regla de selección ☐ Congelamiento/H3 ☐ Enmienda al protocolo ☐ Alcance de Grad-CAM ☐ Preparación de OE2 ☐ Duplicados ☐ Contingencia (D10) ☐ Otro |
| ID relacionados (matriz) | [PENDIENTE] |
| Antecedente y evidencia presentada (rutas y SHA-256) | [PENDIENTE] |
| Opciones consideradas | [PENDIENTE] |
| Decisión adoptada | [PENDIENTE] |
| Justificación | [PENDIENTE] |
| Impacto en objetivos, hipótesis, cronograma | [PENDIENTE] |
| ¿Se modifica algún artefacto congelado? (si es sí: nueva versión, se conserva la original) | ☐ No ☐ Sí → [detalle] |
| Responsable y plazo | [PENDIENTE] |
| Firma o confirmación del asesor (enlace al correo o firma) | [PENDIENTE] |

## Decisiones pendientes ya identificadas (para el orden del día)

| N.° | Decisión | ID | ¿Condiciona OE2? |
|---|---|---|---|
| 1 | Confirmación de H3 (recepción del registro de congelamiento) | H3, O42 | **Sí** |
| 2 | EN-01: modo AMP y redondeo de la puntuación a 6 decimales antes de compararla con τ y τ′ | O29, NUEVO-04 | **Sí** |
| 3 | DEV-01: adjudicar o no los 158 pares priorizados de duplicados antes de OE2 | D01, O09 | Recomendado |
| 4 | EN-02: alcance de Grad-CAM (desarrollo ilustrativo; sistemático en OE4) | D02 | No |
| 5 | Interpretación del criterio 3 de selección (no cambia el modelo) | O26 | No |
| 6 | EN-03: excluir de la contingencia las 16 radiografías Shenzhen/Montgomery usadas en demostraciones | D10 | No (solo contingencia) |
| 7 | Reglas de adjudicación bacteriológica y del antecedente de TB (propuesta) | O17, O18, M06 | No (fase hospitalaria) |
| 8 | Aprobación del registro de desviaciones y de la matriz de trazabilidad | M01, M02 | No |

---

## Registro N.° 1 (transcrito de lo que comunicaron los tesistas)

| Campo | Contenido |
|---|---|
| N.° de acta o registro | 1 |
| Fecha | 01/12/2026 |
| Modalidad | Lo comunicaron los tesistas en la sesión de trabajo. Los tesistas añaden la constancia o el correo del asesor |
| Asistentes | Tesistas y asesor (Mg. Juan Orlando Salazar Campos), según los tesistas |
| Tema | ☒ Congelamiento/H3 ☒ Preparación de OE2 ☒ Duplicados ☒ Enmienda al protocolo (EN-01, EN-06) ☒ Otro: cambios de código de la auditoría |
| ID relacionados | H3, O29, N04 (EN-01), O33, O34 (EN-06), D01, O09 (DEV-01), D07 |
| Antecedente y evidencia | `12_Dictamen_pre_OE2.md`, `13_Decisiones_01-12-2026.md`, `evidencias/verificacion_en01.json` |
| Decisión adoptada | 1) **H3 aprobado**: el asesor recibió la constancia formal. 2) **EN-01** aprobada: puntuación = predecir(AMP) + 6 decimales, regla ≥; verificada con 0 diferencias. 3) **EN-06**: tratamiento predefinido de los casos degenerados (`configs/evaluacion.yaml`). 4) **Duplicados**: verificados por revisión humana, según los tesistas. 5) **Ética de la fase pública**: hay exoneración. 6) **Cambios de código de la auditoría** que quedan registrados: `src/evaluacion/delong.py` (marca `degenerado`; `delong_pareada` → `estimable`), `src/evaluacion/contrastes.py` (guarda ante varianza nula en HE1), `src/evaluacion/calibracion.py` (`convergio`, `separacion`, `avisos`) y el módulo nuevo `src/evaluacion/preparacion_futura.py`. No cambian ni métodos ni estimaciones ni artefactos congelados. 7) Autorización para ejecutar OE2 |
| ¿Se modifica algún artefacto congelado? | ☒ No |
| Responsable y plazo | Tesistas: archivar `registros/constancia_H3.pdf` y el documento de exoneración |
| Firma o confirmación del asesor | [PENDIENTE: adjuntar constancia o correo] |
