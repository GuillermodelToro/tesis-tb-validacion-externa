# 06. Auditoría de OE1: 27 ejecuciones, selección, umbrales y análisis exploratorio de desarrollo (Fases 2 y 3)

Fecha: 01/12/2026. Todo el análisis usa **solo** el entrenamiento (5 056) y la validación de desarrollo (1 265). No se repitió ningún entrenamiento.

| Script | Salidas |
|---|---|
| `scripts/auditar_oe1.py` | `evidencias/oe1_auditoria.json`, `manifiestos/oe1_27_ejecuciones_reconciliacion.csv`, `manifiestos/desarrollo_estadisticas_imagen.csv` y las figuras `M09_*`, `curvas_*` |
| `scripts/controles_desarrollo.py` | `evidencias/controles_desarrollo.json` y `manifiestos/controles_desarrollo_puntuaciones.csv` |
| `scripts/controles_oclusion.py` | `evidencias/controles_oclusion.json` |
| `scripts/paridad_onnx.py` | `evidencias/paridad_onnx_desarrollo.json` |

## 1. Reconstrucción de las 27 ejecuciones

Para cada ejecución se contrastaron cinco fuentes: `meta.json`, `historial.csv`, `pred_validacion.csv`, el SHA-256 de `mejor.pt` y la fila de `ficha_entrenamiento.csv`.

**Coinciden en las 27:**
- mejor época (máximo del historial), épocas totales y parada temprana con paciencia 5;
- sensibilidad con especificidad ≥ 0,70;
- parámetros, SHA-256 de los pesos y commit único `7d2e1cd`;
- 1 265 predicciones con 100 positivas, en el mismo orden que la partición.

Los parámetros corresponden a la red adaptada con una salida: EfficientNet-B0 4 008 829, DenseNet121 6 954 881 y ResNet50 23 510 081. El tiempo total registrado es de 10,42 h, entre el 21/11 a las 18:48 y el 22/11 a las 05:06 (bitácora).

**Diferencia encontrada (NUEVO-03):** en `resnet50_1e-03_2` y `densenet121_1e-03_2`, el AUC recalculado desde `pred_validacion.csv` (0,981815 y 0,995052) difiere del registrado (0,982064 y 0,995056).
- **Causa:** las predicciones se guardaron redondeadas a 6 decimales. En modelos sobreconfiados el redondeo crea empates (muchas puntuaciones = 1,000000).
- El AUC registrado se calculó con la precisión completa durante el entrenamiento y es el valor de referencia.
- **Efecto:** ninguno sobre la selección, porque la tasa 1e-3 no fue elegida en ninguna arquitectura.
- **Acción:** documentar la limitación. No se modifica ningún registro.

AUC de validación de desarrollo de las 27 ejecuciones: de 0,978266 a 0,999974.

| Configuración | AUC medio | DE muestral | Sens. media (esp ≥ 0,70) |
|---|---:|---:|---:|
| ResNet50 1e-4 | 0,999639 | 0,000214 | 1,000 |
| ResNet50 3e-4 | 0,998391 | 0,000204 | 1,000 |
| ResNet50 1e-3 | 0,982236* | 0,004 | 0,997 |
| DenseNet121 1e-4 | **0,999920** | 0,000052 | 1,000 |
| DenseNet121 3e-4 | 0,999691 | 0,000295 | 1,000 |
| DenseNet121 1e-3 | 0,994295* | 0,0027 | 1,000 |
| EfficientNet-B0 1e-4 | 0,999768 | 0,000194 | 1,000 |
| EfficientNet-B0 3e-4 | 0,999748 | 0,000069 | 1,000 |
| EfficientNet-B0 1e-3 | 0,999585 | 0,000325 | 1,000 |

\*Con los AUC registrados en la ficha. Recalculados desde las predicciones redondeadas dan 0,982153 y 0,994293.

## 2. Regla de selección (Tabla 10 del informe / Tabla 18 del plan) y ambigüedad del criterio 3 (O26)

1. Tasa con mayor AUC medio en cada arquitectura: **1e-4** en las tres.
2. Orden por AUC medio: DenseNet121 (0,999920) > EfficientNet-B0 (0,999768) > ResNet50 (0,999639).
3. Criterio 3:

| Interpretación | Arquitecturas en el margen 0,005 | Desempate | Elegida |
|---|---|---|---|
| A, la implementada: «las dos primeras» | DenseNet121 y EfficientNet-B0 (Δ = 0,000152) | Δsens = 0 < 0,01 → menos parámetros | **EfficientNet-B0** |
| B: todas las que quedan a < 0,005 de la primera | las tres (ΔResNet50 = 0,000281) | sensibilidad igual en las tres → menos parámetros | **EfficientNet-B0** |

**La interpretación no cambia el modelo seleccionado:** no hay bloqueo. La prueba sintética `test_seleccion_criterio3_compara_solo_las_dos_primeras` documenta que el código usa la interpretación A.

4. Semilla con el AUC mediano: `efficientnet_b0_1e-04_1` (0,999545 < **0,999863** < 0,999897).

Secundarios con la misma regla: `densenet121_1e-04_3` y `resnet50_1e-04_3`.

**Interpretación (E04, O24, O25 y O27):**
- Las tres arquitecturas quedaron en **empate práctico** según un margen preespecificado. Esto no equivale estadísticamente ni demuestra la superioridad de EfficientNet-B0: la selección se resolvió en el último criterio, el de menos parámetros.
- La búsqueda común (3 tasas × 3 semillas, 30 épocas como máximo) no garantiza óptimos universales.
- Las afirmaciones sobre la tasa de aprendizaje se limitan a {1e-4, 3e-4, 1e-3} con este protocolo (O30).
- El AUC de desarrollo y su IC tienen **optimismo de selección** (O31), porque esos mismos datos se usaron para elegir arquitectura, tasa, época (parada temprana) y umbrales.

## 3. Umbrales (O28, O29, M16)

| Elemento | Registrado | Recalculado | Resultado |
|---|---|---|---|
| τ (mayor umbral observado con sens ≥ 0,90; positiva si puntuación ≥ τ) | 0,898767 | 0,898767 | coincide |
| τ′ (Youden; ante empate, el mayor) | 0,051942 | 0,051942 | coincide |
| Matriz con τ | — | VP 90, FN 10, FP 0, VN 1 165 (sens 0,90; esp 1,00) | coincide |
| Matriz con τ′ | — | VP 100, FN 0, FP 11, VN 1 154 (sens 1,00; esp 0,9906) | coincide |

**Estadísticos de orden:**
- τ es la puntuación del **11.º positivo de menor puntuación**, que es el 90.º de mayor a menor. Excluye 10 positivos y no tiene empates.
- La frase «τ lo fija el décimo positivo con menor puntuación» (`docs/ESTADO.md`) es imprecisa. Lo correcto es «τ deja fuera a los 10 positivos de menor puntuación».
- τ′ coincide con la puntuación del positivo más bajo (`tb1043`).

**Limitación del criterio:**
- La puntuación negativa máxima es 0,339718, y 97 positivos la superan.
- Cualquier umbral en (0,339718; 0,347316] daría sens 0,97 con esp 1,00.
- Entre la negativa máxima y τ hay 7 umbrales observados con sensibilidad de 0,91 a 0,97 y especificidad 1,00.
- La regla preespecificada elige el *mayor* umbral que alcanza 0,90, y en un conjunto casi separable eso deja fuera positivos sin ganar especificidad.
- Es una **limitación del criterio**, no un error de implementación. Se congeló sin cambios (D-H11). Ajustar τ ahora con datos de desarrollo sería *modificar una regla preespecificada* (desviación), no fuga de datos. Ajustarlo con la prueba interna sí sería fuga (E03). **No se cambia.**

**Los 10 falsos negativos con τ:**

| Puntuación | Casos |
|---|---|
| 0,051942 | `tb1043` |
| 0,184 | `tb0907` |
| 0,290 | `tb1115` |
| 0,347 | `tb0337` |
| 0,630 | `tb0267` |
| 0,668 | `tb0839` |
| 0,790 | `tb0137` |
| 0,796 | `tb0755` |
| 0,799 | `tb0197` |
| 0,827 | `tb0142`, la única `activa_y_latente`; las demás son `activa` |

Los 10 son positivos con τ′. No se interpretan clínicamente: no hay metadatos.

**Precisión de la comparación con el umbral (NUEVO-04, crítico para preparar OE2):**
- τ y τ′ se obtuvieron de puntuaciones **redondeadas a 6 decimales** y calculadas con **AMP (FP16) en GPU**.
- Al volver a inferir el modelo congelado en el mismo modo, `tb0166` da 0,8987666, que queda **por debajo** de τ = 0,898767 aunque su valor redondeado es igual a τ. `tb1043` da 0,0519416, por debajo de τ′.
- Con la precisión completa, la sensibilidad de desarrollo sería 0,89 con τ y 0,99 con τ′, en lugar de 0,90 y 1,00.
- En FP32, como en el prototipo Gradio, la diferencia máxima frente a AMP es 0,031 (media 1,6e-4).
- El AUC reinferido con AMP es idéntico al registrado (0,999862660944206). La reproducción técnica es exacta en el AUC, pero no en las comparaciones de borde.
- **Propuesta EN-01, que requiere aprobación antes de OE2:** fijar por escrito que la inferencia oficial usa el mismo modo que `predecir()` (AMP FP16) y que la puntuación se **redondea a 6 decimales antes de compararla** con τ = 0,898767 y τ′ = 0,051942. Los umbrales no cambian.

## 4. Análisis exploratorio de desarrollo (O23, O24, M09, M10, M11)

**Distribución de puntuaciones (M09; figura `figuras/M09_distribucion_puntuaciones_desarrollo.png`):**
- Positivas: mediana 1,000 y p05 0,666.
- Negativas: mediana 0,000121, p99 0,0477 y máximo 0,3397. Hay 11 negativas ≥ 0,05.
- Hay **efecto techo**: casi separación en desarrollo.

**Estadísticas globales de imagen** (6 321 imágenes de desarrollo; AUC univariado como max(AUC, 1−AUC)):

| Estadística | AUC |
|---|---:|
| Desviación estándar de intensidad | 0,747 |
| Fracción de píxeles saturados | 0,727 |
| Tamaño del archivo PNG | 0,691 |
| Percentil 99 | 0,650 |
| Media | 0,533 |
| Borde | 0,531 |

Todas las imágenes son PNG de 512 × 512. Las clases difieren en propiedades globales no anatómicas, lo que es compatible con un origen distinto. Es un **posible atajo, no demostrado**.

**Controles de oclusión** (copias en memoria; validación de desarrollo):

| Variante | AUC | Sens con τ |
|---|---:|---:|
| Original (AMP) | 0,9999 | 0,89 |
| Marco del 5 % en negro | 0,9997 | 0,87 |
| Marco del 10 % en negro | 0,9989 | 0,79 |
| Marco del 5 % desenfocado | 0,9998 | 0,83 |
| Marco del 5 % gris (mediana) | 0,9409 | 0,01 |
| Banda superior del 10 % gris | 0,7208 | 0,07 |
| Caja central gris (19 % del área) | 0,6328 | 0,06 |
| Caja central con ruido (19 %) | 0,4782 (FP32; **AMP dio NaN en 7 imágenes**) | 0,52 |
| Centro 80 % × 80 % gris (solo bordes) | 0,509 | 0,32 |
| Marco del 10 % gris (solo centro) | 0,448 | 0,04 |

**Lectura:**
- Ocultar la periferia con un relleno natural (negro o desenfocado) apenas cambia el AUC. **No hay evidencia** de que el modelo dependa del contenido del marco exterior.
- En cambio, cualquier parche artificial (gris uniforme o ruido), incluso pequeño o fuera de la periferia, hunde el rendimiento.
- El modelo es **muy frágil ante perturbaciones fuera de distribución**. τ, al estar en el techo, es sensible: la sensibilidad cae de 0,89 a 0,79 con un marco negro del 10 %.
- El NaN de AMP con entradas anómalas (NUEVO-06) exige que la canalización oficial detecte puntuaciones no finitas y las registre como incidencia.
- Nada de esto demuestra ni descarta atajos. No se usó Grad-CAM como prueba de localización.

## 5. Reproducción técnica controlada (O43)

| Comparación | Diferencia máxima | Cambios de clase |
|---|---|---|
| AMP reinferido vs. `pred_validacion.csv` (principal) | 0,0019 (media 1,0e-5) | 1 en τ y 1 en τ′, ambos por precisión |
| AMP reinferido vs. registro: DenseNet121 | 1,3e-4 | — |
| AMP reinferido vs. registro: ResNet50 | 1,7e-4 | — |
| FP32 vs. AMP (principal) | 0,031 | 0 |
| ONNX (CPU) vs. PyTorch FP32 (CPU), 1 265 imágenes | 2,5e-4 (media 2,4e-6; 7 imágenes > 1e-4) | 0 |
| ONNX vs. registro AMP | 0,0295 | 1 en τ (`tb0166`) y 1 en τ′ (`tb1043`) |

El AUC de los tres modelos congelados se reproduce exactamente.

La selección se reproduce con el código congelado y la ficha. Los umbrales se reproducen con el código congelado y las predicciones registradas.

Esto es una **reproducción técnica controlada en el entorno original** (RTX 3060, torch 2.14.1+cu130). **No es una reproducción independiente.**

Tiempos con ONNX Runtime 1.32 en CPU: carga de la sesión 0,61 s; inferencia media 154 ms, p95 998 ms.

Con las 1 265 imágenes, la paridad ONNX–PyTorch no alcanza el criterio original < 1e-4: 7 imágenes lo superan, con un máximo de 2,5e-4. La verificación anterior, con 8 imágenes, daba ≤ 3,3e-5. No cambia ninguna clase frente a PyTorch FP32 (D06).
