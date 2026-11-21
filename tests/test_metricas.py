"""Paso 4.1: métricas contra valores de referencia conocidos."""
import numpy as np
import pytest
from sklearn.metrics import average_precision_score

from src.evaluacion.bootstrap import auc_pr, bootstrap_estratificado
from src.evaluacion.calibracion import calibracion, curva_calibracion
from src.evaluacion.contrastes import comparar_proporciones, he1_z_unilateral, holm, newcombe_diferencia
from src.evaluacion.metricas import brier, matriz_confusion, medidas_en_umbral, wilson


def test_wilson_referencia_newcombe_1998a():
    # Newcombe (1998a), tabla II: 81/263 → 0,2553–0,3662; 15/148 → 0,0624–0,1605
    _, li, ls = wilson(81, 263)
    assert (round(li, 4), round(ls, 4)) == (0.2553, 0.3662)
    _, li, ls = wilson(15, 148)
    assert (round(li, 4), round(ls, 4)) == (0.0624, 0.1605)
    _, li, ls = wilson(0, 20)
    assert li == 0 and round(ls, 4) == 0.1611


def test_matriz_y_medidas():
    y = np.array([1, 1, 1, 0, 0, 0, 0, 0])
    s = np.array([.9, .8, .2, .7, .1, .1, .3, .2])
    m = matriz_confusion(y, s, 0.5)
    assert m == {"vp": 2, "fn": 1, "vn": 4, "fp": 1}
    r = medidas_en_umbral(y, s, 0.5)
    assert r["sensibilidad"] == pytest.approx(2 / 3) and r["especificidad"] == pytest.approx(0.8)
    assert r["vpp"] == pytest.approx(2 / 3) and r["vpn"] == pytest.approx(0.8)
    assert r["exactitud"] == pytest.approx(6 / 8) and r["f1"] == pytest.approx(2 / 3)
    assert r["sensibilidad_li"] < r["sensibilidad"] < r["sensibilidad_ls"]


def test_brier():
    assert brier([1, 0], [1.0, 0.0]) == 0 and brier([1, 0], [0.5, 0.5]) == 0.25


def test_bootstrap_auc_pr_determinista():
    rng = np.random.default_rng(0)
    y = np.r_[np.ones(50), np.zeros(450)]
    s = np.r_[rng.normal(1, 1, 50), rng.normal(0, 1, 450)]
    a = bootstrap_estratificado(y, s, auc_pr, n_remuestreos=300)
    b = bootstrap_estratificado(y, s, auc_pr, n_remuestreos=300)
    assert a == b
    assert a["estimacion"] == pytest.approx(average_precision_score(y, s))
    assert a["li"] < a["estimacion"] < a["ls"]


def test_calibracion_perfecta():
    rng = np.random.default_rng(1)
    s = rng.uniform(0.01, 0.99, 20000)
    y = rng.uniform(size=s.size) < s
    c = calibracion(y, s)
    assert abs(c["intercepto"]) < 0.05 and abs(c["pendiente"] - 1) < 0.05
    curva = curva_calibracion(y, s)
    assert all(abs(b["media_puntuacion"] - b["frecuencia_observada"]) < 0.05 for b in curva)


def test_contrastes_he1_he2():
    r = he1_z_unilateral(0.90, 0.0004, 0.80, 0.0012)
    assert r["z"] == pytest.approx(0.10 / np.sqrt(0.0016)) and r["rechaza_h0"]
    # Newcombe (1998b), ejemplo (a): 56/70 − 48/80 → 0,0524 a 0,3339
    d = newcombe_diferencia(56, 70, 48, 80)
    assert (round(d["li"], 4), round(d["ls"], 4)) == (0.0524, 0.3339)
    assert comparar_proporciones(2, 10, 3, 12)["prueba"] == "fisher"
    assert comparar_proporciones(60, 100, 40, 100)["prueba"] == "chi2"
    h = holm({"a": 0.01, "b": 0.04})
    assert h["a"]["p_ajustado"] == pytest.approx(0.02) and h["b"]["p_ajustado"] == pytest.approx(0.04)
    assert h["a"]["rechaza_h0"] and h["b"]["rechaza_h0"]
