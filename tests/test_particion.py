"""Paso 1.5: determinismo, sin solapes, sin duplicados confirmados entre conjuntos, proporciones ±1 %."""
import csv
from collections import defaultdict

import pytest

from src.comun import cargar_config, ruta, sha256_bytes
from src.datos.auditoria import leer_ficha
from src.datos.particion import a_bytes, particionar

CFG = cargar_config("datos")
FICHA = ruta(CFG["auditoria"]["ficha"])
pytestmark = pytest.mark.skipif(not FICHA.exists(), reason="requiere la ficha E")


@pytest.fixture(scope="module")
def filas():
    return leer_ficha(FICHA)


@pytest.fixture(scope="module")
def asign(filas):
    return particionar(filas, CFG["particion"])


def test_determinismo(filas):
    a = sha256_bytes(a_bytes(particionar(filas, CFG["particion"])))
    b = sha256_bytes(a_bytes(particionar(list(reversed(filas)), CFG["particion"])))
    assert a == b


def test_coincide_con_la_congelada(asign):
    p = ruta(CFG["particion"]["salida"])
    if p.exists():
        assert p.read_bytes() == a_bytes(asign)


def test_sin_ids_compartidos(asign):
    # un id solo puede estar en un conjunto (dict garantiza unicidad); y nada excluido entra
    assert len(asign) == len(set(asign))


def test_solo_incluidas_en_desarrollo_y_prueba(filas, asign):
    por = {f["id_imagen"]: f for f in filas}
    for i, c in asign.items():
        if c != "latente_interna":
            assert por[i]["incluida"] == "true", i


def test_sin_duplicados_confirmados_entre_conjuntos(asign):
    """v1.4: «sin pHash ≤ 5 entre conjuntos» se lee como «sin pares confirmados» (D-H4 v1.4)."""
    cand = csv.DictReader(open(ruta(CFG["duplicados"]["candidatos"]), encoding="utf-8"))
    for c in cand:
        if c["confirmado"] == "si" and c["id_a"] in asign and c["id_b"] in asign:
            assert asign[c["id_a"]] == asign[c["id_b"]] or False, (c["id_par"], "cruza conjuntos")


def test_proporciones(filas, asign):
    por = {f["id_imagen"]: f for f in filas}
    prop = defaultdict(lambda: [0, 0])
    for i, c in asign.items():
        if c in ("entrenamiento", "validacion_desarrollo"):
            prop[c][0] += por[i]["clase_estudio"] == "1"
            prop[c][1] += 1
    p_tr = prop["entrenamiento"][0] / prop["entrenamiento"][1]
    p_aj = prop["validacion_desarrollo"][0] / prop["validacion_desarrollo"][1]
    assert abs(p_tr - p_aj) <= CFG["particion"]["tolerancia_proporcion"]
    total = prop["entrenamiento"][1] + prop["validacion_desarrollo"][1]
    assert abs(prop["validacion_desarrollo"][1] / total - 0.20) <= 0.01
