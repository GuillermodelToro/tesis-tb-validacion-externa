"""Paso 4.1: bootstrap estratificado por clase (2 000 remuestreos, semilla 2027) e IC percentil."""
from __future__ import annotations

from typing import Callable

import numpy as np
from sklearn.metrics import average_precision_score


def bootstrap_estratificado(y, s, estadistico: Callable[[np.ndarray, np.ndarray], float],
                            n_remuestreos: int = 2000, semilla: int = 2027,
                            nivel: float = 0.95) -> dict:
    y, s = np.asarray(y).astype(int), np.asarray(s, float)
    rng = np.random.default_rng(semilla)
    i_pos, i_neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    valores = np.empty(n_remuestreos)
    for b in range(n_remuestreos):
        idx = np.concatenate([rng.choice(i_pos, i_pos.size, replace=True),
                              rng.choice(i_neg, i_neg.size, replace=True)])
        valores[b] = estadistico(y[idx], s[idx])
    a = (1 - nivel) / 2
    return {"estimacion": float(estadistico(y, s)), "li": float(np.quantile(valores, a)),
            "ls": float(np.quantile(valores, 1 - a)), "n_remuestreos": n_remuestreos, "semilla": semilla}


def auc_pr(y, s) -> float:
    return float(average_precision_score(y, s))
