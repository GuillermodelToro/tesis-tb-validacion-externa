# 01. Auditoría inicial de OE2 (Fase 0)

Fecha: 01/12/2026. Pregunta: **¿ya se había evaluado válidamente el modelo congelado sobre la prueba interna independiente de TBX11K?**

| Requisito | Evidencia encontrada | Ruta | Fecha | Integridad | Estado | Observación |
|---|---|---|---|---|---|---|
| Predicciones individuales de la prueba interna | No existían | `registros/`, `runs/`, todo el repositorio (búsqueda de `prueba_interna` y `latente_interna`) | — | — | No implementado | Solo había `pred_validacion.csv` de desarrollo (27 × 1 265) |
| Métricas, IC, matrices, ROC/PR, calibración | No existían | — | — | — | No implementado | Las tablas del informe tenían «[pendiente]» |
| Arquitecturas secundarias y latentes | No existían | — | — | — | No implementado | Había checkpoints secundarios congelados con sus SHA |
| Código de evaluación | `src/evaluacion/` (métricas, DeLong, bootstrap, calibración) probado; faltaba `inferencia.py` del paso 4.2 | `src/evaluacion/` | 22/11/2026 | Pruebas aprobadas | Implementado en parte | Se añadieron `inferencia.py`, `resultados_oe2.py` y `figuras_oe2.py` |
| Checkpoint, configuración y hashes | Registro de congelamiento con 3 SHA-256 que coinciden | `registros/registro_congelamiento.json`, `modelo_congelado/` | 22/11/2026 14:46 | 12/12 hashes | Verificado | `auditoria_pre_oe2/07_Verificacion_congelamiento.json` |
| Evidencia temporal de H3 | Declaración de los tesistas: el asesor aprobó y la constancia firmada se entregará después. Declaración provisional publicada en GitHub a las **19:59:41 UTC (14:59:41 −05:00)** | `registros/H3_declaracion_provisional.json`, `oe2/manifiestos/github_actividad_pushes_oe2.json` | 01/12/2026 | SHA en el control | Con salvedad (DEV-09) | El PDF firmado está pendiente |

**Clasificación inicial de OE2: implementado en parte y no ejecutado.** No había evaluación previa que preservar ni que reutilizar. Se continuó tras los controles obligatorios (`02_Control_preejecucion_OE2.json`).
