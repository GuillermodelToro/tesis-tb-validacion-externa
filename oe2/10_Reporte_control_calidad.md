# 10. Reporte de control de calidad de OE2 (Fase 7)

| Control | Resultado | Evidencia |
|---|---|---|
| Recálculo independiente desde las predicciones guardadas (sklearn, statsmodels y una DeLong directa O(m·n), distintas del módulo) | **39/39 aprobados** | `oe2/pruebas/control_calidad_oe2.json` |
| Cada imagen de la partición, una sola vez por modelo (1 749 × 3 y 36 latentes) | Aprobado | ídem |
| SHA del modelo en cada fila = registro de congelamiento | Aprobado | ídem |
| Clases = (puntuación ≥ umbral) en τ y τ′; puntuación = bruta a 6 decimales (EN-01); sigmoide(logit) = puntuación bruta | Aprobado | ídem |
| VP + FN = 164; VN + FP = 1 585; total = 1 749 | Aprobado | ídem y `registros/evaluacion_interna.json` |
| AUC, IC de DeLong, Wilson (recuentos y límites), matrices, AUC-PR, Brier, AUC secundarios y diferencias | Aprobado (tolerancia 1e-9) | ídem |
| Hashes de los 3 modelos congelados antes y después | Sin cambios | manifiesto y control |
| `--verificar-unica` (hashes de las salidas frente al manifiesto; modelos usados = congelados) | OK | consola |
| Pruebas del repositorio | 116/116 aprobadas, 0 fallidas, 0 omitidas | `pytest` |
| Canalización en desarrollo frente al registro | 0 diferencias (3 modelos) | `oe2/pruebas/preparacion_desarrollo/preparacion.json` |

**Diferencias de definición documentadas:**
- **AUC-PR:** se informa como *precisión promedio* (escalonada, `average_precision_score`), que es la definición del módulo. El área por trapecio (0,998418) va solo como complemento.
- **IC de DeLong:** se trunca a [0; 1]; el límite superior de los tres AUC llega a 1. No hubo varianza nula, así que no se aplicó EN-06.
- **Calibración:** convergió y no hubo separación, así que no se aplicó el tratamiento de EN-06.

Recalcular las estadísticas no autorizó ninguna optimización: no se cambió ni el modelo, ni los umbrales, ni la partición.
