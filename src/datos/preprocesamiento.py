"""Paso 2.1: preprocesamiento y cargador de datos.

- Escala de grises replicada en 3 canales, 512 × 512, normalización de ImageNet.
- Aumento de datos **solo en el entrenamiento**: rotación ±10°, escala 0,9–1,1, traslación 5 %,
  brillo y contraste ±10 %. Sin volteo.
- Muestreo ponderado con reemplazo para equilibrar las clases en el entrenamiento.
- `prueba_interna` y `latente_interna` solo se abren con `permitir_prueba_interna=True`
  (en línea de comandos, la bandera `--permitir-prueba-interna`, que solo usa el paso 4.2).
"""
from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler
from torchvision import transforms as T

from src.comun import cargar_config, ruta
from src.datos.auditoria import leer_ficha, ruta_imagen

CONJUNTOS_PROTEGIDOS = {"prueba_interna", "latente_interna"}


class PruebaInternaBloqueada(PermissionError):
    """Intento de abrir la prueba interna antes del paso 4.2."""


@dataclass(frozen=True)
class Muestra:
    id: str
    ruta: Path
    y: int


# ---------------------------------------------------------------- transformaciones
class ReplicarCanales:
    """Gris (1, H, W) → (3, H, W). Clase de módulo para que se pueda serializar (spawn en Windows)."""

    def __call__(self, x: torch.Tensor) -> torch.Tensor:
        return x.repeat(3, 1, 1)


def transformacion(cfg_e: dict, entrenamiento: bool) -> T.Compose:
    n, a, lado = cfg_e["normalizacion"], cfg_e["aumento"], cfg_e["entrada"]
    pasos: list = [T.Resize((lado, lado), interpolation=T.InterpolationMode.BILINEAR)]
    if entrenamiento:
        pasos += [
            T.RandomAffine(degrees=a["rotacion_grados"], translate=(a["traslacion"], a["traslacion"]),
                           scale=tuple(a["escala"]), interpolation=T.InterpolationMode.BILINEAR),
            T.ColorJitter(brightness=a["brillo"], contrast=a["contraste"]),
        ]
    pasos += [T.ToTensor(), ReplicarCanales(),
              T.Normalize(n["media"], n["desviacion"])]
    return T.Compose(pasos)


class RadiografiasTB(Dataset):
    def __init__(self, muestras: list[Muestra], tf: T.Compose):
        self.muestras, self.tf = muestras, tf

    def __len__(self):
        return len(self.muestras)

    def __getitem__(self, i):
        m = self.muestras[i]
        with Image.open(m.ruta) as im:
            x = self.tf(im.convert("L"))
        return x, torch.tensor(m.y, dtype=torch.float32), i


# ---------------------------------------------------------------- conjuntos
def cargar_muestras(conjunto: str, permitir_prueba_interna: bool = False) -> list[Muestra]:
    if conjunto in CONJUNTOS_PROTEGIDOS and not permitir_prueba_interna:
        raise PruebaInternaBloqueada(
            f"«{conjunto}» está bloqueado hasta el paso 4.2. Hace falta --permitir-prueba-interna.")
    cfg = cargar_config("datos")
    raiz = ruta(cfg["rutas"]["raiz_tbx11k"])
    asign = {r["id"]: r["conjunto"] for r in csv.DictReader(
        open(ruta(cfg["particion"]["salida"]), encoding="utf-8", newline=""))}
    ficha = {f["id_imagen"]: f for f in leer_ficha(ruta(cfg["auditoria"]["ficha"]))}
    out = []
    for i in sorted(k for k, c in asign.items() if c == conjunto):
        f = ficha[i]
        y = 0 if f["categoria_publicada"] == "latente" else int(f["clase_estudio"])
        out.append(Muestra(i, raiz / ruta_imagen(f, cfg["auditoria"]), y))
    if not out:
        raise ValueError(f"Conjunto vacío o desconocido: {conjunto}")
    return out


def muestreador_balanceado(ys: list[int], generador: torch.Generator) -> WeightedRandomSampler:
    ys_t = torch.tensor(ys)
    conteo = torch.bincount(ys_t, minlength=2).float()
    pesos = (1.0 / conteo)[ys_t]
    return WeightedRandomSampler(pesos.double(), num_samples=len(ys), replacement=True,
                                 generator=generador)


def semilla_worker(worker_id: int) -> None:
    s = torch.initial_seed() % 2 ** 32
    np.random.seed(s)
    random.seed(s)


def cargador(muestras: list[Muestra], cfg_e: dict, entrenamiento: bool, semilla: int,
             num_workers: int | None = None) -> DataLoader:
    g = torch.Generator().manual_seed(semilla)
    ds = RadiografiasTB(muestras, transformacion(cfg_e, entrenamiento))
    nw = cfg_e["num_workers"] if num_workers is None else num_workers
    lote = cfg_e["tam_lote"]
    return DataLoader(
        ds, batch_size=lote,
        sampler=muestreador_balanceado([m.y for m in muestras], g) if entrenamiento else None,
        shuffle=False, num_workers=nw, worker_init_fn=semilla_worker, generator=g,
        pin_memory=torch.cuda.is_available(), persistent_workers=nw > 0, drop_last=False)
