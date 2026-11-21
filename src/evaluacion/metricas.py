"""Paso 4.1: medidas en el umbral con IC de Wilson (Newcombe, 1998a), exactitud, matriz de confusión y Brier."""
from __future__ import annotations

import math

import numpy as np
from scipy.stats import norm


def wilson(k: int, n: int, nivel: float = 0.95) -> tuple[float, float, float]:
    """Proporción k/n con su IC de Wilson."""
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    z = norm.ppf(1 - (1 - nivel) / 2)
    p = k / n
    den = 1 + z ** 2 / n
    centro = (p + z ** 2 / (2 * n)) / den
    semi = z * math.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / den
    return p, max(0.0, centro - semi), min(1.0, centro + semi)


def matriz_confusion(y: np.ndarray, s: np.ndarray, umbral: float) -> dict[str, int]:
    y = np.asarray(y).astype(int)
    pred = (np.asarray(s) >= umbral).astype(int)
    return {"vp": int(((pred == 1) & (y == 1)).sum()), "fn": int(((pred == 0) & (y == 1)).sum()),
            "vn": int(((pred == 0) & (y == 0)).sum()), "fp": int(((pred == 1) & (y == 0)).sum())}


def medidas_en_umbral(y, s, umbral: float, nivel: float = 0.95) -> dict:
    """Sensibilidad, especificidad, VPP, VPN y exactitud con IC de Wilson; F1 puntual; matriz."""
    m = matriz_confusion(y, s, umbral)
    vp, fn, vn, fp = m["vp"], m["fn"], m["vn"], m["fp"]
    out = {"umbral": umbral, **m}
    for nombre, k, n in (("sensibilidad", vp, vp + fn), ("especificidad", vn, vn + fp),
                         ("vpp", vp, vp + fp), ("vpn", vn, vn + fn),
                         ("exactitud", vp + vn, vp + vn + fp + fn)):
        p, li, ls = wilson(k, n, nivel)
        out[nombre], out[f"{nombre}_li"], out[f"{nombre}_ls"] = p, li, ls
    out["f1"] = 2 * vp / (2 * vp + fp + fn) if (2 * vp + fp + fn) else float("nan")
    return out


def brier(y, s) -> float:
    y, s = np.asarray(y, float), np.asarray(s, float)
    return float(np.mean((s - y) ** 2))
