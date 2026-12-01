# 12. Dictamen pre-OE2

Fecha: 01/12/2026. Alcance: Prompt 1 (auditoría, corrección y perfeccionamiento). **En esta sesión no se ejecutó OE2.** No se generaron predicciones sobre la prueba interna ni sobre las 36 latentes, no se reentrenó ningún modelo y no se usaron datos hospitalarios.

> Este dictamen lo emite un agente de IA y **no equivale a una aprobación académica**. Los investigadores y el asesor deben verificar las evidencias originales.

## DICTAMEN: **PREPARADO TÉCNICAMENTE, PENDIENTE DE H3 O AUTORIZACIÓN**

## Controles de aceptación

| Control | Criterio | Resultado | Evidencia |
|---|---|---|---|
| Datos | Recuentos, etiquetas y manifiestos conciliados | **Cumple**: 8 400 → 8 260 → 8 070; 5 056/396, 1 265/100 y 1 749/164; 36 latentes; manifiesto y partición verificados | `05`, `datos_conciliacion.json` |
| Duplicados | Procedimiento suficiente; desviación y riesgo residual resueltos o documentados | **Documentado, no resuelto**: DEV-01 (sin revisión humana individual) y 1 304 candidatos entre conjuntos sin adjudicar (859 con la prueba interna) | `05` §3, `adjudicacion_duplicados_pendiente.csv` |
| Independencia | Sin uso de predicciones reservadas para optimizar | **Cumple**: no existen predicciones reservadas; acceso bloqueado por código; la prueba interna solo se auditó | `05` §4, pruebas |
| OE1 | Registros, selección y evidencia verificados | **Cumple**: 27/27 reconstruidas (2 diferencias de AUC por redondeo, sin efecto); selección reproducida con ambas interpretaciones | `06` |
| Umbrales | Valores exactos y regla comprobados | **Cumple con salvedad**: τ = 0,898767 y τ′ = 0,051942 exactos; regla verificada. La comparación depende del modo numérico y del redondeo (EN-01) | `06` §3 |
| Congelamiento | Integridad y procedencia verificadas | **Cumple**: 12/12 hashes; código de inferencia sin cambios; push del 22/11/2026 a las 19:46 UTC registrado por GitHub | `07` |
| Código | Pruebas críticas aprobadas con datos permitidos | **Cumple**: 109/109 y 15/15 en la web; casos degenerados marcados | `08` |
| Estadística | Métodos comprobados con casos permitidos | **Cumple**: Wilson, DeLong, Holm, AP/AUC-PR, bootstrap y calibración; potencia reproducible (conservadora) | `08`, `verificacion_potencia.json` |
| Protocolo | Desviaciones críticas resueltas y enmiendas autorizadas si procede | **Pendiente**: DEV-01 a DEV-08 documentadas; EN-01 a EN-08 sin aprobar | `04` |
| Documentos | Versiones corregidas; plan prospectivo e informe de ejecución | **Cumple, pendiente de revisión**: copias con control de cambios (informe: 141 reemplazos y 38 notas; plan: 12 reemplazos formales y 11 notas) | `10` |
| H3 | Constancia real y fechada | **No existe** | `plantillas/H3_*` |
| Ética | Requisitos de la fase pública verificados | **Parcial**: datos públicos anonimizados con licencia académica; falta confirmar si la USIL exige exoneración formal | `Preparacion_hospitalaria.md` §6 |

## Bloqueos y condiciones para pasar al Prompt 2

| N.° | Condición | Tipo | Responsable | Acción |
|---|---|---|---|---|
| 1 | **H3**: constancia fechada de que el asesor recibió el registro de congelamiento antes de cualquier evaluación de la prueba interna | **Bloqueante** | Tesistas (envío) y asesor (respuesta) | Enviar `plantillas/H3_expediente_y_borrador_de_comunicacion.md` y archivar la respuesta |
| 2 | **EN-01**: modo AMP y redondeo de la puntuación a 6 decimales antes de compararla con τ y τ′; registrar como incidencia las puntuaciones no finitas | **Bloqueante** (sin ella, el resultado de casos límite depende de una elección posterior) | Asesor y tesistas | Aprobar en el acta junto con H3 |
| 3 | **EN-08 / DEV-01**: decidir si se adjudican los 158 pares priorizados antes de OE2 | **Recomendado** (riesgo alto, no comprobado) | Tesistas y asesor (revisores humanos) | Formulario `adjudicacion_duplicados_pendiente.csv`. Si se confirmaran pares entre el entrenamiento y la prueba interna, aplicar la sección 5.3 (detener y decidir) |
| 4 | **EN-06** (O33, O34): tratamiento predefinido de la varianza nula y de la separación | Recomendado | Asesor | Aprobar en el acta |
| 5 | Ética de la fase pública: confirmar con la USIL si se requiere exoneración | Recomendado | Tesistas | Consulta escrita |
| 6 | Aceptar o rechazar los cambios de las copias DOCX y resolver los [PENDIENTE] (fechas de las declaraciones, carta del CEI, coinvestigador, título aprobado, N20) | No bloquea OE2 | Tesistas | Revisión en Word |

Los asuntos exclusivamente hospitalarios no impiden OE2: autorizaciones, periodo, tutor, reglas de adjudicación bacteriológica, piloto, EN-03, EN-05 y factibilidad. Tampoco lo impiden las mejoras diferidas (guías completas, M04, M14).

## Resumen de hallazgos (97 filas: 77 ID y 20 nuevos)

| Estado | Los 77 ID | Total |
|---|---:|---:|
| Corregido y verificado | 43 | 49 |
| Documentado y justificado | 11 | 16 |
| Previamente resuelto | 7 | 7 |
| Pendiente de aprobación | 7 | 11 |
| Pendiente de evidencia | 3 | 4 |
| Mejora diferida | 4 | 6 |
| Limitación inherente | 1 | 2 |
| No verificable | 1 | 2 |

**Hallazgos de mayor peso:**
- Precisión de la comparación con τ (N04, EN-01).
- Revisión de duplicados no humana y riesgo residual (D01, O09).
- H3 ausente.
- Exposición de 16 radiografías de contingencia (D10).
- Desembolso mal clasificado (E01, corregido).
- Afirmaciones de congelamiento y acceso «antes de cualquier evaluación» (E05, O11, corregidas).
- Notas de fuente eliminadas (N02, restituidas).
- Fragilidad del modelo ante perturbaciones fuera de distribución y posible asociación procedencia–clase en TBX11K (N06, A-05): **no** invalidan OE2, pero deben constar en las limitaciones.

**Requieren participación humana y no se simularon:**
- constancia H3;
- aprobación de enmiendas;
- adjudicación visual de duplicados;
- fechas y firmas de las declaraciones;
- título aprobado;
- tutor clínico y comités;
- piloto y validación de instrumentos por expertos;
- medición del tráfico de red en el navegador.

**DETENIDO AQUÍ. No se ejecuta el Prompt 2.**

Commit de la auditoría: `fec2595` (01/12/2026, 14:16 −05:00), enviado a `origin/main`. Los SHA-256 de `manifiestos/manifiesto_final_sha256.csv` corresponden a la copia de trabajo en Windows: Git normaliza a LF algunos archivos de texto, por lo que un clon puede dar otro hash en esos `.md`, `.csv`, `.json` y `.log`. Los binarios (DOCX, PDF, PNG, pesos) no cambian.

---

## Adenda del 01/12/2026: decisiones de los investigadores

Después de revisar este dictamen, los tesistas comunicaron que H3 está aprobado, que EN-01 y EN-06 están aprobadas, que los duplicados se revisaron por personas, que existe exoneración ética para la fase pública y que el asesor autoriza OE2 (detalle en `13_Decisiones_01-12-2026.md`). La verificación de EN-01 dio **0 diferencias** frente al registro, así que no supone ningún cambio de procedimiento.

**Dictamen actualizado: APTO PARA OE2**, con una condición: archivar `registros/constancia_H3.pdf` (plan v1.4, paso 3.3). El control de preejecución automático no permite la inferencia sin ese archivo.
