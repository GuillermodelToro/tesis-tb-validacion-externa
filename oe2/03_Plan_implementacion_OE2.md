# 03. Plan e implementación de OE2 (Fase 2)

## Componentes (se reutilizó lo existente y solo se añadió lo que faltaba)

| Componente | Archivo | Origen |
|---|---|---|
| Carga de muestras y bloqueo de los conjuntos reservados | `src/datos/preprocesamiento.py::cargar_muestras(permitir_prueba_interna=...)` | Existente (congelado) |
| Preprocesamiento (512 × 512, normalización ImageNet, sin aumento) | `src/datos/preprocesamiento.py::cargador(entrenamiento=False)` | Existente (congelado) |
| Predicción (eval, `no_grad`, autocast FP16, sigmoide en float32) | `src/modelos/entrenar.py::predecir`; réplica con logit en `inferencia.predecir_con_logit` (probada idéntica) | Existente y réplica |
| Puntuación oficial (EN-01): 6 decimales con `f"{s:.6f}"`; clase si la puntuación es ≥ umbral | `inferencia.puntuacion_oficial` | Nuevo (idéntico al registro) |
| Verificación de SHA antes de cargar cada modelo | `inferencia._cargar` | Nuevo |
| Control de preejecución (17 requisitos) | `inferencia.controles_preejecucion` → `02_Control_preejecucion_OE2.json` | Nuevo |
| Evaluación única (impide repetir; marca de inicio; manifiesto con hashes) | `inferencia.oficial`, `--verificar-unica` | Nuevo |
| Métricas desde predicciones guardadas | `src/evaluacion/resultados_oe2.py` (Wilson, DeLong, bootstrap, calibración existentes) | Nuevo, sobre módulos existentes |
| Figuras | `src/evaluacion/figuras_oe2.py` (PNG a 300 ppp + SVG) | Nuevo |
| Parámetros | `configs/evaluacion.yaml` (bootstrap 2 000 con semilla 2027, eps 1e-6, casos degenerados EN-06) | Nuevo |
| Control de calidad independiente | `oe2/pruebas/control_calidad_oe2.py` | Nuevo |

## Modo de preparación (datos permitidos)

`python -m src.evaluacion.inferencia --preparacion` ejecuta la canalización completa sobre la validación de desarrollo (1 265 imágenes) con los 3 modelos y reproduce el registro **sin ninguna diferencia** (`oe2/pruebas/preparacion_desarrollo/preparacion.json`):
- 0 puntuaciones distintas, con diferencia máxima de 0,0;
- AUC 0,999863;
- Se 0,90 y Sp 1,00 con τ.

Se añadieron 7 pruebas sintéticas en `tests/test_inferencia.py`. La suite completa pasa: **116/116**.

Las latentes **no** se usaron para depurar.

## Ejecución oficial

Comando: `python -m src.evaluacion.inferencia --permitir-prueba-interna`.
- ID de la ejecución: `oe2_20261201T150040`.
- Inicio: 01/12/2026 15:00:40 (−05:00); fin: 15:02:59.
- Commit `d49c6d2`, con árbol limpio.

Cada imagen se evaluó **una sola vez por modelo**:
- prueba interna: 1 749 imágenes × 3 modelos;
- latentes: 36 imágenes, con el modelo principal.

No hubo incidencias ni puntuaciones no finitas. Las salidas brutas se versionaron en el commit `4ccd6be`, antes de cualquier recálculo.
