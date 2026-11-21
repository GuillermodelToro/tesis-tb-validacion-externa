"""Paso 1.4 v1.4: la SSIM alineada separa la misma imagen (aun desplazada) de imágenes distintas."""
import numpy as np

from src.datos.revision_duplicados import desplazamiento, ssim_alineada


def _img(semilla):
    rng = np.random.default_rng(semilla)
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(rng.normal(size=(256, 256)), 4) * 400 + 128


def test_misma_imagen_ssim_1():
    a = _img(1)
    assert ssim_alineada(a, a.copy()) > 0.999


def test_misma_imagen_desplazada_y_mas_brillante():
    a = _img(1)
    b = np.roll(a, (3, -5), axis=(0, 1)) * 1.1 + 10
    assert desplazamiento(a, b) == (-3, 5)
    assert ssim_alineada(a, b) > 0.95


def test_imagenes_distintas_ssim_baja():
    assert ssim_alineada(_img(1), _img(2)) < 0.5
