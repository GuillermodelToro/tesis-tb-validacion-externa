# Estimación de tiempo de la rejilla (paso 2.2, piloto)

Fecha: 21/11/2026 17:19. GPU: NVIDIA GeForce RTX 3060.
Piloto: 200 imágenes de entrenamiento y 200 de validación, 1 época (comprueba el pipeline y el AUC). Rendimiento medido en régimen estable con el cargador real (lote 16, AMP, 4 workers, algoritmos deterministas): 5 lotes de calentamiento + 30 medidos. Extrapolado a una época completa (5056 + 1265 imágenes).

No incluye el arranque de los workers (unos segundos por ejecución, porque son persistentes).

| Arquitectura | OOM con lote 16 | Memoria pico (GB) | img/s entrenamiento | img/s validación | min/época | 9 ejecuciones × 30 épocas (h, máximo) |
|---|---|---|---|---|---|---|
| resnet50 | no | 3.89 | 59.3 | 165.4 | 1.5 | 6.8 |
| densenet121 | no | 5.37 | 49.7 | 96.1 | 1.9 | 8.6 |
| efficientnet_b0 | no | 3.65 | 87.0 | 165.2 | 1.1 | 5.0 |

**Total máximo (27 ejecuciones × 30 épocas): 20.2 h.** Con parada temprana (paciencia 5) el tiempo real será menor; una suposición razonable es del 40 al 70 % del máximo, es decir unas 8 a 14 h.

El AUC del piloto (200 imágenes, 1 época) solo comprueba que el cálculo funciona; no es un resultado.
