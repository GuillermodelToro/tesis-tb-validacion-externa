"""Auditoría pre-OE2 (O21, M14): utilidades PREPARADAS para fases futuras y probadas solo con datos
sintéticos. No se ejecutan sobre datos reales en esta fase.

- `concordancia`: tabla 2 × 2 entre dos extractores (o extractor vs. referencia), acuerdo observado,
  kappa de Cohen con IC aproximado (Cohen, 1960) y bootstrap, y manejo de casos no estimables.
  Uso previsto: piloto de 20 registros de la ficha G (OE3), si el tutor clínico lo autoriza.
- `comparar_distribuciones`: descripción de las puntuaciones por ámbito y clase (M14), con prueba de
  Mann-Whitney y estadístico KS solo como apoyo DESCRIPTIVO (no forma parte del contraste de HG/HE1/HE2).
"""
from __future__ import annotations

import math

import numpy as np
from scipy.stats import ks_2samp, mannwhitneyu, norm


def concordancia(a, b, nivel: float = 0.95, n_boot: int = 2000, semilla: int = 2027) -> dict:
    a, b = np.asarray(a).astype(int), np.asarray(b).astype(int)
    if a.shape != b.shape or a.size == 0:
        raise ValueError("Las dos calificaciones deben tener la misma longitud (> 0)")
    n = a.size
    tabla = [[int(((a == 1) & (b == 1)).sum()), int(((a == 1) & (b == 0)).sum())],
             [int(((a == 0) & (b == 1)).sum()), int(((a == 0) & (b == 0)).sum())]]

    def _kappa(x, y):
        po = float((x == y).mean())
        pe = float(x.mean() * y.mean() + (1 - x.mean()) * (1 - y.mean()))
        return po, pe, (float("nan") if pe >= 1 else (po - pe) / (1 - pe))

    po, pe, k = _kappa(a, b)
    z = norm.ppf(1 - (1 - nivel) / 2)
    out = {"n": n, "tabla_2x2 [[sí-sí, sí-no], [no-sí, no-no]]": tabla, "acuerdo_observado": po,
           "acuerdo_esperado": pe, "kappa": k, "estimable": not math.isnan(k)}
    if not out["estimable"]:
        out["motivo"] = "Una sola categoría en ambas calificaciones (acuerdo esperado = 1): kappa no definido"
        return out
    ee = math.sqrt(po * (1 - po) / (n * (1 - pe) ** 2))
    out |= {"kappa_li_aprox": max(-1.0, k - z * ee), "kappa_ls_aprox": min(1.0, k + z * ee), "ee_aprox": ee}
    rng = np.random.default_rng(semilla)
    ks = []
    for _ in range(n_boot):
        i = rng.integers(0, n, n)
        _, _, kb = _kappa(a[i], b[i])
        if not math.isnan(kb):
            ks.append(kb)
    out |= {"kappa_li_bootstrap": float(np.quantile(ks, (1 - nivel) / 2)) if ks else float("nan"),
            "kappa_ls_bootstrap": float(np.quantile(ks, 1 - (1 - nivel) / 2)) if ks else float("nan"),
            "remuestreos_validos": len(ks), "n_boot": n_boot, "semilla": semilla,
            "advertencia": "Con n pequeño (p. ej., 20) el IC es amplio y el kappa depende de la prevalencia."}
    return out


def comparar_distribuciones(s1, s2) -> dict:
    s1, s2 = np.asarray(s1, float), np.asarray(s2, float)
    if s1.size == 0 or s2.size == 0:
        return {"estimable": False, "motivo": "un grupo vacío"}
    q = lambda s: {"n": int(s.size), "mediana": float(np.median(s)), "p25": float(np.quantile(s, .25)),
                   "p75": float(np.quantile(s, .75)), "min": float(s.min()), "max": float(s.max())}
    mw = mannwhitneyu(s1, s2, alternative="two-sided")
    ks = ks_2samp(s1, s2)
    return {"estimable": True, "grupo_1": q(s1), "grupo_2": q(s2),
            "mann_whitney_U": float(mw.statistic), "mann_whitney_p": float(mw.pvalue),
            "ks_D": float(ks.statistic), "ks_p": float(ks.pvalue),
            "uso": "descriptivo/exploratorio; no sustituye el contraste preespecificado de HE1/HE2"}
