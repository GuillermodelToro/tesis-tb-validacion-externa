"""Paso 4.3: selección reproducible y medida auxiliar (datos sintéticos)."""
import numpy as np

from src.evaluacion.gradcam import proporcion_marco, seleccionar


def _filas():
    out = []
    for c, n in (("VP", 150), ("FN", 14), ("FP", 1), ("VN", 1584)):
        out += [{"id": f"{c}{k:04d}", "resultado_tau": c} for k in range(n)]
    return out


def test_hasta_30_por_celda_y_reproducible():
    a, b = seleccionar(_filas()), seleccionar(list(reversed(_filas())))
    assert {c: len(v) for c, v in a.items()} == {"VP": 30, "FN": 14, "FP": 1, "VN": 30}
    assert [f["id"] for f in a["VN"]] == [f["id"] for f in b["VN"]]
    assert len({f["id"] for f in a["VP"]}) == 30


def test_proporcion_marco():
    m = np.zeros((20, 20)); m[5:15, 5:15] = 1
    assert proporcion_marco(m) == 0.0
    m2 = np.ones((20, 20))
    assert abs(proporcion_marco(m2) - (1 - 16 * 16 / 400)) < 1e-12
