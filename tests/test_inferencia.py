"""Pruebas del paso 4.2 (OE2) con datos sintéticos. Ninguna abre la prueba interna ni las latentes."""
import math
import types

import numpy as np
import pytest
import torch
from sklearn.metrics import roc_auc_score

from src.comun import cargar_config
from src.evaluacion import inferencia as I
from src.evaluacion import resultados_oe2 as R
from src.modelos.entrenar import predecir

CFG = cargar_config("evaluacion")


def test_puntuacion_oficial_igual_al_formato_del_entrenamiento():
    rng = np.random.default_rng(0)
    for s in rng.random(20000).astype(np.float32):
        assert I.puntuacion_oficial(float(s)) == float(f"{s:.6f}")
    assert math.isnan(I.puntuacion_oficial(float("nan")))


def test_predecir_con_logit_reproduce_predecir():
    torch.manual_seed(0)
    red = torch.nn.Sequential(torch.nn.Flatten(), torch.nn.Linear(12, 1))
    x = torch.randn(37, 3, 2, 2)
    dl = [(x[i:i + 8], torch.randint(0, 2, (len(x[i:i + 8]),)), torch.arange(i, min(i + 8, 37))) for i in range(0, 37, 8)]
    y1, s1, i1 = predecir(red, dl, torch.device("cpu"), amp=False)
    y2, lg, s2, i2 = I.predecir_con_logit(red, dl, torch.device("cpu"), amp=False)
    assert (s1 == s2).all() and i1 == i2 and (y1 == y2).all()
    assert np.allclose(1 / (1 + np.exp(-lg)), s2, atol=1e-6)


def _sint(n_pos=60, n_neg=400, sep=2.0, semilla=1):
    rng = np.random.default_rng(semilla)
    y = np.r_[np.ones(n_pos, int), np.zeros(n_neg, int)]
    s = 1 / (1 + np.exp(-(rng.normal(0, 1, y.size) + sep * y - 1)))
    return y, np.round(s, 6)


def test_medidas_principales_coherentes():
    y, s = _sint()
    filas, extra = R.medidas_principales(y, s, 0.5, 0.2, CFG)
    d = {(f["medida"], f["umbral"]): f for f in filas}
    assert abs(float(d[("auc_roc", "")]["estimacion"]) - roc_auc_score(y, s)) < 1e-12
    m = extra["umbral_tau"]
    assert m["vp"] + m["fn"] == 60 and m["vn"] + m["fp"] == 400
    sen = d[("sensibilidad", "0.5")]
    assert sen["metodo_ic"] == "Wilson" and float(sen["li"]) <= float(sen["estimacion"]) <= float(sen["ls"])
    assert {"principal", "secundario", "complementario"} >= {f["analisis"] for f in filas}


def test_auc_perfecto_marca_ic_no_estimable_y_calibracion_no_estimable():
    y = np.r_[np.ones(20, int), np.zeros(50, int)]
    s = np.r_[np.linspace(.8, .99, 20), np.linspace(.01, .3, 50)]
    filas, _ = R.medidas_principales(y, s, 0.5, 0.2, CFG)
    estados = {(f["analisis"], f["medida"]): f["estado"] for f in filas}
    assert estados[("principal", "auc_roc")] == "ic_no_estimable"
    assert ("complementario", "auc_roc") in estados
    assert estados[("secundario", "calibracion_pendiente")] == "no_estimable"


def test_comparacion_exige_mismas_imagenes():
    y, s = _sint()
    ids = [f"i{k:04d}" for k in range(len(y))]
    pred = {"efficientnet_b0": {"ids": ids, "y": y, "s": s}, "resnet50": {"ids": ids, "y": y, "s": np.clip(s + .01, 0, 1)}}
    filas = R.comparacion_arquitecturas(pred, 0.95)
    assert len(filas) == 2 and filas[1]["contraste_estimable"] in (True, False)
    pred["resnet50"] = {"ids": ids[::-1], "y": y, "s": s}
    with pytest.raises(AssertionError):
        R.comparacion_arquitecturas(pred, 0.95)


def test_latente_proporcion_wilson():
    filas = R.latente(np.array([0.95, 0.1, 0.92, 0.04]), 0.9, 0.05, 0.95)
    assert filas[0]["clasificadas_positivas"] == 2 and filas[1]["clasificadas_positivas"] == 3


def test_control_falla_sin_constancia_h3(monkeypatch, tmp_path):
    monkeypatch.setattr(I.subprocess, "run", lambda *a, **k: types.SimpleNamespace(returncode=0, stdout="", stderr=""))
    cfg = dict(CFG, constancia_h3=str(tmp_path / "no_existe.pdf"), decisiones=str(tmp_path / "no_existe.json"),
               declaracion_h3_provisional=str(tmp_path / "no_existe_prov.json"))
    import json
    from src.comun import ruta
    reg = json.loads(ruta("registros/registro_congelamiento.json").read_text(encoding="utf-8"))
    ctrl = {c["requisito"].split(":")[0]: c["estado"] for c in I.controles_preejecucion(cfg, reg)}
    assert ctrl["H3"] == "falla"
    assert ctrl["H3 aprobado por el asesor"] == "falla"
