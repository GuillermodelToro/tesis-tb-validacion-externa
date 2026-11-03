"""Paso 1.2: cada categoría va a su clase de la Tabla 3 y no se pierden filas."""
from pathlib import Path

import pytest

from src.comun import cargar_config
from src.datos.auditoria import (EstructuraInesperada, comparar, construir_filas, elegibles,
                                 recuentos)

ACT, LAT = "ActiveTuberculosis", "ObsoletePulmonaryTuberculosis"


def _xml(nombres):
    objs = "".join(f"<object><name>{n}</name></object>" for n in nombres)
    return f"<annotation><filename>x</filename>{objs}</annotation>"


def _conjunto(tmp: Path, extra_tb=None) -> Path:
    (tmp / "lists").mkdir()
    (tmp / "annotations" / "xml").mkdir(parents=True)
    tb = {"tb0001": [ACT], "tb0002": [LAT, LAT], "tb0003": [ACT, LAT], "tb1199": []}
    tb.update(extra_tb or {})
    for k, v in tb.items():
        (tmp / "annotations" / "xml" / f"{k}.xml").write_text(_xml(v), encoding="utf-8")
    train = ["health/h0001.png", "sick/s0001.png", "tb/tb0001.png", "tb/tb0002.png", "tb/tb1199.png"]
    val = ["health/h0002.png", "tb/tb0003.png"] + [f"tb/{k}.png" for k in (extra_tb or {})]
    (tmp / "lists" / "TBX11K_train.txt").write_text("\n".join(train) + "\n", encoding="utf-8")
    (tmp / "lists" / "TBX11K_val.txt").write_text("\n".join(val) + "\n", encoding="utf-8")
    return tmp


@pytest.fixture
def cfg():
    return cargar_config("datos")["auditoria"]


def test_cada_categoria_a_su_clase(tmp_path, cfg):
    filas = {f["id_imagen"]: f for f in construir_filas(_conjunto(tmp_path), cfg)}
    esperado = {
        "h0001": ("sana", 0), "s0001": ("enferma_sin_tb", 0), "tb0001": ("activa", 1),
        "tb0002": ("latente", "excluida"), "tb0003": ("activa_y_latente", 1),
        "tb1199": ("tb_sin_anotacion", "excluida"), "h0002": ("sana", 0),
    }
    for k, (cat, clase) in esperado.items():
        assert filas[k]["categoria_publicada"] == cat
        assert filas[k]["clase_estudio"] == clase
        assert filas[k]["incluida"] == str(clase != "excluida").lower()


def test_no_se_pierden_filas(tmp_path, cfg):
    filas = construir_filas(_conjunto(tmp_path), cfg)
    assert len(filas) == 7
    assert sum(sum(c.values()) for c in recuentos(filas).values()) == 7
    assert elegibles(filas) == {"entrenamiento": {"total": 3, "positivas": 1},
                                "validacion": {"total": 2, "positivas": 1}}


def test_tb_sin_cajas_no_aprobada_detiene(tmp_path, cfg):
    with pytest.raises(EstructuraInesperada):
        construir_filas(_conjunto(tmp_path, extra_tb={"tb0999": []}), cfg)


def test_etiqueta_desconocida_detiene(tmp_path, cfg):
    with pytest.raises(EstructuraInesperada):
        construir_filas(_conjunto(tmp_path, extra_tb={"tb0998": ["PulmonaryTuberculosis"]}), cfg)


def test_mapeo_sigue_la_tabla_3(cfg):
    assert cfg["mapeo_clase"] == {"sana": 0, "enferma_sin_tb": 0, "activa": 1,
                                  "activa_y_latente": 1, "latente": "excluida",
                                  "tb_sin_anotacion": "excluida"}


def test_diferencia_no_aprobada_se_detecta(cfg):
    filas = [{"particion_oficial": "validacion", "categoria_publicada": "sana", "clase_estudio": "0"}]
    no_ap, _ = comparar(filas, cfg)
    assert no_ap  # faltan casi todas las imágenes → diferencias no aprobadas
