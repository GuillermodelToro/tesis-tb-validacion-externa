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
| 2.3 Las 27 ejecuciones | ✅ | `lanzar_rejilla --estado` → 27/27; todas del commit `7d2e1cd` |
| 3.1 Selección | ✅ | EfficientNet-B0 (desempate por parámetros) |
| 3.2 Umbrales | ✅ | τ = 0,8988; τ′ = 0,0519 |
| 3.3 Congelamiento | ⏸ | esperando D-H11 |
| 4.1 Métricas y DeLong | ✅ | `tests/test_metricas.py`, `tests/test_delong.py` (valores publicados) |
| 5.1 DICOM | ✅ | `tests/test_dicom.py` (solo `pydicom.data`) |
| 4.2, 4.3, 5.2 | pendiente (después de H3) | — |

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

## Observación antes del congelamiento (22/11/2026). Decisión pendiente (D-H11)
- **Techo de AUC:** las 27 ejecuciones dan AUC de validación entre 0,978 y 0,99997. Con la tasa elegida, las tres arquitecturas superan 0,9996 y todas tienen sens@esp70 = 1,0.
- **Selección:** la regla se resolvió en su último criterio, el menor número de parámetros. DenseNet121 y EfficientNet-B0 difieren en 0,00015 de AUC (< 0,005) y en 0 de sensibilidad (< 0,01). Ganó **EfficientNet-B0** (`efficientnet_b0_1e-04_1`, semilla mediana). Secundarios: `densenet121_1e-04_3` y `resnet50_1e-04_3`.
- **τ (mayor umbral con sensibilidad ≥ 0,90) = 0,8988:** da sensibilidad 0,90 y especificidad 1,00 en validación, y deja fuera 10 de 100 positivos. Cualquier umbral entre 0,34 y 0,63 daría sensibilidad 0,96 con especificidad 1,00. **τ′ (Youden) = 0,0519:** sensibilidad 1,00 y especificidad 0,99.
- Es la consecuencia literal de la regla preestablecida (Tabla 9). Hermes **no congela** hasta que los tesistas elijan una opción:
  1. congelar tal cual (recomendado; mantiene el protocolo y la observación se comenta con el asesor en H3);
  2. consultar antes al asesor;
  3. cambiar la regla de τ, que quedaría registrado como desviación.
