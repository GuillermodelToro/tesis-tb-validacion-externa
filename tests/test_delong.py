"""Paso 4.1: DeLong frente a sklearn, a una implementación O(m·n) directa y a la prueba pareada."""
import numpy as np
import pytest
from sklearn.metrics import roc_auc_score

from src.evaluacion.delong import auc_delong, delong_pareada


def _delong_directo(y, s):
    """Fórmulas originales de DeLong et al. (1988), con componentes estructurales explícitos."""
    pos, neg = s[y == 1], s[y == 0]
    psi = (pos[:, None] > neg[None, :]) + 0.5 * (pos[:, None] == neg[None, :])
    v10, v01 = psi.mean(axis=1), psi.mean(axis=0)
    return psi.mean(), v10.var(ddof=1) / pos.size + v01.var(ddof=1) / neg.size


@pytest.fixture
def datos():
    rng = np.random.default_rng(42)
    y = np.r_[np.ones(60, int), np.zeros(240, int)]
    s1 = np.r_[rng.normal(1.2, 1, 60), rng.normal(0, 1, 240)]
    s2 = s1 + rng.normal(0, 0.8, 300)
    return y, np.round(s1, 1), np.round(s2, 1)     # redondeo: fuerza empates


def test_auc_igual_a_sklearn(datos):
    y, s1, _ = datos
    assert auc_delong(y, s1)["auc"] == pytest.approx(roc_auc_score(y, s1), abs=1e-12)


def test_varianza_igual_a_delong_directo(datos):
    y, s1, _ = datos
    auc, var = _delong_directo(y, s1)
    r = auc_delong(y, s1)
    assert r["auc"] == pytest.approx(auc) and r["varianza"] == pytest.approx(var, rel=1e-10)


def test_ejemplo_publicado_hanley_mcneil_1982():
    # Hanley y McNeil (1982), tabla I: 58 normales y 51 anormales en escala de 5 puntos.
    neg = np.repeat([1, 2, 3, 4, 5], [33, 6, 6, 11, 2])
    pos = np.repeat([1, 2, 3, 4, 5], [3, 2, 2, 11, 33])
    y = np.r_[np.zeros(neg.size, int), np.ones(pos.size, int)]
    r = auc_delong(y, np.r_[neg, pos].astype(float))
    assert round(r["auc"], 3) == 0.893           # valor publicado: 0,893
    assert 0.02 < r["ee"] < 0.04                 # EE publicado (Hanley-McNeil): 0,032


def test_pareada_misma_puntuacion(datos):
    y, s1, _ = datos
    r = delong_pareada(y, s1, s1)
    assert r["diferencia"] == 0 and r["p_bilateral"] == 1.0


def test_pareada_detecta_diferencia(datos):
    y, s1, s2 = datos
    r = delong_pareada(y, s1, s2)
    assert r["auc_1"] > r["auc_2"] and r["p_bilateral"] < 0.05
    assert r["auc_1"] == pytest.approx(roc_auc_score(y, s1)) and r["auc_2"] == pytest.approx(roc_auc_score(y, s2))
