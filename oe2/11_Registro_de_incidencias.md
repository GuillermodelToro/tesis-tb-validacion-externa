# 11. Registro de incidencias de OE2

| N.° | Fecha y hora (−05:00) | Incidencia | Impacto | Tratamiento |
|---|---|---|---|---|
| I-01 | 01/12/2026 15:00:05 | El primer intento de ejecución oficial se **detuvo antes de cualquier inferencia** porque el control «Árbol Git limpio» falló: el log de la propia ejecución se redirigía a un archivo dentro del repositorio | Ninguno. No se cargó ninguna imagen reservada | El log se movió a `oe2/pruebas/intento_detenido.log` y se versionó (commit `d49c6d2`). El log oficial se escribió fuera del repositorio y se copió después |
| I-02 | 01/12/2026 15:03 | `secundario_arquitecturas.csv` y `latente_interna.csv` tenían números con formato `np.float64(…)` (repr de numpy 2) | Ninguno sobre los valores | Se corrigió el formato en `resultados_oe2.py` y se usó `--recalcular-metricas`, **sin inferencia**, desde las predicciones guardadas. Los originales se guardan en `oe2/manifiestos/metricas_originales/`. El manifiesto registra los hashes de antes y después. `resultados_internos.csv` salió idéntico (mismo SHA) |
| I-03 | — | Constancia H3 firmada pendiente (DEV-09) | Hasta que se archive, la anterioridad de H3 se apoya en la declaración provisional publicada en GitHub a las 14:59:41 (−05:00), antes del inicio a las 15:00:40 | Archivar `registros/constancia_H3.pdf`. Si su fecha de comunicación fuera posterior a las 15:00:40 del 01/12/2026, se registrará como desviación **sin repetir la evaluación** |

No hubo imágenes sin procesar, puntuaciones no finitas, interrupciones ni reanudaciones. Las salidas brutas del commit `4ccd6be` son inmutables.
