"""Paso 0.2: verifica el entorno (GPU, CUDA y versiones de la línea base del Cap. IV).

Uso:  python entorno/verificar_entorno.py [--informe]
Sale con código 0 solo si la GPU está disponible y todas las versiones coinciden.
"""
from __future__ import annotations

import argparse
import importlib.metadata as md
import platform
import subprocess
import sys
from pathlib import Path

LINEA_BASE = {
    "python": "3.13.16",
    "torch": "2.14.1",
    "torchvision": "0.29.1",
    "numpy": "2.5.3",
    "scipy": "1.18.1",
    "scikit-learn": "1.9.1",
    "statsmodels": "0.15.0",
    "pandas": "3.0.6",
    "pydicom": "3.0.2",
    "Pillow": "12.3.0",
    "ImageHash": "4.3.2",
    "grad-cam": "1.5.7",
    "matplotlib": "3.11.2",
    "gradio": "6.29.0",
}
GPU_ESPERADA = "RTX 3060"


def version_instalada(paquete: str) -> str:
    if paquete == "python":
        return platform.python_version()
    try:
        return md.version(paquete)
    except md.PackageNotFoundError:
        return "NO INSTALADO"


def driver_nvidia() -> str:
    try:
        salida = subprocess.run(
            ["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=30, check=True,
        )
        return salida.stdout.strip()
    except Exception as exc:  # noqa: BLE001
        return f"no disponible ({exc})"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--informe", action="store_true",
                    help="escribe entorno/informe_entorno.md")
    args = ap.parse_args()

    # Aislamiento: ningún paquete puede venir de fuera del entorno del proyecto
    # (p. ej. un PYTHONPATH heredado de otra herramienta).
    prefijos = {Path(sys.prefix).resolve(), Path(sys.base_prefix).resolve()}
    ajenas = [p for p in sys.path if p and Path(p).exists()
              and not any(Path(p).resolve().is_relative_to(x) for x in prefijos)
              and Path(p).resolve() != Path(__file__).resolve().parent]
    aislado = not ajenas

    import torch

    ok = aislado
    filas = []
    for paquete, esperada in LINEA_BASE.items():
        instalada = version_instalada(paquete)
        # torch y torchvision traen sufijo local (+cu130); se compara la versión pública
        coincide = instalada.split("+")[0] == esperada
        ok &= coincide
        filas.append((paquete, esperada, instalada, "OK" if coincide else "DIFIERE"))

    cuda_ok = torch.cuda.is_available()
    nombre_gpu = torch.cuda.get_device_name(0) if cuda_ok else "sin GPU"
    matmul_ok = False
    if cuda_ok:
        a = torch.randn(1024, 1024, device="cuda")
        b = torch.randn(1024, 1024, device="cuda")
        c = a @ b
        torch.cuda.synchronize()
        ref = (a.cpu().double() @ b.cpu().double()).float()
        matmul_ok = torch.allclose(c.cpu(), ref, rtol=1e-2, atol=1e-2)
    gpu_ok = cuda_ok and matmul_ok and GPU_ESPERADA in nombre_gpu
    ok &= gpu_ok

    datos = {
        "SO": f"{platform.system()} {platform.release()} ({platform.version()})",
        "Driver NVIDIA": driver_nvidia(),
        "CUDA de PyTorch": torch.version.cuda,
        "cuDNN": torch.backends.cudnn.version(),
        "torch.cuda.is_available()": cuda_ok,
        "torch.cuda.get_device_name(0)": nombre_gpu,
        "Multiplicación de matrices en GPU": "OK" if matmul_ok else "FALLA",
        "Ejecutable de Python": sys.executable,
        "Entorno aislado (sin rutas ajenas en sys.path)": "OK" if aislado else f"FALLA: {ajenas}",
    }

    for k, v in datos.items():
        print(f"{k}: {v}")
    print()
    for p, e, i, est in filas:
        print(f"{p:<14} esperada {e:<9} instalada {i:<16} {est}")
    print()
    print("GPU disponible:", "SÍ" if gpu_ok else "NO", f"({nombre_gpu})")
    print("RESULTADO:", "ENTORNO OK" if ok else "ENTORNO CON DIFERENCIAS")

    if args.informe:
        ruta = Path(__file__).with_name("informe_entorno.md")
        lineas = ["# Informe del entorno (paso 0.2)", "",
                  "Generado por `python entorno/verificar_entorno.py --informe`.", "",
                  "## Sistema y GPU", ""]
        lineas += [f"- **{k}:** `{v}`" for k, v in datos.items()]
        lineas += ["", "## Versiones (línea base del Cap. IV)", "",
                   "| Paquete | Esperada | Instalada | Estado |", "|---|---|---|---|"]
        lineas += [f"| {p} | {e} | {i} | {est} |" for p, e, i, est in filas]
        lineas += ["", "## Decisiones de entorno", "",
                   "- Windows 11 nativo, sin WSL (D-I1, plan v1.3).",
                   "- Wheel de PyTorch `+cu130` (índice https://download.pytorch.org/whl/cu130): "
                   "existe para torch 2.14.1 / torchvision 0.29.1 / cp313 / win_amd64 y lo admite el driver instalado.",
                   "- Python 3.13.16 administrado por `uv`, separado del Python de Hermes.",
                   "- Hermes exporta `PYTHONPATH` con su propio entorno; los comandos del proyecto se ejecutan "
                   "con `PYTHONPATH` vacío (`env -u PYTHONPATH .venv/Scripts/python.exe ...`). "
                   "Este script falla si detecta rutas ajenas en `sys.path`.",
                   "- Versiones cambiadas respecto de la línea base: "
                   + ("ninguna." if all(f[3] == "OK" for f in filas) else "ver tabla (DIFIERE)."),
                   "- Reproducibilidad: en GPU el resultado puede no ser idéntico bit a bit aun con "
                   "semillas fijas y cuDNN determinista (paso 2.2).", ""]
        ruta.write_text("\n".join(lineas), encoding="utf-8")
        print(f"Informe escrito en {ruta}")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
