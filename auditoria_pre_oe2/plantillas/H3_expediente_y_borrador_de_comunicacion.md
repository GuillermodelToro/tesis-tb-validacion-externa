# Expediente H3: comunicación del registro de congelamiento al asesor (BORRADOR)

> Plantilla preparada en la auditoría pre-OE2. **No es una constancia.** H3 se acredita solo cuando el asesor recibe este expediente *antes* de cualquier evaluación predictiva de la prueba interna y queda evidencia fechada: correo enviado con su respuesta, o acta firmada. No se inventan reuniones, firmas ni fechas.

## 1. Contenido que se adjunta

| N.° | Documento | Ruta en el repositorio | SHA-256 (verificado el 01/12/2026) |
|---|---|---|---|
| 1 | Registro de congelamiento | `registros/registro_congelamiento.json` | ver `auditoria_pre_oe2/manifiestos/manifiesto_final_sha256.csv` |
| 2 | Traza de la selección | `registros/seleccion.json` | ídem |
| 3 | Umbrales τ y τ′ | `registros/umbrales.json` | ídem |
| 4 | Ficha de las 27 ejecuciones | `registros/ficha_entrenamiento.csv` | ídem |
| 5 | Verificación del congelamiento | `auditoria_pre_oe2/07_Verificacion_congelamiento.json` | ídem |
| 6 | Dictamen de la auditoría pre-OE2 | `auditoria_pre_oe2/12_Dictamen_pre_OE2.md` | ídem |

Modelo principal: `efficientnet_b0_1e-04_1`, con SHA-256 de los pesos `d5889e46…1b481e`. Umbrales exactos: τ = 0,898767 y τ′ = 0,051942.

Evidencia de la fecha del congelamiento: push del commit `6ff61d7` recibido por GitHub el 22/11/2026 a las 19:46:13 UTC (14:46 en Lima). Fuente: API de actividad de GitHub, en `auditoria_pre_oe2/evidencias/github_actividad_pushes.json`.

## 2. Decisiones que el asesor debe conocer o aprobar antes de abrir la prueba interna

1. **EN-01:** modo de inferencia (AMP FP16, igual que en la obtención de τ) y redondeo de la puntuación a 6 decimales antes de compararla con τ y τ′.
2. **DEV-01:** la confirmación de duplicados no fue visual y humana para cada candidato. Se decide si se adjudica la muestra priorizada (`plantillas/adjudicacion_duplicados_pendiente.csv`) antes de OE2.
3. **D-H11:** el efecto techo, el desempate por parámetros y la posición de τ, que excluye 10 de 100 positivos en desarrollo.
4. **EN-02 (D02):** alcance de Grad-CAM. Los mapas de desarrollo son ilustrativos y el análisis sistemático queda en el OE4 hospitalario. No se generan mapas de la prueba interna.
5. **Umbral τ′ en la prueba interna:** se informa como análisis secundario, según la Tabla 7 y la Tabla 8 del informe.

## 3. Borrador de correo (lo envían los tesistas desde su cuenta)

> **Asunto:** Tesis TB-HNERM: registro de congelamiento del modelo (hito H3), antes de evaluar la prueba interna
>
> Estimado Mg. Juan Orlando Salazar Campos:
>
> Le hacemos llegar el registro de congelamiento del modelo seleccionado, con sus anexos y la verificación de integridad. El modelo se congeló el 22/11/2026 y todavía no se ha evaluado en la prueba interna de TBX11K.
>
> Le pedimos que confirme la recepción por este medio y que nos indique si aprueba las decisiones de la sección 2 del expediente, en particular EN-01 (modo de inferencia y redondeo de la puntuación) y el tratamiento de los duplicados no adjudicados. La evaluación de la prueba interna (OE2) solo empezará después de su confirmación.
>
> Atentamente,
> William Jheampiere Pinedo Millones y Jair Florentino Saavedra García

## 4. Constancia (la completan los tesistas; NO la completa la auditoría)

| Campo | Valor |
|---|---|
| Fecha y hora de envío | [PENDIENTE] |
| Medio (correo, acta) | [PENDIENTE] |
| Fecha y hora de la respuesta del asesor | [PENDIENTE] |
| Decisiones aprobadas, observadas o rechazadas | [PENDIENTE] |
| Ruta de la evidencia archivada (PDF del correo o acta) | [PENDIENTE] |
