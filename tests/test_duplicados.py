"""Paso 1.4: una copia exacta y una ligeramente modificada se detectan; dos imágenes distintas no."""
import numpy as np
import pytest
from PIL import Image, ImageEnhance

from src.datos.duplicados import (a_eliminar, grupos, hex_a_uint64, pares_cercanos, phash_imagen,
                                  resolver_grupo)


def _imagen(semilla: int) -> Image.Image:
    rng = np.random.default_rng(semilla)
    # estructura de baja frecuencia (como una radiografía) + ruido leve
    base = rng.normal(size=(16, 16))
    im = Image.fromarray(((base - base.min()) / np.ptp(base) * 255).astype(np.uint8)).resize(
        (512, 512), Image.BICUBIC)
    ruido = rng.normal(0, 3, size=(512, 512))
    return Image.fromarray(np.clip(np.asarray(im, float) + ruido, 0, 255).astype(np.uint8))


@pytest.fixture
def imagenes(tmp_path):
    a = _imagen(1)
    rutas = {"original": tmp_path / "a.png", "copia": tmp_path / "a_copia.png",
             "modificada": tmp_path / "a_mod.png", "distinta": tmp_path / "b.png"}
    a.save(rutas["original"])
    a.save(rutas["copia"])
    ImageEnhance.Brightness(a).enhance(1.05).rotate(1).save(rutas["modificada"])
    _imagen(2).save(rutas["distinta"])
    return rutas


def _distancia(p1, p2):
    h = hex_a_uint64([phash_imagen(p1), phash_imagen(p2)])
    return int(np.bitwise_count(h[0] ^ h[1]))


def test_copia_exacta_se_detecta(imagenes):
    assert imagenes["original"].read_bytes() == imagenes["copia"].read_bytes()
    assert _distancia(imagenes["original"], imagenes["copia"]) == 0


def test_copia_modificada_se_detecta(imagenes):
    assert _distancia(imagenes["original"], imagenes["modificada"]) <= 5


def test_imagenes_distintas_no_se_detectan(imagenes):
    assert _distancia(imagenes["original"], imagenes["distinta"]) > 5


def test_pares_cercanos():
    h = np.array([0b0, 0b111, 0xFFFF_FFFF_FFFF_FFFF], dtype=np.uint64)
    assert pares_cercanos(h, 5) == [(0, 1, 3)]


def test_regla_entre_particiones_elimina_entrenamiento():
    tr = {"id_imagen": "h0001", "particion_oficial": "entrenamiento"}
    va = {"id_imagen": "h0900", "particion_oficial": "validacion"}
    assert a_eliminar(tr, va) == "h0001"
    assert resolver_grupo([tr, va]) == ("h0900", ["h0001"])


def test_regla_misma_particion_conserva_menor_id():
    a = {"id_imagen": "s0002", "particion_oficial": "entrenamiento"}
    b = {"id_imagen": "s0010", "particion_oficial": "entrenamiento"}
    assert a_eliminar(a, b) == "s0010"
    assert resolver_grupo([b, a]) == ("s0002", ["s0010"])


def test_dentro_de_prueba_interna_conserva_menor_id_d_h8():
    a = {"id_imagen": "s0002", "particion_oficial": "validacion"}
    b = {"id_imagen": "s0001", "particion_oficial": "validacion"}
    c = {"id_imagen": "s0000", "particion_oficial": "entrenamiento"}
    assert resolver_grupo([a, b, c], dentro_prueba=True) == ("s0001", ["s0000", "s0002"])


def test_dentro_de_prueba_interna_sin_d_h8_detiene():
    a = {"id_imagen": "h0001", "particion_oficial": "validacion"}
    b = {"id_imagen": "h0002", "particion_oficial": "validacion"}
    with pytest.raises(RuntimeError):
        resolver_grupo([a, b], dentro_prueba=False)


def test_grupos_transitivos():
    assert grupos([("a", "b"), ("b", "c"), ("x", "y")]) == [{"a", "b", "c"}, {"x", "y"}]
