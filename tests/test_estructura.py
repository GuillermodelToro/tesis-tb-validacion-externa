"""Paso 0.1: la estructura del repositorio coincide con el Cap. IV del informe."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

CARPETAS = [
    "configs", "src/datos", "src/modelos", "src/evaluacion",
    "src/prototipo", "tests", "registros", "entorno",
]
EXCLUSIONES_GITIGNORE = [
    "data/", "runs/", "*.pt", "modelo_congelado/", "registros/duplicados_mosaicos/",
]


def test_carpetas_del_cap_iv():
    faltan = [c for c in CARPETAS if not (RAIZ / c).is_dir()]
    assert not faltan, f"Faltan carpetas: {faltan}"


def test_archivos_base():
    for f in ("README.md", ".gitignore", "pyproject.toml"):
        assert (RAIZ / f).is_file(), f


def test_gitignore_excluye_datos_y_pesos():
    lineas = (RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines()
    faltan = [e for e in EXCLUSIONES_GITIGNORE if e not in lineas]
    assert not faltan, f".gitignore no excluye: {faltan}"
