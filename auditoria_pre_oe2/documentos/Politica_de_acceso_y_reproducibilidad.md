# Política de acceso, instrucciones de reproducción y matriz requisitos–pruebas

## 1. Política de acceso (estado actual, decidido por los tesistas)

| Artefacto | Dónde está | Acceso |
|---|---|---|
| Código, configuraciones, registros, documentación | GitHub `GuillermodelToro/tesis-tb-validacion-externa` (**privado**) | Tesistas y asesor. Se podrá publicar al cierre de la tesis (decisión pendiente) |
| Pesos congelados (`principal.pt`, secundarios) | Local (`modelo_congelado/`, fuera de Git) y Drive privado de respaldo | No se publican (regla del plan) |
| Modelo ONNX del prototipo | Repositorio público del prototipo, **cifrado** (AES-256-GCM, D-H12) | Quien tenga el enlace de presentación puede usarlo y extraerlo |
| Datos TBX11K | No se redistribuyen | Descarga oficial (https://mmcheng.net/tb), uso académico |
| Datos del HNERM | No existen en el proyecto | Solo con aprobación ética e institucional; custodia y desidentificación según el plan |

**Inconsistencia a resolver (N20):** el informe habla de un «modelo abierto» (informe#270), pero el repositorio es privado y los pesos no se publican. Los tesistas deben elegir una de dos opciones: (a) cambiar la redacción a «documentado y disponible para el jurado o a solicitud», o (b) decidir qué se publicará y cuándo.

## 2. Instalación y ejecución (entorno original)

```bash
cd C:/Users/USUARIO/Documents/pfc2/tesis-tb-validacion-externa
env -u PYTHONPATH .venv/Scripts/python.exe entorno/verificar_entorno.py      # RTX 3060, versiones fijadas (requirements.lock)
env -u PYTHONPATH .venv/Scripts/python.exe -m pytest -q                     # 109 pruebas
env -u PYTHONPATH .venv/Scripts/python.exe -m src.datos.verificar_descarga  # integridad de TBX11K
env -u PYTHONPATH .venv/Scripts/python.exe -m src.datos.particion --verificar
env -u PYTHONPATH .venv/Scripts/python.exe -m src.modelos.congelar --verificar
# Auditoría pre-OE2 (solo lectura, datos de desarrollo):
env -u PYTHONPATH .venv/Scripts/python.exe auditoria_pre_oe2/scripts/verificar_congelamiento.py
env -u PYTHONPATH .venv/Scripts/python.exe auditoria_pre_oe2/scripts/conciliar_datos.py
env -u PYTHONPATH .venv/Scripts/python.exe auditoria_pre_oe2/scripts/auditar_oe1.py
env -u PYTHONPATH .venv/Scripts/python.exe auditoria_pre_oe2/scripts/controles_desarrollo.py      # GPU
env -u PYTHONPATH .venv/Scripts/python.exe auditoria_pre_oe2/scripts/controles_oclusion.py        # GPU
env -u PYTHONPATH .venv-onnx/Scripts/python.exe auditoria_pre_oe2/scripts/paridad_onnx.py         # CPU, ~10 min
env -u PYTHONPATH .venv/Scripts/python.exe auditoria_pre_oe2/scripts/verificar_potencia.py
```

`PYTHONPATH` debe estar vacío. Nota: `python -m src.datos.auditoria --check` reescribe la fecha de `registros/auditoria_recuentos.json` (N05); si se ejecuta, conviene restaurar el archivo con `git checkout`.

**Niveles de reproducibilidad (O43):**
1. **Documentación reproducible:** código, configuraciones, semillas, registros y hashes versionados.
2. **Reproducción técnica controlada:** hecha en esta auditoría en el entorno original. Selección, umbrales y AUC de desarrollo reproducidos; reinferencia idéntica en el AUC.
3. **Reproducción independiente:** **no realizada**. Requeriría otro equipo u otro hardware y repetir el pipeline.

## 3. Matriz requisitos–pruebas (resumen)

| Requisito | Prueba o verificación |
|---|---|
| Integridad de TBX11K | `verificar_descarga` (SHA del manifiesto), `test_descarga.py` |
| Mapeo de clases y recuentos | `test_mapeo.py`, `auditoria --check` |
| Duplicados y resolución entre particiones | `test_duplicados.py`, `test_revision_duplicados.py`, `conciliar_datos.py` |
| Partición congelada | `test_particion.py`, `particion --verificar`, `test_particion_recuentos_tabla_congelada` |
| Bloqueo de los conjuntos reservados | `test_preprocesamiento.py::test_bloqueo_prueba_interna`, `test_ningun_codigo_ni_prueba_abre_conjuntos_reservados` |
| Preprocesamiento | `test_preprocesamiento.py` |
| Entrenamiento (rejilla, semillas) | `test_entrenamiento.py`, `test_ficha_27_ejecuciones_completa` |
| Regla de selección | `test_seleccion.py`, `test_seleccion_criterio3_*`, `test_seleccion_real_*` |
| Umbrales τ y τ′ | `test_umbrales.py`, `test_tau_reproduce_*`, `test_comparacion_con_tau_*` |
| Congelamiento | `test_congelar.py`, `congelar --verificar`, `verificar_congelamiento.py` |
| Métricas, DeLong, Wilson, bootstrap, calibración, Holm | `test_metricas.py`, `test_delong.py`, `test_auditoria_estadistica.py` |
| DICOM y desidentificación | `test_dicom.py`, `test_dicom_truncado_falla` |
| Prototipo local | `test_prototipo.py`, `test_archivo_corrupto_*`, `test_archivo_vacio_*` |
| Prototipo web | 15 pruebas `vitest` (paridad de preprocesamiento), e2e Playwright (registro previo) |
| Fases futuras (piloto y ámbitos) | `test_preparacion_futura.py` |
