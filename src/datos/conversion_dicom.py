"""Paso 5.1: conversión determinista de DICOM a PNG de 512 × 512 (Cap. III).

Orden fijo:
1. lee con pydicom los datos de píxeles (primer cuadro si hay varios);
2. aplica la tabla de transformación de la modalidad (Modality LUT o Rescale Slope/Intercept);
3. aplica la de visualización (VOI LUT o Window Center/Width) cuando existe; si no existe,
   reescala con el mínimo y el máximo de la imagen;
4. si la interpretación fotométrica es MONOCHROME1, invierte la escala;
5. pasa a 8 bits;
6. rellena con negro (0) hasta formar un cuadrado, centrado;
7. redimensiona a 512 × 512 con interpolación bilineal.

No hay ecualización ni ningún ajuste aprendido de los datos. Los parámetros están en
`configs/datos.yaml` (sección `dicom`) y su commit se registra en el congelamiento (paso 3.3).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pydicom
from PIL import Image
from pydicom.pixels import apply_modality_lut, apply_voi_lut

from src.comun import cargar_config

PARAMETROS_POR_DEFECTO = {"lado": 512, "relleno": 0, "interpolacion": "bilineal"}


def a_8_bits(x: np.ndarray) -> np.ndarray:
    x = x.astype(np.float64)
    lo, hi = float(np.min(x)), float(np.max(x))
    if hi <= lo:
        return np.zeros(x.shape, dtype=np.uint8)
    return np.clip(np.round((x - lo) / (hi - lo) * 255.0), 0, 255).astype(np.uint8)


def rellenar_cuadrado(x: np.ndarray, valor: int = 0) -> np.ndarray:
    h, w = x.shape
    lado = max(h, w)
    out = np.full((lado, lado), valor, dtype=x.dtype)
    y0, x0 = (lado - h) // 2, (lado - w) // 2
    out[y0:y0 + h, x0:x0 + w] = x
    return out


def dicom_a_matriz(ds: pydicom.Dataset, parametros: dict | None = None) -> np.ndarray:
    p = {**PARAMETROS_POR_DEFECTO, **(parametros or {})}
    px = ds.pixel_array
    if px.ndim == 3 and ds.get("SamplesPerPixel", 1) == 1:     # varios cuadros
        px = px[0]
    if ds.get("SamplesPerPixel", 1) != 1:
        raise ValueError(f"Se esperaba una imagen en escala de grises, SamplesPerPixel={ds.SamplesPerPixel}")
    x = apply_modality_lut(px, ds)
    tiene_voi = "VOILUTSequence" in ds or "WindowCenter" in ds
    if tiene_voi:
        x = apply_voi_lut(x, ds, index=0)
    x8 = a_8_bits(x)
    if str(ds.get("PhotometricInterpretation", "")).upper() == "MONOCHROME1":
        x8 = 255 - x8
    cuadrada = rellenar_cuadrado(x8, p["relleno"])
    im = Image.fromarray(cuadrada).resize((p["lado"], p["lado"]), Image.BILINEAR)
    return np.asarray(im, dtype=np.uint8)


def convertir(origen: Path, destino: Path, parametros: dict | None = None) -> Path:
    ds = pydicom.dcmread(origen)
    Image.fromarray(dicom_a_matriz(ds, parametros)).save(destino)
    return destino


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("origen", type=Path)
    ap.add_argument("destino", type=Path)
    a = ap.parse_args(argv)
    convertir(a.origen, a.destino, cargar_config("datos").get("dicom"))
    print(f"Escrito {a.destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
