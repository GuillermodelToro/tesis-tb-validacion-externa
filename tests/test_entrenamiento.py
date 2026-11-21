"""Pasos 2.2 y 2.3: piezas verificables sin GPU (sens_con_esp70, modelos, rejilla)."""
import numpy as np
import pytest
import torch

from src.comun import cargar_config
from src.modelos.entrenar import construir_modelo, nombre_ejecucion, sens_con_esp
from src.modelos.lanzar_rejilla import combinaciones

CFG = cargar_config("entrenamiento")


def test_sens_con_esp70_caso_conocido():
    y = np.array([0] * 10 + [1] * 10)
    s = np.r_[np.arange(10) / 10, np.arange(10) / 10 + 0.05]
    # umbral 0,65: FP = {0,7; 0,8; 0,9} → especificidad 0,7; VP = {0,65; 0,75; 0,85; 0,95} → 0,4
    assert sens_con_esp(y, s, 0.70) == pytest.approx(0.4)
    assert sens_con_esp(y, s, 0.0) == 1.0


def test_rejilla_27_combinaciones_tabla_9():
    c = combinaciones(CFG)
    assert len(c) == 27 and len(set(c)) == 27
    assert {a for a, _, _ in c} == {"resnet50", "densenet121", "efficientnet_b0"}
    assert sorted({lr for _, lr, _ in c}) == [1e-4, 3e-4, 1e-3]
    assert {s for _, _, s in c} == {1, 2, 3}


def test_nombre_ejecucion():
    assert nombre_ejecucion("resnet50", 3e-4, 2) == "resnet50_3e-04_2"


@pytest.mark.parametrize("arq,millones", [("resnet50", 23.5), ("densenet121", 6.95), ("efficientnet_b0", 4.01)])
def test_modelo_salida_unica(arq, millones):
    m = construir_modelo(arq, None).eval()
    with torch.no_grad():
        assert m(torch.zeros(1, 3, 64, 64)).shape == (1, 1)
    assert abs(sum(p.numel() for p in m.parameters()) / 1e6 - millones) < 0.05
