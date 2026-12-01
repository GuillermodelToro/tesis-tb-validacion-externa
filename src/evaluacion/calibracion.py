"""Paso 4.1: calibración descriptiva (intercepto y pendiente por regresión logística sobre el logit
de la puntuación) y curva de calibración por deciles."""
from __future__ import annotations

import numpy as np
import statsmodels.api as sm


def _logit(s, eps: float = 1e-6):
    s = np.clip(np.asarray(s, float), eps, 1 - eps)
    return np.log(s / (1 - s))


def _separacion(y, lp) -> bool:
    """Separación completa o cuasicompleta: las clases no se solapan en el logit."""
    pos, neg = lp[y == 1], lp[y == 0]
    return bool(pos.size and neg.size and (pos.min() >= neg.max() or neg.min() >= pos.max()))


def calibracion(y, s) -> dict:
    """Pendiente: y ~ a + b·logit(s). Intercepto de calibración ('calibration-in-the-large'):
    y ~ a con offset logit(s).
    Auditoría pre-OE2 (O34): se informan la convergencia, los avisos y la separación; con separación la
    pendiente no es una estimación válida (se informa como no estimable, sin recalibrar)."""
    import warnings
    y, lp = np.asarray(y, float), _logit(s)
    with warnings.catch_warnings(record=True) as avisos:
        warnings.simplefilter("always")
        pend = sm.GLM(y, sm.add_constant(lp), family=sm.families.Binomial()).fit()
        inter = sm.GLM(y, np.ones_like(lp), family=sm.families.Binomial(), offset=lp).fit()
    conv = bool(getattr(pend, "converged", True) and getattr(inter, "converged", True))
    return {"intercepto": float(inter.params[0]), "pendiente": float(pend.params[1]),
            "pendiente_li": float(pend.conf_int()[1, 0]), "pendiente_ls": float(pend.conf_int()[1, 1]),
            "convergio": conv, "separacion": _separacion(y, lp),
            "avisos": sorted({type(a.message).__name__ for a in avisos})}


def curva_calibracion(y, s, n_bins: int = 10) -> list[dict]:
    y, s = np.asarray(y, float), np.asarray(s, float)
    bordes = np.unique(np.quantile(s, np.linspace(0, 1, n_bins + 1)))
    grupo = np.clip(np.searchsorted(bordes, s, side="right") - 1, 0, len(bordes) - 2)
    return [{"bin": int(g), "n": int((grupo == g).sum()), "media_puntuacion": float(s[grupo == g].mean()),
             "frecuencia_observada": float(y[grupo == g].mean())}
            for g in np.unique(grupo)]
