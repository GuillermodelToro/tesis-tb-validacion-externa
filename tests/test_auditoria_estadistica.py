"""Pruebas añadidas en la auditoría pre-OE2 (Fase 4): casos sintéticos de resultado conocido para los
métodos del plan estadístico. No usan ningún dato de TBX11K ni del hospital."""
import warnings

import numpy as np
import pytest
from sklearn.metrics import auc as area_trapecio
from sklearn.metrics import precision_recall_curve, roc_auc_score
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportion_confint

from src.evaluacion.bootstrap import auc_pr, bootstrap_estratificado
from src.evaluacion.calibracion import _logit, calibracion
from src.evaluacion.contrastes import he1_z_unilateral, holm
from src.evaluacion.delong import auc_delong, delong_pareada
from src.evaluacion.metricas import brier, medidas_en_umbral, wilson


def _sinteticos(n_pos=60, n_neg=240, sep=1.5, semilla=0):
    rng = np.random.default_rng(semilla)
    y = np.r_[np.ones(n_pos, int), np.zeros(n_neg, int)]
    lp = np.r_[rng.normal(sep, 1, n_pos), rng.normal(-sep, 1, n_neg)]
    return y, 1 / (1 + np.exp(-lp))


# ------------------------------------------------------------------ Wilson y métricas de confusión
@pytest.mark.parametrize("k,n", [(0, 10), (10, 10), (7, 13), (164, 164), (90, 100), (1, 1585)])
def test_wilson_coincide_con_statsmodels(k, n):
    p, li, ls = wilson(k, n)
    li2, ls2 = proportion_confint(k, n, alpha=0.05, method="wilson")
    assert p == pytest.approx(k / n) and li == pytest.approx(li2, abs=1e-12) and ls == pytest.approx(ls2, abs=1e-12)


def test_metricas_indefinidas_devuelven_nan():
    y = np.array([0, 0, 0, 0])
    s = np.array([0.1, 0.2, 0.3, 0.4])
    m = medidas_en_umbral(y, s, 0.9)              # sin positivos y sin predichos positivos
    assert np.isnan(m["sensibilidad"]) and np.isnan(m["vpp"]) and np.isnan(m["f1"])
    assert m["especificidad"] == 1.0


def test_brier_casos_extremos():
    assert brier([1, 0], [1.0, 0.0]) == 0.0 and brier([1, 0], [0.0, 1.0]) == 1.0


# ------------------------------------------------------------------ AUC-ROC y DeLong
def test_auc_delong_igual_a_sklearn():
    y, s = _sinteticos()
    assert auc_delong(y, s)["auc"] == pytest.approx(roc_auc_score(y, s), abs=1e-12)


def test_delong_varianza_nula_con_separacion_perfecta():
    y = np.r_[np.ones(20, int), np.zeros(50, int)]
    s = np.r_[np.linspace(0.8, 0.99, 20), np.linspace(0.01, 0.3, 50)]
    r = auc_delong(y, s)
    assert r["auc"] == 1.0 and r["varianza"] == 0.0 and r["li"] == r["ls"] == 1.0
    assert r["degenerado"] is True               # el IC degenerado se marca, no se interpreta como certeza


def test_delong_pareada_sin_varianza_no_estimable():
    y = np.r_[np.ones(10, int), np.zeros(30, int)]
    s = np.r_[np.full(10, 0.9), np.full(30, 0.1)]
    r = delong_pareada(y, s, s.copy())
    assert r["estimable"] is False


def test_he1_con_varianzas_nulas_no_divide_por_cero():
    r = he1_z_unilateral(1.0, 0.0, 1.0, 0.0)
    assert r["estimable"] is False and r["rechaza_h0"] is False and np.isnan(r["p_unilateral"])


def test_he1_direccion_unilateral():
    r = he1_z_unilateral(0.95, 0.0001, 0.85, 0.0004)   # AUC externo menor → rechaza H0 (AUCe ≥ AUCi)
    assert r["rechaza_h0"] and r["z"] > 0
    r2 = he1_z_unilateral(0.85, 0.0001, 0.95, 0.0004)  # AUC externo mayor → no rechaza
    assert not r2["rechaza_h0"] and r2["p_unilateral"] > 0.5


# ------------------------------------------------------------------ AUC-PR frente a precisión promedio
def test_auc_pr_es_precision_promedio_y_difiere_del_trapecio():
    y, s = _sinteticos(sep=0.6, semilla=3)
    ap = auc_pr(y, s)
    p, r, _ = precision_recall_curve(y, s)
    trap = area_trapecio(r, p)
    assert ap != pytest.approx(trap, abs=1e-6)      # definiciones distintas: se informa como AP
    assert 0 < ap < 1


def test_bootstrap_estratificado_conserva_clases_y_semilla():
    y, s = _sinteticos()
    a = bootstrap_estratificado(y, s, auc_pr, n_remuestreos=200)
    b = bootstrap_estratificado(y, s, auc_pr, n_remuestreos=200)
    assert a == b and a["semilla"] == 2027 and a["li"] <= a["estimacion"] <= a["ls"]


# ------------------------------------------------------------------ Holm
def test_holm_coincide_con_statsmodels():
    ps = {"sens": 0.012, "esp": 0.040, "otra": 0.30}
    r = holm(ps)
    rej, padj, _, _ = multipletests(list(ps.values()), alpha=0.05, method="holm")
    for (k, _), pa, rj in zip(ps.items(), padj, rej):
        assert r[k]["p_ajustado"] == pytest.approx(pa) and r[k]["rechaza_h0"] == rj


# ------------------------------------------------------------------ calibración
def test_logit_acota_solo_para_calibracion():
    s = np.array([0.0, 1.0, 0.5])
    lp = _logit(s)
    assert np.isfinite(lp).all() and lp[0] == pytest.approx(np.log(1e-6 / (1 - 1e-6)))
    assert s[0] == 0.0 and s[1] == 1.0              # las puntuaciones originales no cambian


def test_calibracion_perfecta_aproxima_0_y_1():
    rng = np.random.default_rng(5)
    s = rng.uniform(0.02, 0.98, 20000)
    y = (rng.uniform(size=s.size) < s).astype(int)
    c = calibracion(y, s)
    assert abs(c["intercepto"]) < 0.08 and abs(c["pendiente"] - 1) < 0.08 and c["convergio"]


def test_calibracion_separacion_completa_se_informa():
    y = np.r_[np.ones(30, int), np.zeros(70, int)]
    s = np.r_[np.full(30, 0.999), np.full(70, 0.001)] + np.r_[np.linspace(0, 1e-4, 30), np.linspace(0, 1e-4, 70)]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        c = calibracion(y, s)
    assert c["separacion"] is True                 # no se interpreta la pendiente como estimación válida
