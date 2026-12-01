# 16. Grad-CAM sobre la prueba interna (paso 4.3, EXPLORATORIO)

- **Autorización:** los tesistas la dieron de forma expresa el 01/12/2026, después de la evaluación única `oe2_20261201T150040`. Está en `registros/autorizacion_gradcam_interna.json` (commit `fce2a5d`, publicado antes de generar los mapas).
- **Alcance:** amplía EN-02. El análisis sistemático en el hospital (OE4) se mantiene.
- **Qué no toca:** no modifica el modelo, los umbrales, las clases ni las métricas de OE2.

## Procedimiento

- **Selección:** hasta 30 radiografías por celda de la matriz de confusión con τ, elegidas al azar con `numpy.default_rng(2027)` entre las predicciones **oficiales** ordenadas por id. Así se aplica a la prueba interna la regla de la Tabla 7 prevista para el hospital.
- **Método:** Grad-CAM (`pytorch-grad-cam` 1.5.7) sobre la capa `features[-1]` de EfficientNet-B0, con objetivo `BinaryClassifierOutputTarget(1)` y cálculo en FP32. El modelo se carga solo después de verificar su SHA-256.
- **Coherencia con OE2:** la puntuación FP32 recalculada para Grad-CAM difiere de la oficial como máximo en 0,0174, sin ningún cambio de clase. La clase y la puntuación que se informan son siempre las **oficiales**.
- **Comandos:** `python -m src.evaluacion.gradcam` (ejecución única) y `--verificar`, que comprueba los 75 PNG contra sus SHA (resultado: OK).

| Celda | Disponibles | Mapas | Mediana de la activación en el marco exterior del 10 % (Q1–Q3) | Mapas por encima de 0,36* |
|---|---:|---:|---|---:|
| VP | 150 | 30 | 0,51 (0,38–0,58) | 25/30 |
| FN | 14 | 14 | 0,39 (0,22–0,59) | 8/14 |
| FP | 1 | 1 | 0,02 | 0/1 |
| VN | 1 584 | 30 | 0,24 (0,15–0,43) | 10/30 |

\* El marco exterior del 10 % ocupa el 36 % de la superficie. Por encima de 0,36, la activación se concentra en los bordes más de lo que correspondería a una distribución uniforme.

## Lectura (exploratoria)

- **Verdaderos positivos:** suele haber focos dentro de los campos pulmonares y, a la vez, mucha activación en los bordes y esquinas de la imagen. Es compatible con que el modelo use también rasgos no anatómicos ligados a la procedencia, en línea con A-05 y N06 de la auditoría. **No está demostrado:** Grad-CAM no prueba qué información usa la red.
- **Verdaderos negativos** (puntuación ≈ 0): cada mapa se normaliza por separado, así que su patrón tiene poco valor informativo.
- **Falsos negativos y el falso positivo:** muestran focos pulmonares. El falso positivo (s2505, «enferma sin TB») tiene un foco apical derecho extenso.

## Pendiente (de los tesistas)

Clasificar la **región dominante** de cada mapa (campos pulmonares, mediastino, bordes, o dispositivos y marcas) en `registros/gradcam_interna_indice.csv`. Hay que llenar las columnas `region_dominante`, `revisor_1`, `revisor_2`, `decision_final` y `fecha_revision`. El agente no hace esa clasificación, como establece el plan.

## Archivos

- PNG y mapas `.npy`: `registros/gradcam_interna/{VP,FN,FP,VN}/` (fuera de Git, porque contienen imágenes de TBX11K; tienen respaldo local).
- Índice con hashes: `registros/gradcam_interna_indice.csv`. Resumen: `registros/gradcam_interna_resumen.json`.
- Figura para el informe: `oe2/figuras/oe2_gradcam_ejemplos.png` (Figura 28 del informe).
