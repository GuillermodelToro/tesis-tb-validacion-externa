# 01. Diagnóstico inicial (Fase 0)

Fecha y hora de inicio: 01/12/2026, ~13:00 (−05:00). Auditor: agente de IA por encargo de los tesistas (Prompt 1). **No se ejecutó OE2.**

## 1. Versiones y artefactos

| Elemento | Estado inicial |
|---|---|
| Repositorio | `GuillermodelToro/tesis-tb-validacion-externa` (privado), rama `main`, HEAD `29aba57`, **árbol limpio**, sincronizado con `origin/main` |
| Etiquetas | `particion-congelada` (64fcf43, 21/11/2026 16:59) y `modelo-congelado` (6ff61d7, 22/11/2026 14:46) |
| Evidencia temporal externa | API de actividad de GitHub (`evidencias/github_actividad_pushes.json`): primer push el 03/11/2026 a las 06:20 UTC; push de la partición el 21/11; push del congelamiento el **22/11/2026 a las 19:46:13 UTC** |
| Plan (tesistas) | `PLAN DE TRABAJO HNERMSSS.docx`: 4,2 MB, creado el 29/11/2026, sin control de cambios ni comentarios |
| Informe (tesistas) | `INFORME DE TRABAJO HNERMSSS.docx`: 17,4 MB, creado el 29/11/2026, sin control de cambios ni comentarios |
| Respaldos | `00_respaldos/`: copias idénticas, comprobadas con `cmp`, y SHA-256 en el manifiesto final |
| Artefactos congelados | `modelo_congelado/` (principal, 2 secundarios, ONNX) fuera de Git. Los 12 SHA-256 coinciden con sus registros (`07_Verificacion_congelamiento.json`) |
| Datos | `data/raw/TBX11K`: 13 101 archivos, manifiesto verificado. `runs/`: 27 ejecuciones completas |
| Prototipo web | Repositorio público `prototipo-tb-radiografia`, HEAD `84a3210`; 15 pruebas unitarias aprobadas |

## 2. Estado de los objetivos (sin generar predicciones nuevas sobre datos reservados)

| Objetivo | Estado | Evidencia |
|---|---|---|
| OE1: desarrollar y seleccionar el modelo y el umbral | **Ejecutado** | 27 ejecuciones (`ficha_entrenamiento.csv`), `seleccion.json`, `umbrales.json`, `registro_congelamiento.json` |
| OE2: prueba interna (1 749) | **No ejecutado.** No hay predicciones, métricas ni archivos sobre `prueba_interna` ni `latente_interna`. El acceso está bloqueado por código (`PruebaInternaBloqueada`) | Búsqueda de archivos, prueba estática |
| OE3: evaluación externa en el HNERM | No ejecutado. Sin permisos ni datos | — |
| OE4: Grad-CAM sistemático en el hospital | No ejecutado | — |
| H3 | **Pendiente.** No hay constancia de que el registro se compartiera con el asesor | — |

## 3. Funcionalidades existentes (para no duplicarlas)

Ya existían:
- Verificación de la descarga, auditoría de recuentos, duplicados, partición, preprocesamiento con bloqueo y entrenamiento.
- Selección, umbrales y congelamiento con `--verificar`.
- Métricas con Wilson, DeLong individual y pareado, bootstrap estratificado (2 000, semilla 2027), calibración, Holm, HE1/HE2 y Newcombe.
- Conversión y desidentificación de DICOM, prototipo Gradio, exportación ONNX, figuras de desarrollo y cálculo de muestra y potencia.

La auditoría añadió solo lo que faltaba:
- marcas de casos degenerados y no estimables en el código de evaluación;
- concordancia (kappa) y comparación de distribuciones para fases futuras;
- pruebas, y scripts de auditoría de solo lectura.

## 4. Matriz inicial

La matriz inicial de los 77 ID y los hallazgos nuevos (N01–N20), con su clasificación tras la verificación, está en `02_Matriz_de_observaciones.csv`. **Ninguna observación previa se aceptó como error sin verificarla.**

Varios hallazgos no se confirmaron:
- E02: el año 2026 sí está en la página 1 del render de Word.
- E04: «indistinguibles» no aparece en los documentos.
- O26: la interpretación no cambia la selección.

Estado final de los 77 ID, contado en la matriz: 43 corregidos y verificados, 11 documentados y justificados, 7 previamente resueltos, 7 pendientes de aprobación, 4 mejoras diferidas, 3 pendientes de evidencia, 1 no verificable y 1 limitación inherente.

## 5. Incidencia durante el diagnóstico

`python -m src.datos.auditoria --check` reescribió la fecha de `registros/auditoria_recuentos.json`; el contenido era idéntico. Se **restauró de inmediato** con `git checkout` y se registró como N05. No se sobrescribió ningún resultado histórico.
