"""Pruebas sintéticas de las utilidades preparadas para fases futuras (O21, M14)."""
import numpy as np
import pytest
from sklearn.metrics import cohen_kappa_score

from src.evaluacion.preparacion_futura import comparar_distribuciones, concordancia


def test_kappa_ejemplo_clasico_040():
    # tabla [[20, 5], [10, 15]]: po = 0,70; pe = 0,50; kappa = 0,40
    a = np.r_[np.ones(20), np.ones(5), np.zeros(10), np.zeros(15)]
    b = np.r_[np.ones(20), np.zeros(5), np.ones(10), np.zeros(15)]
    r = concordancia(a, b)
    assert r["acuerdo_observado"] == pytest.approx(0.70) and r["acuerdo_esperado"] == pytest.approx(0.50)
    assert r["kappa"] == pytest.approx(0.40) == pytest.approx(cohen_kappa_score(a, b))
    assert r["kappa_li_aprox"] < 0.40 < r["kappa_ls_aprox"]


def test_kappa_piloto_20_registros_tiene_ic_amplio():
    rng = np.random.default_rng(1)
    a = rng.integers(0, 2, 20)
    b = a.copy()
    b[:3] = 1 - b[:3]
    r = concordancia(a, b)
    assert r["n"] == 20 and r["kappa_ls_bootstrap"] - r["kappa_li_bootstrap"] > 0.2


def test_kappa_no_estimable_con_una_sola_categoria():
    r = concordancia(np.ones(20), np.ones(20))
    assert r["estimable"] is False and np.isnan(r["kappa"])


def test_comparar_distribuciones_sinteticas():
    rng = np.random.default_rng(2)
    r = comparar_distribuciones(rng.beta(2, 5, 300), rng.beta(5, 2, 300))
    assert r["estimable"] and r["mann_whitney_p"] < 0.001 and r["grupo_1"]["mediana"] < r["grupo_2"]["mediana"]
    assert comparar_distribuciones([], [0.5])["estimable"] is False
