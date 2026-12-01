"""Paso 4.1: AUC-ROC con varianza e IC por DeLong et al. (1988), algoritmo rápido de Sun y Xu (2014),
y prueba de DeLong pareada para dos AUC sobre las mismas imágenes."""
from __future__ import annotations

import numpy as np
from scipy.stats import norm, rankdata


def _componentes(y: np.ndarray, scores: np.ndarray):
    """scores: (k, n). Devuelve AUC (k,), V10 (k, m) y V01 (k, n_neg)."""
    y = np.asarray(y).astype(bool)
    pos, neg = scores[:, y], scores[:, ~y]
    m, n = pos.shape[1], neg.shape[1]
    if m == 0 or n == 0:
        raise ValueError("Hacen falta positivos y negativos")
    tx = np.vstack([rankdata(r) for r in pos])
    ty = np.vstack([rankdata(r) for r in neg])
    tz = np.vstack([rankdata(r) for r in np.hstack([pos, neg])])
    auc = (tz[:, :m].sum(axis=1) / m - (m + 1) / 2) / n
    v10 = (tz[:, :m] - tx) / n
    v01 = 1 - (tz[:, m:] - ty) / m
    return auc, v10, v01, m, n


def _covarianza(v10, v01, m, n):
    s10 = np.atleast_2d(np.cov(v10))
    s01 = np.atleast_2d(np.cov(v01))
    return s10 / m + s01 / n


def auc_delong(y, s, nivel: float = 0.95) -> dict:
    """AUC, varianza de DeLong e IC (truncado a [0, 1])."""
    auc, v10, v01, m, n = _componentes(y, np.asarray(s, float)[None, :])
    var = float(_covarianza(v10, v01, m, n)[0, 0])
    z = norm.ppf(1 - (1 - nivel) / 2)
    ee = var ** 0.5
    a = float(auc[0])
    # Auditoría pre-OE2 (O33): con separación perfecta la varianza de DeLong es 0 y el IC es degenerado;
    # se marca para no interpretarlo como ausencia de incertidumbre.
    return {"auc": a, "varianza": var, "ee": ee,
            "li": max(0.0, a - z * ee), "ls": min(1.0, a + z * ee), "n_pos": m, "n_neg": n,
            "degenerado": bool(var <= 0.0)}


def delong_pareada(y, s1, s2) -> dict:
    """Compara dos AUC calculadas sobre las mismas imágenes (bilateral)."""
    sc = np.vstack([np.asarray(s1, float), np.asarray(s2, float)])
    auc, v10, v01, m, n = _componentes(y, sc)
    cov = _covarianza(v10, v01, m, n)
    var_dif = float(cov[0, 0] + cov[1, 1] - 2 * cov[0, 1])
    dif = float(auc[0] - auc[1])
    z = dif / var_dif ** 0.5 if var_dif > 0 else 0.0
    # Auditoría pre-OE2 (O33): sin varianza de la diferencia el contraste no es estimable.
    return {"auc_1": float(auc[0]), "auc_2": float(auc[1]), "diferencia": dif,
            "ee_diferencia": max(var_dif, 0.0) ** 0.5, "z": z, "p_bilateral": float(2 * norm.sf(abs(z))),
            "estimable": bool(var_dif > 0)}
