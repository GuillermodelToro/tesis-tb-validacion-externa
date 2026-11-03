"""Paso 1.1: el manifiesto es determinista y detecta cambios."""
from pathlib import Path

from src.comun import sha256_bytes
from src.datos.verificar_descarga import construir_manifiesto, manifiesto_a_bytes


def _arbol(tmp: Path) -> Path:
    (tmp / "imgs" / "tb").mkdir(parents=True)
    (tmp / "imgs" / "tb" / "a.png").write_bytes(b"\x89PNGa")
    (tmp / "README.md").write_text("x", encoding="utf-8")
    return tmp


def test_manifiesto_determinista(tmp_path):
    raiz = _arbol(tmp_path)
    a = sha256_bytes(manifiesto_a_bytes(construir_manifiesto(raiz)))
    b = sha256_bytes(manifiesto_a_bytes(list(reversed(construir_manifiesto(raiz)))))
    assert a == b


def test_manifiesto_detecta_cambio(tmp_path):
    raiz = _arbol(tmp_path)
    antes = sha256_bytes(manifiesto_a_bytes(construir_manifiesto(raiz)))
    (raiz / "imgs" / "tb" / "a.png").write_bytes(b"\x89PNGb")
    despues = sha256_bytes(manifiesto_a_bytes(construir_manifiesto(raiz)))
    assert antes != despues
