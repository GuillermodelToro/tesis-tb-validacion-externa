# tesis-tb-validacion-externa

Código de la tesis «Desarrollo de un modelo de aprendizaje profundo basado en redes neuronales convolucionales para identificar radiografías de tórax compatibles con tuberculosis pulmonar activa y su validación externa retrospectiva en el Hospital Nacional Edgardo Rebagliati Martins, Lima» (USIL, 2026).

- Tesistas: William Jheampiere Pinedo Millones y Jair Florentino Saavedra García
- Asesor: Juan Orlando Salazar Campos

> **Herramienta de investigación. No emite diagnósticos.**
> Este repositorio **no contiene ni debe contener datos del HNERM.**

## Estructura (Cap. IV del informe)

```
configs/          datos, entrenamiento, seleccion, evaluacion (.yaml)
src/datos/        auditoria, duplicados, particion, preprocesamiento,
                  conversion_dicom, desidentificacion
src/modelos/      entrenar, seleccionar, congelar
src/evaluacion/   inferencia, metricas, delong, bootstrap,
                  contrastes, subgrupos, calibracion, gradcam
src/prototipo/    interfaz demostrativa (Gradio, solo 127.0.0.1)
tests/            pruebas unitarias y de integración
registros/        fichas (CSV), bitácoras, resúmenes SHA-256
entorno/          requirements, requirements.lock, informe_entorno
docs/             planes de desarrollo e implementación
```

Quedan fuera de Git: `data/`, `runs/`, `modelo_congelado/` y los pesos (`*.pt`).

## Plan
La especificación de cada paso está en [`docs/PLAN_DESARROLLO_HERMES_v1.3.md`](docs/PLAN_DESARROLLO_HERMES_v1.3.md) y el calendario en [`docs/PLAN_IMPLEMENTACION_v1.0.md`](docs/PLAN_IMPLEMENTACION_v1.0.md).

- Cada paso termina con su verificación en verde y un commit `paso X.Y: <título>`.
- Etiquetas de los hitos: `particion-congelada`, `modelo-congelado`, `prueba-interna-evaluada`.
- Semillas: partición 2026; entrenamiento 1, 2 y 3; bootstrap 2027.

## Entorno (paso 0.2)
Windows 11 nativo, RTX 3060, Python 3.13.16 con `uv`:

```bash
python -m uv venv --python 3.13.16 .venv
python -m uv pip install --python .venv/Scripts/python.exe --index-strategy unsafe-best-match -r entorno/requirements.txt
env -u PYTHONPATH .venv/Scripts/python.exe entorno/verificar_entorno.py   # debe terminar en "ENTORNO OK"
env -u PYTHONPATH .venv/Scripts/python.exe -m pytest -q
```

`PYTHONPATH` debe estar vacío: Hermes exporta su propio entorno, que contaminaría las versiones. `verificar_entorno.py` falla si lo detecta.

## Datos
TBX11K (Liu et al., 2024), licencia CC BY 4.0, https://mmcheng.net/tb. Se descarga a mano en `data/raw/`.
