# 11. Bitácora de ejecución (01/12/2026, hora de Lima, UTC−05:00)

Comandos con `PY = env -u PYTHONPATH .venv/Scripts/python.exe` (entorno congelado) y `DV = env -u PYTHONPATH ../correcciones_v2/.venv/Scripts/python.exe` (python-docx, fuera del lock). Ninguno modificó registros, partición, pesos, umbrales ni código congelado.

| Hora aprox. | ID | Acción y comando | Resultado | Impacto | Aprobación |
|---|---|---|---|---|---|
| 13:00 | Fase 0 | `git status`, `git log`, `git tag -n1`; lectura de `docs/ESTADO.md` | HEAD 29aba57, árbol limpio, 2 etiquetas | — | — |
| 13:02 | M03 | Copia de los DOCX a `00_respaldos/` y `cmp` con los adjuntos | Idénticos | Originales preservados | — |
| 13:05 | — | `DV scripts/extraer_texto.py` (plan y informe → TSV) | 726 y 1 060 filas | — | — |
| 13:08 | O11 | Búsqueda de predicciones de `prueba_interna`/`latente_interna` | Ninguna; solo `pred_validacion.csv` (27 × 1 265) | OE2 no ejecutado | — |
| 13:10 | — | Reparto de la auditoría documental en 4 auditores de solo lectura (informe A/B/C, plan) | `evidencias/hallazgos_*.json` (345 entradas) | — | — |
| 13:12 | O42 | `gh api repos/.../activity` | Marcas de servidor de todos los pushes | Evidencia temporal | — |
| 13:14 | O42 | `git diff 4d19413 HEAD -- src configs entorno` | Código de inferencia sin cambios después del registro | — | — |
| 13:15 | Fase 2-3 | `PY scripts/auditar_oe1.py` | 25/27 OK; 2 diferencias de AUC por redondeo (N03); selección y umbrales reproducidos; 10 FN | — | — |
| 13:18 | N04, O40 | `PY scripts/controles_desarrollo.py` (GPU, desarrollo) | AUC reinferido idéntico; 1 cambio en τ y 1 en τ′; FP32 frente a AMP 0,031 | **EN-01 necesaria antes de OE2** | Pendiente |
| 13:20 | O33, O34 | Pruebas `tests/test_auditoria_estadistica.py`: primero fallan 5; luego se modifican `delong.py`, `contrastes.py` y `calibracion.py` | 30/30 aprobadas | Corrección técnica sin cambio de método | Registrar en el acta |
| 13:22 | O23, M11 | `PY scripts/controles_oclusion.py` (8 variantes) | Relleno natural sin efecto; parches artificiales hunden el AUC; NaN con AMP (N06) | Riesgo A-06 | — |
| 13:23 | Fase 0-3 | `PY scripts/verificar_congelamiento.py` | 12/12 hashes coinciden; coherencia entre registros | `07` | — |
| 13:23 | Fase 1 | `verificar_descarga`, `auditoria --check`, `particion --verificar`, `congelar --verificar` | Todo OK | — | — |
| 13:24 | N05 | `git checkout -- registros/auditoria_recuentos.json` | Fecha restaurada (`--check` la reescribe) | Sin pérdida | — |
| 13:26 | Fase 1 | `PY scripts/conciliar_datos.py` | 8 400 → 8 260 → 8 070; manifiesto por par (2 840); riesgo residual de 1 304 pares | `05` | — |
| 13:30 | Fase 5 | `.venv-onnx` `scripts/paridad_onnx.py` (CPU) | ONNX–PyTorch: máx. 2,5e-4 (7 > 1e-4), 0 cambios de clase | D06 | — |
| 13:35 | Fase 5 | coverage (instalado en un directorio aparte, no en `.venv`) y `pytest` completo | 93 aprobadas; cobertura del 46 % | `08` | — |
| 13:40 | Fase 5 | `tests/test_auditoria_integridad.py` (12) y `tests/test_preparacion_futura.py` (4) | Aprobadas | — | — |
| 13:45 | D10 | Inventario de las demostraciones (web + local) | 16 Shenzhen/Montgomery + 4 DA/DB | EN-03 | Pendiente |
| 13:47 | O32 | `PY scripts/verificar_potencia.py` | JSON recalculado idéntico; potencia simulada mayor que la analítica (conservadora) | — | — |
| 13:50 | Fase 6 | Preparación hospitalaria, Model Card, ficha TBX11K, plantillas H3 y acta | Documentos | — | — |
| 13:52 | M08, M04 | Auditor de guías (STARD, TRIPOD+AI, CLAIM) | `guias/` | — | — |
| 13:58 | E02 | `scripts/a_pdf.ps1` (Word) del plan original | «Lima – Perú 2026» en la página 1 | No reproducido en Word | — |
| 14:00 | Fase 8 | `DV scripts/aplicar_correcciones.py` (3 iteraciones: formato de las notas, secciones, ajustes del auditor) | Informe: 141 reemplazos y 38 notas. Plan: 12 reemplazos y 11 notas | `10` | Revisión de los tesistas |
| 14:05 | Fase 8 | Render de control con Word e inspección visual de las páginas con notas | Notas bajo sus figuras | — | — |
| 14:07 | Fase 5 | `npx vitest run` (prototipo web) | 15/15 | — | — |
| 14:10 | M01 | `PY scripts/construir_matriz.py` | 97 filas (77 ID + 20 nuevos) | `02` | — |
| 14:15 | Fase 9 | `pytest` final, manifiesto SHA-256, dictamen y commit | ver `08`, `12` y `manifiestos/manifiesto_final_sha256.csv` | — | — |

Commit de la auditoría: `auditoria pre-OE2: diagnóstico, verificación, pruebas, correcciones documentales y dictamen`. El hash figura en `12_Dictamen_pre_OE2.md` tras el commit.
