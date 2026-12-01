# Preparación de la fase hospitalaria sin acceso a pacientes (Fase 6)

> Ningún dato del HNERM se ha solicitado, extraído ni usado. Lo que sigue son **propuestas** e instrumentos que deben validar el tutor clínico, los comités de ética (USIL y CEI-HNERM) y el asesor. Las decisiones clínicas no las toma la auditoría.

## 1. Revisión de lo previsto en el informe (Cap. III, Tablas 5–7)

| Elemento | Situación | Observación |
|---|---|---|
| Inclusión y exclusión (Tabla 5) | Definidas | Se mantienen. La «regla de unidad» (una radiografía índice por paciente) es coherente con la unidad de análisis individual (O03) |
| Radiografía índice | Ventana de −30 a +7 días respecto de la primera muestra respiratoria | Es una definición operacional sin libro de respaldo (pendiente ya registrado). Se recomienda citar la fuente metodológica o declararla como decisión del protocolo |
| Estándar de referencia (Tabla 6) | Positivo: cultivo o prueba molecular positivos entre −7 y +30 días. Negativo: prueba molecular negativa y ausencia de confirmación o tratamiento en 60 días | Los 60 días de seguimiento **forman parte del estándar de referencia** de la clase negativa, no son un desenlace del modelo (O05) |
| Indeterminados | Se excluyen del análisis principal y se usan en los análisis de sensibilidad | Se conserva. Hay sesgo potencial de verificación parcial si los indeterminados difieren en su espectro (O19) |
| Tamaño de muestra (Tabla 7, ecuación 14) | Buderer: 71 positivos y 196 negativos | **Verificado**: se recalcularon todas las filas (precisión de ±0,07 en sensibilidad y de ±0,04 a ±0,07 en especificidad) |
| Potencia de HE1 (ecuación 15) | Hanley y McNeil, varianzas sumadas, α unilateral 0,05 | **Reproducible**: `calc_muestra_potencia.py` recalcula el JSON idéntico. La simulación independiente (DeLong, binormal) da potencias mayores (p. ej., 0,978 frente a 0,828 con AUCᵢ 0,95 y Δ 0,08), por lo que la cifra informada es **conservadora** y depende del supuesto de distribución (`evidencias/verificacion_potencia.json`) (O32) |
| Proporción real de positivos | Desconocida | Pendiente: requiere autorización. La factibilidad (523–1 023 revisados según el escenario) se juzgará con datos autorizados (O15) |
| Periodo retrospectivo | No definido | Pendiente de autorización y del tutor. No se inventan fechas (O16) |

## 2. Propuesta de reglas de adjudicación bacteriológica (O17, O18, M06). Sujeta al tutor clínico

| Situación | Propuesta | Justificación (a validar con la NTS N.° 200-MINSA/DGIESP-2023 y el tutor) |
|---|---|---|
| Cultivo positivo, prueba molecular negativa | Positivo | El cultivo confirma bacilos viables; la Tabla 6 ya acepta cualquiera de las dos pruebas positiva |
| Prueba molecular positiva, cultivo negativo, **sin** antecedente de TB tratada | Positivo | Coherente con la Tabla 6 |
| Prueba molecular positiva, cultivo negativo, **con** antecedente de TB tratada | Indeterminado (análisis de sensibilidad) | Las pruebas moleculares pueden detectar ADN de bacilos no viables después del tratamiento; lo decide el tutor |
| Resultado molecular «trazas» o no concluyente sin cultivo positivo | Indeterminado | Evita clasificar con evidencia débil |
| Baciloscopia positiva sin cultivo ni prueba molecular | Indeterminado (ya está en la Tabla 6) | Se conserva |
| Pruebas discordantes en muestras distintas dentro de la ventana | Positivo si alguna prueba de confirmación (cultivo o molecular sin antecedente) es positiva; si no, indeterminado | Regla explícita para evitar decisiones caso por caso |
| Antecedente de TB (secuelas radiográficas) sin enfermedad activa | Se mantiene según su referencia actual; se registra `antecedente_tb` y se analiza como subgrupo exploratorio | Las secuelas pueden aumentar los falsos positivos (TBX11K excluyó la TB latente u obsoleta del análisis principal: O14) |
| Tratamiento iniciado sin confirmación bacteriológica | Indeterminado (TB clínica) | Ya previsto en la Tabla 6 |

Análisis de sensibilidad previstos: (a) indeterminados como positivos; (b) indeterminados como negativos; (c) exclusión de los casos con antecedente de TB; (d) τ′. Todos son **secundarios y descriptivos**.

## 3. Subgrupos (O20)

Para cada subgrupo (sexo, grupo de edad, antecedente de TB, VIH, proyección PA/AP, ámbito de atención, fabricante del equipo) se informará:
- el número de positivos y negativos;
- la sensibilidad y la especificidad con IC de Wilson;
- el AUC con IC de DeLong solo si hay ≥ 10 positivos y ≥ 10 negativos. Si no, se escribe «no estimable» (también cuando el denominador es 0).

El carácter es **exploratorio**: sin contrastes ni corrección por multiplicidad, y sin interpretar diferencias como efectos. La función `wilson()` ya devuelve NaN con denominador 0, y `auc_delong()` marca el IC degenerado (pruebas en `tests/test_auditoria_estadistica.py`).

## 4. Piloto de 20 registros de la ficha G (O21)

- **Diseño:** dos extractores independientes y ciegos a la puntuación del modelo completan la ficha G para los mismos 20 registros. Se comparan, por variable dicotómica clave, `clase_referencia`, `antecedente_tb` y `vih`.
- **Salida:** tabla 2 × 2, acuerdo observado, kappa de Cohen con IC aproximado y bootstrap (semilla 2027) y casos no estimables (una sola categoría). La función preparada es `src/evaluacion/preparacion_futura.py::concordancia`, probada solo con datos sintéticos.
- **Limitaciones:** con n = 20 el IC del kappa es amplio y el kappa depende de la prevalencia. El piloto valida el instrumento, no estima el rendimiento.
- **No hay resultados del piloto ni validación de expertos**: ambos quedan pendientes.

## 5. Diferencias entre ámbitos (O13, O22, O07)

- TBX11K usa las etiquetas de sus autores, mientras que el HNERM usará un estándar bacteriológico con seguimiento. Además difieren la población, el espectro clínico, los equipos y la proporción de positivos.
- Una diferencia de rendimiento entre ámbitos se describirá como **asociada al ámbito de evaluación**, sin atribuirla a una causa única.
- Los resultados de una sola institución se limitan a la población estudiada y no generalizan a todo el Perú.

## 6. Requisitos éticos (D07)

| Fase | Datos | Requisito |
|---|---|---|
| Desarrollo y prueba interna | Públicos y anonimizados (TBX11K), con uso académico no comercial | Respetar la licencia y citar. No hay seres humanos identificables, así que el avance antes de las aprobaciones hospitalarias es coherente con el protocolo. Conviene confirmar con el comité de la USIL si exige una exoneración formal para la fase pública (pendiente de verificación por los tesistas) |
| Fase hospitalaria (OE3/OE4) | Historias clínicas y DICOM del HNERM | Aprobación del comité de ética de la USIL y del CEI-HNERM, autorización institucional, coinvestigador o tutor del hospital, desidentificación (`desidentificacion.py`, probado con `pydicom.data`), custodia y acuerdo de confidencialidad. **Todo está pendiente** |

## 7. Contingencia (D10)

`manifiestos/D10_imagenes_expuestas_en_demostraciones.csv` identifica **16** radiografías de Shenzhen y Montgomery usadas en demostraciones (12 en la web y 8 en el prototipo local; 4 se repiten). El encargo mencionaba 12, que son las de la web.

En ellas se observaron puntuaciones de referencia: el informe (informe#922) describe incluso clasificaciones. Por eso su independencia como datos de evaluación está comprometida.

**Propuesta EN-03, pendiente de aprobación y previa a cualquier ejecución:** excluir esas 16 de cualquier evaluación de contingencia con Shenzhen y Montgomery, por exposición previa y **no** por su resultado. Las 4 imágenes de DA/DB del prototipo local se registran por el mismo motivo si DA/DB llegara a usarse.

No se activa la contingencia ni se ejecuta ninguna evaluación externa.
