"""Paso 2.1: forma del tensor, sin aumento en validación, muestreador balanceado y bloqueo de la prueba."""
import numpy as np
import pytest
import torch
from PIL import Image

from src.comun import cargar_config
from src.datos.preprocesamiento import (Muestra, PruebaInternaBloqueada, RadiografiasTB, cargador,
                                        cargar_muestras, muestreador_balanceado, transformacion)

CFG = cargar_config("entrenamiento")


@pytest.fixture
def imagen(tmp_path):
    rng = np.random.default_rng(0)
    p = tmp_path / "x.png"
    Image.fromarray(rng.integers(0, 255, (512, 512, 3), dtype=np.uint8)).save(p)
    return p


def test_forma_del_tensor(imagen):
    ds = RadiografiasTB([Muestra("x", imagen, 1)], transformacion(CFG, entrenamiento=True))
    x, y, _ = ds[0]
    assert tuple(x.shape) == (3, 512, 512) and x.dtype == torch.float32
    n = CFG["normalizacion"]
    crudo = x * torch.tensor(n["desviacion"])[:, None, None] + torch.tensor(n["media"])[:, None, None]
    assert torch.allclose(crudo[0], crudo[1], atol=1e-5) and torch.allclose(crudo[1], crudo[2], atol=1e-5)
    assert y.item() == 1.0


def test_validacion_sin_aumento(imagen):
    ds = RadiografiasTB([Muestra("x", imagen, 0)], transformacion(CFG, entrenamiento=False))
    torch.manual_seed(1); a = ds[0][0]
    torch.manual_seed(2); b = ds[0][0]
    assert torch.equal(a, b)


def test_entrenamiento_con_aumento(imagen):
    ds = RadiografiasTB([Muestra("x", imagen, 0)], transformacion(CFG, entrenamiento=True))
    torch.manual_seed(1); a = ds[0][0]
    torch.manual_seed(2); b = ds[0][0]
    assert not torch.equal(a, b)


def test_sin_volteo():
    nombres = [type(t).__name__ for t in transformacion(CFG, True).transforms]
    assert not any("Flip" in n for n in nombres)


def test_muestreador_balanceado():
    ys = [1] * 80 + [0] * 920                       # ~8 % positivas, como TBX11K
    s = muestreador_balanceado(ys, torch.Generator().manual_seed(0))
    s.num_samples = 10_000
    prop = np.mean([ys[i] for i in s])
    assert abs(prop - 0.5) < 0.02


@pytest.mark.parametrize("conjunto", ["prueba_interna", "latente_interna"])
def test_bloqueo_prueba_interna(conjunto):
    with pytest.raises(PruebaInternaBloqueada):
        cargar_muestras(conjunto)


def test_cargador_con_workers_spawn(imagen):
    """En Windows los workers usan spawn: el pipeline debe poder serializarse."""
    dl = cargador([Muestra("x", imagen, 1), Muestra("y", imagen, 0)], CFG, entrenamiento=True,
                  semilla=1, num_workers=2)
    x, y, _ = next(iter(dl))
    assert tuple(x.shape) == (2, 3, 512, 512)
