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
| 1.4 Duplicados | ⏸ **detenido** | `python -m src.datos.duplicados` → código 4 (esperando D-H4) |
| 1.5 en adelante | pendiente | — |

## Decisión pendiente (bloquea 1.4)
`registros/duplicados_candidatos.csv` tiene 2 840 pares:
- **126 exactos por SHA-256**, ya confirmados (`si`);
- **2 714 casi duplicados por pHash** (Hamming ≤ 5), casi todos falsos positivos.

La planilla está ordenada por `correlacion`, una ayuda para revisar que no decide nada: hay 27 pares con correlación ≥ 0,995 y 116 con ≥ 0,95. Falta que los tesistas elijan:
1. **(Recomendado)** revisar solo los 116 pares con correlación ≥ 0,95 y dejar el resto en «no» por regla escrita. Es una enmienda a D-H4 y pasaría a ser el plan **v1.4**.
2. Revisar los 2 714 pares uno por uno.
3. Otro criterio.

Mientras no se decida, los tesistas completan la columna `confirmado` (`si`/`no`) con ayuda de los mosaicos de `registros/duplicados_mosaicos/`. Esos mosaicos no están en Git: se regeneran con `python -m src.datos.duplicados`, y esa corrida se niega a sobrescribir si ya hay confirmaciones. Después se ejecuta:

```bash
env -u PYTHONPATH .venv/Scripts/python.exe -m src.datos.duplicados --aplicar
```

Luego viene el paso 1.5 (partición 80/20 con semilla 2026) y la etiqueta `particion-congelada` (H2).

## Decisiones registradas (detalle en `docs/PLAN_DESARROLLO_HERMES_v1.3.md`)
- **D-I1:** Windows nativo.
- **D-I2:** ruta del repositorio.
- **D-I3:** GitHub privado `GuillermodelToro/tesis-tb-validacion-externa`.
- **D-I4:** aclaraciones v1.3.
- **D-I5:** respaldo en Drive.
- **D-H5:** tb1199 sin anotación → excluida.
- **D-H6:** copia a `data/raw/TBX11K`; el original queda en `Documents\pfc2\TBX11K\TBX11K`.
- **D-H7:** manifiesto SHA-256 en lugar del .zip.
- **D-H8:** duplicados dentro de la prueba interna → se conserva el menor id. La prueba interna queda en unas 1 756 imágenes; las positivas siguen siendo 164.

## Cómo retomar
```bash
cd C:/Users/USUARIO/Documents/pfc2/tesis-tb-validacion-externa
env -u PYTHONPATH .venv/Scripts/python.exe entorno/verificar_entorno.py
env -u PYTHONPATH .venv/Scripts/python.exe -m pytest -q          # 20 pruebas
env -u PYTHONPATH .venv/Scripts/python.exe -m src.datos.verificar_descarga
```
`PYTHONPATH` debe estar vacío: Hermes exporta su propio entorno.

## Respaldos
- **GitHub:** todo el código, `registros/` (sin mosaicos) y `docs/`.
- **Drive:** carpeta «Tesis TB - respaldos» (`1KLO708DEb3fx3cuF61DXbchx5xihw3og`), con `entorno/` y `registros/`.
- **Disco local:** `data/raw/TBX11K` (copia) y `Documents\pfc2\TBX11K\TBX11K` (original).
