# Informe del entorno (paso 0.2)

Generado por `python entorno/verificar_entorno.py --informe`.

## Sistema y GPU

- **SO:** `Windows 11 (10.0.26300)`
- **Driver NVIDIA:** `610.88`
- **CUDA de PyTorch:** `13.0`
- **cuDNN:** `92400`
- **torch.cuda.is_available():** `True`
- **torch.cuda.get_device_name(0):** `NVIDIA GeForce RTX 3060`
- **Multiplicación de matrices en GPU:** `OK`
- **Ejecutable de Python:** `C:\Users\USUARIO\Documents\pfc2\tesis-tb-validacion-externa\.venv\Scripts\python.exe`
- **Entorno aislado (sin rutas ajenas en sys.path):** `OK`

## Versiones (línea base del Cap. IV)

| Paquete | Esperada | Instalada | Estado |
|---|---|---|---|
| python | 3.13.16 | 3.13.16 | OK |
| torch | 2.14.1 | 2.14.1+cu130 | OK |
| torchvision | 0.29.1 | 0.29.1+cu130 | OK |
| numpy | 2.5.3 | 2.5.3 | OK |
| scipy | 1.18.1 | 1.18.1 | OK |
| scikit-learn | 1.9.1 | 1.9.1 | OK |
| statsmodels | 0.15.0 | 0.15.0 | OK |
| pandas | 3.0.6 | 3.0.6 | OK |
| pydicom | 3.0.2 | 3.0.2 | OK |
| Pillow | 12.3.0 | 12.3.0 | OK |
| ImageHash | 4.3.2 | 4.3.2 | OK |
| grad-cam | 1.5.7 | 1.5.7 | OK |
| matplotlib | 3.11.2 | 3.11.2 | OK |
| gradio | 6.29.0 | 6.29.0 | OK |

## Decisiones de entorno

- Windows 11 nativo, sin WSL (D-I1, plan v1.3).
- Wheel de PyTorch `+cu130` (índice https://download.pytorch.org/whl/cu130): existe para torch 2.14.1 / torchvision 0.29.1 / cp313 / win_amd64 y lo admite el driver instalado.
- Python 3.13.16 administrado por `uv`, separado del Python de Hermes.
- Hermes exporta `PYTHONPATH` con su propio entorno; los comandos del proyecto se ejecutan con `PYTHONPATH` vacío (`env -u PYTHONPATH .venv/Scripts/python.exe ...`). Este script falla si detecta rutas ajenas en `sys.path`.
- Versiones cambiadas respecto de la línea base: ninguna.
- Reproducibilidad: en GPU el resultado puede no ser idéntico bit a bit aun con semillas fijas y cuDNN determinista (paso 2.2).

## Entrenamiento (paso 2.2, piloto del 21/11/2026)
- **Lote 16 con AMP:** sin OOM en las tres arquitecturas. Memoria pico: ResNet50 3,89 GB, DenseNet121 5,37 GB y EfficientNet-B0 3,65 GB. **No hace falta** la acumulación 2 × 8.
- **Determinismo:** `cudnn.benchmark=False`, `cudnn.deterministic=True`, `use_deterministic_algorithms(True, warn_only=True)` y `CUBLAS_WORKSPACE_CONFIG=:4096:8`. El piloto no emitió advertencias de operaciones no deterministas. Cada `meta.json` registra las que aparezcan. Aun así, en la GPU el resultado puede no ser idéntico bit a bit.
- **DataLoader:** 4 workers persistentes (spawn) dan unas 137 img/s de carga, más que la GPU (50 a 87 img/s en entrenamiento). La GPU limita el ritmo.
