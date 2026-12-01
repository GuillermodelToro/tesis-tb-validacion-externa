# 14. Resultados de OE2: evaluación del modelo congelado en la prueba interna independiente de TBX11K

Ejecución `oe2_20261201T150040` del 01/12/2026. Modelo: EfficientNet-B0 `efficientnet_b0_1e-04_1`, con SHA `d5889e46…1b481e`. Umbrales congelados: τ = 0,898767 (principal) y τ′ = 0,051942 (secundario preespecificado). Prueba interna: 1 749 radiografías (164 positivas y 1 585 negativas), con 0 incidencias.

## Medidas principales

| Medida | Estimación | IC 95 % | Método | Recuento |
|---|---:|---|---|---|
| AUC-ROC | 0,9998 | 0,9996 – 1,0000* | DeLong | 164 + / 1 585 − |
| Sensibilidad (τ) | 0,9146 | 0,8618 – 0,9485 | Wilson | 150/164 |
| Especificidad (τ) | 0,9994 | 0,9964 – 0,9999 | Wilson | 1 584/1 585 |

\* El límite superior se trunca en 1. EE de DeLong = 9,9 × 10⁻⁵.

**Matriz de confusión con τ:** VP 150, FN 14, FP 1, VN 1 584. **Con τ′:** VP 164, FN 0, FP 17, VN 1 568.

## Medidas secundarias (descriptivas)

| Medida | τ | τ′ |
|---|---|---|
| Sensibilidad | 0,9146 (0,8618–0,9485) | 1,0000 (0,9771–1,0000) |
| Especificidad | 0,9994 (0,9964–0,9999) | 0,9893 (0,9829–0,9933) |
| VPP | 0,9934 (0,9634–0,9988) | 0,9061 (0,8547–0,9405) |
| VPN | 0,9912 (0,9853–0,9948) | 1,0000 (0,9976–1,0000) |
| Exactitud | 0,9914 (0,9859–0,9948) | 0,9903 (0,9845–0,9939) |
| F1 (bootstrap) | 0,9524 (0,9251–0,9721) | 0,9507 (0,9266–0,9704) |

Medidas que no dependen del umbral:
- AUC-PR (precisión promedio): 0,9984 (0,9961–0,9998), con una proporción de positivos de 0,094.
- Brier: 0,0033 (0,0017–0,0054).
- Calibración: intercepto 0,16; pendiente 1,37 (0,88–1,87). La regresión convergió y no hubo separación.

La pendiente mayor que 1 sugiere puntuaciones algo *menos extremas* de lo que justificarían las frecuencias observadas, pero su IC incluye 1. Es una medida descriptiva y no se recalibró.

El VPP y el VPN dependen de la proporción de positivos (9,4 %) y no son trasladables a otra población.

## Comparación descriptiva de arquitecturas (secundario)

| Arquitectura | AUC-ROC (IC 95 % DeLong) | Diferencia frente a EfficientNet-B0 | p (DeLong pareada) |
|---|---|---|---|
| EfficientNet-B0 (seleccionado) | 0,9998 (0,9996–1,0000) | — | — |
| DenseNet121 | 0,9996 (0,9992–1,0000) | 0,00022 | 0,123 |
| ResNet50 | 0,9989 (0,9979–1,0000) | 0,00092 | 0,047 |

Este análisis es descriptivo y exploratorio, sin ajuste por multiplicidad. El valor p de ResNet50, cerca de 0,05, no establece superioridad y no cambia la selección, que ya estaba congelada. Las diferencias absolutas (< 0,001) están por debajo del margen práctico de 0,005 de la regla de selección.

## Tuberculosis solo latente (36 radiografías; análisis separado)

- Con τ: 34/36 clasificadas como positivas, proporción 0,944 (IC Wilson 0,819–0,985).
- Con τ′: 35/36, proporción 0,972 (0,858–0,995).
- Mediana de las puntuaciones: 0,999997. Hay dos imágenes con puntuación menor que τ: tb0003 (0,0165) y tb1056 (0,8391).

Estas imágenes **no** forman parte de la matriz principal, que trata la TB latente como negativa en el estudio. La proporción no es una sensibilidad para la TB activa. Indica que el modelo tiende a marcar como positivas las radiografías con TB latente de TBX11K. Una posible explicación es que en TBX11K esas imágenes estén etiquetadas por la presencia de lesiones radiográficas, pero esto no se ha demostrado.

## Errores con el umbral principal

- **14 falsos negativos**, todos de la categoría «activa», con puntuaciones entre 0,139 y 0,880. Cuatro de ellos superan 0,84.
- **1 falso positivo** (s2505, «enferma sin TB», puntuación 0,955).
- Los 7 casos «activa y latente» se clasificaron correctamente con τ. No se revisaron las imágenes de los errores ni se generaron mapas Grad-CAM: se respeta el alcance resuelto en la auditoría (EN-02).

## Comparación descriptiva con la validación de desarrollo

| Medida | Desarrollo (1 265; usado en la selección) | Prueba interna (1 749) | Diferencia absoluta |
|---|---|---|---|
| AUC-ROC | 0,99986 (0,99965–1,0000) | 0,99984 (0,99964–1,0000) | 0,00002 |
| Sensibilidad (τ) | 0,900 (0,826–0,945) | 0,915 (0,862–0,948) | +0,015 |
| Especificidad (τ) | 1,000 (0,9967–1,000) | 0,9994 (0,9964–0,9999) | −0,0006 |

**Lectura:**
- El rendimiento en la prueba interna es casi igual al de desarrollo y los IC se solapan ampliamente, así que **no se observa una pérdida apreciable por optimismo de selección dentro de TBX11K**.
- Esto **no** es evidencia de rendimiento en otra población: las dos particiones vienen de la misma fuente, con las mismas etiquetas, los mismos equipos y el mismo espectro clínico. Además, no se puede verificar la independencia por paciente (O08).
- El efecto techo indica sobre todo que TBX11K es casi separable para estas redes; no demuestra utilidad clínica. Podrían existir atajos ligados a la procedencia (A-05, O10, N06).
- El AUC no es el porcentaje de pacientes correctamente diagnosticados.

## Lo que OE2 no establece

- No demuestra rendimiento hospitalario. OE3 y OE4 siguen pendientes de autorizaciones y datos.
- No contrasta HG, HE1 ni HE2, porque requieren la muestra del HNERM.
- No otorga validación clínica del prototipo.
