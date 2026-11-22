"""Paso 5.2: autoprueba del prototipo (requiere el modelo congelado, que no está en Git)."""
import pytest

from src.comun import ruta

pytestmark = pytest.mark.skipif(not ruta("modelo_congelado/principal.pt").exists(),
                                reason="requiere modelo_congelado/ (paso 3.3)")


def test_autotest_prototipo():
    from src.prototipo.app import Prototipo, autotest
    assert autotest(Prototipo()) == 0


def test_solo_127_0_0_1():
    texto = ruta("src/prototipo/app.py").read_text(encoding="utf-8")
    assert 'server_name="127.0.0.1"' in texto and "share=False" in texto
    assert "No emite diagnósticos" in texto


def test_imagen_no_cuadrada_se_rellena(tmp_path):
    import numpy as np
    from PIL import Image
    from src.prototipo.app import Prototipo
    p = tmp_path / "rect.png"
    Image.fromarray(np.full((300, 600), 200, np.uint8)).save(p)
    g = Prototipo.leer_imagen(p)
    a = np.asarray(g)
    assert g.size == (600, 600) and a[0].max() == 0 and a[300].min() == 200
