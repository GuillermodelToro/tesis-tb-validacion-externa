# 05. Auditoría de datos: TBX11K, duplicados e independencia (Fase 1)

Fecha: 01/12/2026. Alcance: lectura de registros versionados y verificaciones existentes. **No se generaron predicciones** sobre la prueba interna (1 749) ni sobre las 36 latentes reservadas. Durante esta auditoría no se abrió ninguna imagen de esos conjuntos.

Scripts y evidencias:
- `auditoria_pre_oe2/scripts/conciliar_datos.py` → `evidencias/datos_conciliacion.json`, `manifiestos/duplicados_manifiesto_por_par.csv` (2 840 pares) y `manifiestos/duplicados_grupos.csv` (178 grupos).
- Verificaciones del repositorio, en `evidencias/verificaciones_existentes.log`:
  - `verificar_descarga`: 13 101 archivos, SHA-256 del manifiesto `b4be7e5d…`. **OK**.
  - `auditoria --check`: 8 400 imágenes, 0 corruptas, 0 fuera de 512 × 512. **OK**.
  - `particion --verificar`: SHA-256 `6adf0ffd…`. **OK**.
  - `congelar --verificar`. **OK**.

## 1. Conciliación de las 8 400 imágenes con etiqueta pública

| Paso | n | Fuente |
|---|---:|---|
| Imágenes con etiqueta pública: entrenamiento oficial 6 600 + validación oficial 1 800 | 8 400 | `ficha_auditoria_tbx11k.csv` |
| − TB latente del entrenamiento oficial (excluida) | 103 | ídem |
| − TB latente de la validación oficial (reservada como `latente_interna`) | 36 | ídem |
| − TB sin anotación (`tb1199`, D-H5) | 1 | ídem |
| **Elegibles** (660 positivas) | **8 260** | |
| − Duplicados eliminados (176 `enferma_sin_tb` + 14 `sana`; 175 del entrenamiento oficial, 15 de la validación oficial) | 190 | `duplicados_resumen.json` |
| **Análisis principal** (660 positivas, 7 410 negativas) | **8 070** | `particion.csv` |

Mapeo binario verificado:
- `activa` y `activa_y_latente` → 1.
- `sana` y `enferma_sin_tb` → 0.
- `latente` y `tb_sin_anotacion` → excluidas del análisis principal.

Los identificadores son únicos (8 400). Las imágenes son PNG RGB de 512 × 512 sin anotaciones superpuestas: las cajas están en XML aparte.

Respecto de la Tabla 3 (Liu et al., 2024), solo difiere la categoría latente del entrenamiento (103 frente a 104). La diferencia se explica por `tb1199`, que figura en la carpeta TB sin cajas. Está aprobada como D-H5 y no cambia los elegibles (6 496 / 496).

## 2. Partición congelada (H2)

| Conjunto | Positivas | Negativas | Total | Proporción + | Coincide con el prompt |
|---|---:|---:|---:|---:|---|
| Entrenamiento | 396 | 4 660 | 5 056 | 0,0783 | sí |
| Validación de desarrollo | 100 | 1 165 | 1 265 | 0,0791 | sí |
| Prueba interna | 164 | 1 585 | 1 749 | 0,0938 | sí |
| **Total principal** | **660** | **7 410** | **8 070** | | sí |
| Latente interna (análisis separado) | — | — | 36 | — | sí |

Comprobaciones, todas verdaderas:
- Los identificadores de `particion.csv` son únicos y todas las imágenes incluidas tienen un conjunto asignado.
- Ninguna excluida tiene conjunto, salvo `latente_interna`.
- La prueba interna procede solo de la validación oficial, y el desarrollo solo del entrenamiento oficial.
- La columna `particion_estudio` de la ficha E coincide con `particion.csv`.
- Estratificación: la diferencia de proporción de positivas entre entrenamiento y validación de desarrollo es 0,0008, frente a una tolerancia de 0,01. Semilla 2026.
- SHA-256 coincidente en tres fuentes (archivo, `hashes.txt` y registro de congelamiento).

## 3. Duplicados: procedimiento ejecutado frente al previsto (D01, O09, O10)

**Previsto en el plan:** candidatos por pHash con confirmación visual de cada candidato.

**Ejecutado (D-H4 v1.4, D-H9 y D-H10):**

| Estado de revisión | Pares | Confirmados | SSIM alineada (mín.–máx.) |
|---|---:|---:|---|
| Confirmado automáticamente: SHA-256 idéntico | 126 | 126 | 0,997–1,000 |
| Confirmado automáticamente: SSIM ≥ 0,99 | 29 | 29 | — |
| Pre-revisión visual asistida + regla D-H10 («dudoso» → «sí») | 38 | 38 | 0,632–0,821 |
| Pre-revisión visual asistida: «no» | 62 | 0 | 0,632–0,695 |
| Descartado por regla, sin revisión visual (fuera de los 100 pares revisados) | 2 585 | 0 | 0,151–0,631 |
| **Total** | **2 840** | **193** | |

Los 193 pares confirmados forman 178 grupos. Se eliminaron 190 imágenes y **todas son negativas**: ningún par confirmado incluye una positiva, aunque 254 candidatos sí la incluían.

Ningún grupo conserva más de una imagen incluida, así que **no quedan duplicados confirmados entre conjuntos**.

**Desviación documentada (DEV-01):**
- No consta una revisión visual humana individual de cada candidato.
- Los 100 pares con mayor SSIM, después de los automáticos, recibieron una pre-revisión visual asistida.
- Los 38 «sí» y «dudoso» se confirmaron mediante una regla adoptada por los tesistas (D-H10).
- Los 62 «no» se descartaron sin validación humana individual documentada.
- Los 2 585 restantes se descartaron por regla.

**Riesgo residual (O09):**
- 1 304 candidatos no confirmados tienen sus dos imágenes en conjuntos de estudio distintos:
  - 689 entre entrenamiento y prueba interna;
  - 445 entre entrenamiento y validación de desarrollo;
  - 170 entre validación de desarrollo y prueba interna.
- 859 involucran la prueba interna y 120 incluyen una positiva.
- 86 tienen distancia de Hamming ≤ 2.
- Su SSIM máxima es 0,695. En la franja revisada (0,63–0,82), la regla confirmó 38 de 100 pares, por lo que **no puede descartarse** que existan pares del mismo paciente por debajo del límite revisado.
- TBX11K no publica identificadores de paciente: **la independencia por paciente no es verificable (O08)**.

**Lo que acredita H2:** la ausencia de duplicados *confirmados bajo el procedimiento aplicado*. No acredita la ausencia absoluta de duplicados ni la independencia por paciente.

**Acción propuesta (requiere decisión de los tesistas y del asesor):** adjudicación humana de una muestra priorizada antes de OE2, con el formulario `plantillas/adjudicacion_duplicados_pendiente.csv`:
- los candidatos entre conjuntos con distancia de Hamming ≤ 2;
- los de SSIM ≥ 0,60 que involucran la prueba interna.

Los mosaicos ya existen en `registros/duplicados_mosaicos/`. Revisarlos es un control de calidad previsto en el paso 1.4: no implica predicciones.

Si se confirmaran pares entre entrenamiento y prueba interna, se aplica la sección 5.3 del encargo: detener lo dependiente, cuantificar y decidir sobre una nueva partición. **No se ejecuta automáticamente.**

**O10 (190 duplicados negativos):**
- La concentración en negativos (14 `sana` y 176 `enferma_sin_tb`) sugiere que el origen y la curación difieren entre clases.
- Las estadísticas de imagen del desarrollo apuntan en el mismo sentido: AUC univariado de 0,747 para la desviación estándar de intensidad, 0,727 para la fracción de píxeles saturados y 0,691 para el tamaño del archivo (`evidencias/oe1_auditoria.json`).
- Es un **riesgo de asociación procedencia–clase (atajo)**: no está comprobado y no se puede resolver con TBX11K. Se registra en la matriz de amenazas (A-05).

## 4. Acceso previo a conjuntos reservados (O11)

| Tipo de acceso | Prueba interna (1 749) | Latentes (36) | Evidencia |
|---|---|---|---|
| Recuento, mapeo y etiquetas | sí (pasos 1.2–1.3) | sí | ficha E |
| Decodificación, dimensiones y SHA-256 | sí (1.1, 1.3) | sí | manifiesto |
| pHash y SSIM (duplicados; D-H8 dentro de la prueba interna) | sí (1.4) | sí | candidatos |
| Inferencia, puntuaciones o métricas | **no** | **no** | no hay archivos de predicción; `cargar_muestras` bloquea ambos conjuntos (`PruebaInternaBloqueada`); `test_ningun_codigo_ni_prueba_abre_conjuntos_reservados` |
| Uso para selección u optimización | **no** | **no** | selección y umbrales solo con `pred_validacion.csv` (1 265) |

Formulación correcta: «la prueba interna se auditó (recuentos, integridad y duplicados), pero no se usó para predecir ni para seleccionar u optimizar». Es incorrecto decir que «nunca se abrió».

## 5. Bloqueos de la Fase 1

No hay **bloqueo crítico confirmado**: no se encontraron duplicados confirmados entre conjuntos, etiquetas erróneas comprobadas, contaminación material ni pérdida de trazabilidad.

Sí queda un **riesgo no comprobado de prioridad alta** (residual del pHash y dependencia de pacientes). Se recomienda adjudicarlo antes de OE2; la decisión es de los investigadores y del asesor.
