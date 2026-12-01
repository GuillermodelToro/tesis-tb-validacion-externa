"""Paso 4.1: contrastes HE1 y HE2 (Cap. III). Escritos y probados, **no se ejecutan**:
necesitan los datos del HNERM (fase 5 en adelante)."""
from __future__ import annotations

import math

import numpy as np
from scipy.stats import chi2_contingency, fisher_exact, norm

from src.evaluacion.metricas import wilson


def he1_z_unilateral(auc_i: float, var_i: float, auc_e: float, var_e: float, alfa: float = 0.05) -> dict:
    """H0: AUCe ≥ AUCi; H1: AUCe < AUCi. Varianzas de DeLong sumadas (muestras independientes)."""
    if var_i + var_e <= 0:
        # Auditoría pre-OE2 (O33): varianzas nulas (AUC = 1 en ambos ámbitos) → no estimable.
        return {"z": float("nan"), "p_unilateral": float("nan"), "rechaza_h0": False, "estimable": False}
    z = (auc_i - auc_e) / math.sqrt(var_i + var_e)
    p = float(norm.sf(z))
    return {"z": z, "p_unilateral": p, "rechaza_h0": bool(z > norm.ppf(1 - alfa)), "estimable": True}


def newcombe_diferencia(k1: int, n1: int, k2: int, n2: int, nivel: float = 0.95) -> dict:
    """IC de la diferencia p1 − p2 para proporciones independientes (Newcombe, 1998b, método 10)."""
    p1, l1, u1 = wilson(k1, n1, nivel)
    p2, l2, u2 = wilson(k2, n2, nivel)
    d = p1 - p2
    return {"diferencia": d,
            "li": d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2),
            "ls": d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)}


def comparar_proporciones(k1: int, n1: int, k2: int, n2: int) -> dict:
    """Chi cuadrado de homogeneidad, o Fisher si alguna frecuencia esperada es < 5."""
    tabla = np.array([[k1, n1 - k1], [k2, n2 - k2]])
    chi2, p, _, esperadas = chi2_contingency(tabla, correction=False)
    if (esperadas < 5).any():
        _, p = fisher_exact(tabla)
        return {"prueba": "fisher", "p": float(p)}
    return {"prueba": "chi2", "estadistico": float(chi2), "p": float(p)}


def holm(ps: dict[str, float], alfa: float = 0.05) -> dict[str, dict]:
    """Corrección de Holm (1979): p ajustados y decisión con α familiar."""
    orden = sorted(ps, key=ps.get)
    m, ajustado, previo = len(ps), {}, 0.0
    for k, clave in enumerate(orden):
        previo = max(previo, min(1.0, (m - k) * ps[clave]))
        ajustado[clave] = previo
    return {c: {"p": ps[c], "p_ajustado": ajustado[c], "rechaza_h0": ajustado[c] <= alfa} for c in ps}
