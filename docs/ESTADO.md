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
| 1.4 Duplicados | ⏸ **detenido** | `python -m src.datos.revision_duplicados` → código 4 (38 pares por validar) |
| 1.5 en adelante | pendiente | — |

## Pendiente para los tesistas (bloquea 1.4)
En `registros/duplicados_candidatos.csv`, filtren `origen_decision = pendiente_tesista` (38 filas: 2 «si» y 36 «dudoso» de Hermes). Abran el `mosaico` de cada fila y escriban `si` o `no` en `confirmado`. Criterio (D-H9): `si` si es la misma imagen **o el mismo paciente**; ayuda que coincidan marcas, clips, placas o el hábito corporal. Guarden como CSV UTF-8 con comas y luego ejecuten:

```bash
env -u PYTHONPATH .venv/Scripts/python.exe -m src.datos.duplicados --aplicar
```

Estado actual del resto: 126 exactos (si), 29 por SSIM ≥ 0,99 (si), 62 «no» de Hermes y 2 585 en «no» por regla v1.4. Después viene el paso 1.5 y el hito H2.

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
- **D-H8:** duplicados dentro de la prueba interna → se conserva el menor id. La prueba interna queda en unas 1 756 imágenes; las positivas siguen siendo 164.

## Cómo retomar
```bash
cd C:/Users/USUARIO/Documents/pfc2/tesis-tb-validacion-externa
env -u PYTHONPATH .venv/Scripts/python.exe entorno/verificar_entorno.py
env -u PYTHONPATH .venv/Scripts/python.exe -m pytest -q          # 23 pruebas
env -u PYTHONPATH .venv/Scripts/python.exe -m src.datos.verificar_descarga
```
`PYTHONPATH` debe estar vacío: Hermes exporta su propio entorno.

## Respaldos
- **GitHub:** todo el código, `registros/` (sin mosaicos) y `docs/`.
- **Drive:** carpeta «Tesis TB - respaldos» (`1KLO708DEb3fx3cuF61DXbchx5xihw3og`), con `entorno/` y `registros/`.
- **Disco local:** `data/raw/TBX11K` (copia) y `Documents\pfc2\TBX11K\TBX11K` (original).
