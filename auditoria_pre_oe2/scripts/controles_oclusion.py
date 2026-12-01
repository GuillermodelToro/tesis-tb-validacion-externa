"""Auditoría pre-OE2 (O23, M11): variantes de oclusión para interpretar el colapso observado al
enmascarar el marco exterior. SOLO validación de desarrollo; copias en memoria; modelo principal
cargado tras verificar SHA-256. Exploratorio: no demuestra ni descarta atajos.
Salida: auditoria_pre_oe2/evidencias/controles_oclusion.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageFilter

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from sklearn.metrics import roc_auc_score  # noqa: E402

from src.comun import cargar_config, sha256_archivo  # noqa: E402
from src.datos.preprocesamiento import cargar_muestras, transformacion  # noqa: E402
from src.modelos.entrenar import construir_modelo  # noqa: E402

reg = json.loads((RAIZ / "registros/registro_congelamiento.json").read_text(encoding="utf-8"))
tau = reg["umbrales"]["tau"]
info = reg["modelo"]
assert sha256_archivo(RAIZ / info["archivo"]) == info["sha256_pesos"]
mod = construir_modelo(info["arquitectura"], None)
mod.load_state_dict(torch.load(RAIZ / info["archivo"], map_location="cpu", weights_only=True))
disp = torch.device("cuda")
mod = mod.to(disp).eval()
tf = transformacion(cargar_config("entrenamiento"), entrenamiento=False)
muestras = cargar_muestras("validacion_desarrollo")
y = np.array([m.y for m in muestras])
grises = []
for m in muestras:
    with Image.open(m.ruta) as im:
        grises.append(np.asarray(im.convert("L")).copy())
L = 512


def marco(a, f, valor):
    b = int(f * L)
    o = a.copy()
    o[:b], o[-b:], o[:, :b], o[:, -b:] = valor, valor, valor, valor
    return o


def caja_central(a, lado, valor):
    o = a.copy()
    i = (L - lado) // 2
    o[i:i + lado, i:i + lado] = valor
    return o


def banda_superior(a, f, valor):
    o = a.copy()
    o[: int(f * L)] = valor
    return o


def marco_desenfocado(a, f):
    b = int(f * L)
    bl = np.asarray(Image.fromarray(a).filter(ImageFilter.GaussianBlur(12)))
    o = bl.copy()
    o[b:-b, b:-b] = a[b:-b, b:-b]
    return o


def ruido_central(a, lado, rng):
    o = a.copy()
    i = (L - lado) // 2
    o[i:i + lado, i:i + lado] = rng.integers(0, 256, (lado, lado), dtype=np.uint8)
    return o


lado19 = int(round(L * np.sqrt(1 - 0.9 ** 2)))   # misma área que un marco del 5 % (19 %)
rng = np.random.default_rng(2027)
variantes = {
    "original": lambda a: a,
    "marco_05_mediana": lambda a: marco(a, 0.05, np.median(a)),
    "marco_05_negro": lambda a: marco(a, 0.05, 0),
    "marco_10_negro": lambda a: marco(a, 0.10, 0),
    "marco_05_desenfocado": lambda a: marco_desenfocado(a, 0.05),
    "banda_superior_10_mediana": lambda a: banda_superior(a, 0.10, np.median(a)),
    "caja_central_19pct_mediana": lambda a: caja_central(a, lado19, np.median(a)),
    "caja_central_19pct_ruido": lambda a: ruido_central(a, lado19, rng),
}


@torch.no_grad()
def inferir(arrs, lote=32, amp=True):
    out = []
    for i in range(0, len(arrs), lote):
        x = torch.stack([tf(Image.fromarray(np.asarray(a, dtype=np.uint8))) for a in arrs[i:i + lote]]).to(disp)
        with torch.autocast(device_type="cuda", dtype=torch.float16, enabled=amp):
            out.append(torch.sigmoid(mod(x).squeeze(1).float()).cpu().numpy())
    return np.concatenate(out)


res = {"conjunto": "validacion_desarrollo", "n": len(y), "lado_caja_19pct": lado19, "variantes": {}}
for nombre, fn in variantes.items():
    arrs = [fn(a) for a in grises]
    s = inferir(arrs)
    n_nan = int(np.isnan(s).sum())
    modo = "amp"
    if n_nan:                       # AMP desborda (fp16) en entradas fuera de distribución: se repite en FP32
        s = inferir(arrs, amp=False)
        modo = "fp32 (AMP produjo NaN)"
    res["variantes"][nombre] = {"modo": modo, "nan_amp": n_nan,"auc": round(float(roc_auc_score(y, s)), 4),
                                "sens_tau": round(float((s[y == 1] >= tau).mean()), 3),
                                "esp_tau": round(float((s[y == 0] < tau).mean()), 4),
                                "mediana_pos": round(float(np.median(s[y == 1])), 4),
                                "mediana_neg": round(float(np.median(s[y == 0])), 4)}
    print(nombre, res["variantes"][nombre], flush=True)
(RAIZ / "auditoria_pre_oe2/evidencias/controles_oclusion.json").write_bytes(
    (json.dumps(res, ensure_ascii=False, indent=1) + "\n").encode())
