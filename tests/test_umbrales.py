"""Paso 3.2: τ y τ′ con un caso de resultado conocido."""
import numpy as np
import pytest

from src.modelos.umbrales import fijar_umbrales, tau_sensibilidad, tau_youden

# 10 positivos y 10 negativos con puntuaciones distintas
POS = np.array([.95, .90, .85, .80, .75, .70, .65, .60, .40, .20])
NEG = np.array([.88, .62, .55, .50, .45, .35, .30, .25, .15, .05])
Y = np.r_[np.ones(10, int), np.zeros(10, int)]
S = np.r_[POS, NEG]


def test_tau_mayor_umbral_con_sens_090():
    # sens ≥ 0,9 exige 9 de 10 positivos ≥ t: el mayor t es 0,40 (el noveno positivo)
    assert tau_sensibilidad(Y, S, 0.90) == pytest.approx(0.40)


def test_tau_youden_empate_elige_el_mayor():
    # J = 0,6 en dos umbrales: t = 0,65 (sens 0,7; FP {0,88} → esp 0,9) y t = 0,60 (sens 0,8; esp 0,8).
    # Regla registrada: ante empate se toma el mayor umbral.
    assert tau_youden(Y, S) == pytest.approx(0.65)


def test_informe_completo():
    u = fijar_umbrales(Y, S, 0.90)
    assert u["tau_sensibilidad_validacion"] == pytest.approx(0.9)
    # FP con t = 0,40: {0,88; 0,62; 0,55; 0,50; 0,45} → esp 0,5 (se informa aunque sea < 0,70)
    assert u["tau_especificidad_validacion"] == pytest.approx(0.5)
    assert u["tau_youden_sensibilidad_validacion"] == pytest.approx(0.7)
    assert u["tau_youden_especificidad_validacion"] == pytest.approx(0.9)
