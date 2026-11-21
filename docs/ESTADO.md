# Estado del proyecto y cómo retomar

Última actualización: 03/11/2026, 01:45 (UTC−5). Último commit: `paso 1.4 (parcial): detectar duplicados; en espera de confirmación D-H4`.

## Avance
| Paso | Estado | Verificación |
|---|---|---|
| 0.1 Estructura del repositorio | ✅ | `pytest -q` (prueba de estructura) |
| 0.2 Entorno | ✅ | `entorno/verificar_entorno.py` → ENTORNO OK (RTX 3060, torch 2.14.1+cu130, 14/14 versiones) |
| 1.1 Obtener TBX11K | ✅ | `python -m src.datos.verificar_descarga` → OK; SHA del manifiesto `b4be7e5d9e5abdd485aa270cce2cf47609ba53ab4ecb312d68c023433d85f08c` |
| 1.2 Mapear clases | ✅ | `tests/test_mapeo.py`; ficha E con 8 400 filas |
| 1.3 Auditar recuentos | ✅ | `python -m src.datos.auditoria --check` → 0 (solo diferencias D-H5); 8 400 imágenes 512 × 512, 0 corruptas |
| 1.4 Duplicados | ✅ | `python -m src.datos.duplicados --aplicar` → 0; 0 grupos con más de una imagen incluida |
| 1.5 Partición (H2) | ✅ | `python -m src.datos.particion --verificar` → OK; etiqueta `particion-congelada` |
| 2.1 Preprocesamiento y cargador | ✅ | `tests/test_preprocesamiento.py` (incluye workers con spawn y bloqueo de la prueba interna) |
| 2.2 Entrenamiento y piloto | ✅ | `python -m src.modelos.entrenar --piloto` → sin OOM; `registros/estimacion_tiempo.md`: 20 h como máximo, de 8 a 14 h esperadas |
| 2.3 Las 27 ejecuciones | ⏸ lanzador listo | falta el paso humano: desactivar la suspensión y lanzar `python -m src.modelos.lanzar_rejilla` |
| 4.1 Métricas y DeLong | ✅ | `tests/test_metricas.py`, `tests/test_delong.py` (valores publicados) |
| 5.1 DICOM | ✅ | `tests/test_dicom.py` (solo `pydicom.data`) |
| 3.x, 4.2, 4.3, 5.2 | pendiente | — |

## Resultado del paso 1.4
193 pares confirmados en 178 grupos. Se eliminaron 190 imágenes: 175 de entrenamiento y 15 de validación, todas negativas. Elegibles tras la deduplicación:
- entrenamiento: 6 321 (496 positivas);
- prueba interna: 1 749 (164 positivas).

## Decisiones registradas (detalle en `docs/PLAN_DESARROLLO_HERMES_v1.4.md`)
- **D-I1:** Windows nativo.
- **D-I2:** ruta del repositorio.
- **D-I3:** GitHub privado `GuillermodelToro/tesis-tb-validacion-externa`.
- **D-I4:** aclaraciones v1.3.
- **D-I5:** respaldo en Drive.
- **D-H5:** tb1199 sin anotación → excluida.
- **D-H6:** copia a `data/raw/TBX11K`; el original queda en `Documents\pfc2\TBX11K\TBX11K`.
- **D-H7:** manifiesto SHA-256 en lugar del .zip.
- **D-H4 v1.4:** SSIM ≥ 0,99 automático + pre-revisión de Hermes (100 pares) + validación de los tesistas.
- **D-H9:** el mismo paciente cuenta como duplicado (mejor esfuerzo).
- **D-H10:** «dudoso» → `si`.
- **D-H8:** duplicados dentro de la prueba interna → se conserva el menor id. La prueba interna queda en unas 1 756 imágenes; las positivas siguen siendo 164.

## Cómo retomar
```bash
cd C:/Users/USUARIO/Documents/pfc2/tesis-tb-validacion-externa
env -u PYTHONPATH .venv/Scripts/python.exe entorno/verificar_entorno.py
env -u PYTHONPATH .venv/Scripts/python.exe -m pytest -q          # 62 pruebas
env -u PYTHONPATH .venv/Scripts/python.exe -m src.datos.verificar_descarga
```
`PYTHONPATH` debe estar vacío: Hermes exporta su propio entorno.

## Respaldos
- **GitHub:** todo el código, `registros/` (sin mosaicos) y `docs/`.
- **Drive:** carpeta «Tesis TB - respaldos» (`1KLO708DEb3fx3cuF61DXbchx5xihw3og`), con `entorno/` y `registros/`.
- **Disco local:** `data/raw/TBX11K` (copia) y `Documents\pfc2\TBX11K\TBX11K` (original).

## Partición congelada (H2)
| Conjunto | n | Positivas |
|---|---|---|
| entrenamiento | 5 056 | 396 |
| validacion_desarrollo | 1 265 | 100 |
| prueba_interna | 1 749 | 164 |
| latente_interna | 36 | — |

SHA-256 de `particion.csv`: `6adf0ffd1a0e35a8ce8ce496c4041573790a87379b9858f42b6b7ca5478eee16`.
