"""Paso 5.1: DICOM con los archivos de ejemplo de pydicom.data (sin datos reales)."""
import numpy as np
import pydicom
import pytest
from pydicom.data import get_testdata_file

from src.datos.conversion_dicom import a_8_bits, dicom_a_matriz, rellenar_cuadrado
from src.datos.desidentificacion import desidentificar

ARCHIVO = "CT_small.dcm"          # monocromo, 16 bits, con PatientName/ID/BirthDate


@pytest.fixture
def ds():
    return pydicom.dcmread(get_testdata_file(ARCHIVO))


def test_salida_512_uint8(ds):
    x = dicom_a_matriz(ds)
    assert x.shape == (512, 512) and x.dtype == np.uint8


def test_determinista(ds):
    assert np.array_equal(dicom_a_matriz(ds), dicom_a_matriz(pydicom.dcmread(get_testdata_file(ARCHIVO))))


def test_monochrome1_invertida(ds):
    m2 = dicom_a_matriz(ds).astype(int)
    ds.PhotometricInterpretation = "MONOCHROME1"
    m1 = dicom_a_matriz(ds).astype(int)
    # la inversión ocurre antes del bilineal; PIL usa punto fijo: hasta ±2 por redondeo
    assert np.abs(m1 - (255 - m2)).max() <= 2
    assert m1.mean() > 255 - m2.mean() - 1 and np.corrcoef(m1.ravel(), m2.ravel())[0, 1] < -0.99


def test_monochrome1_exacta_antes_de_redimensionar(ds):
    ds.Rows, ds.Columns = ds.Rows, ds.Columns
    m2 = dicom_a_matriz(ds, {"lado": ds.Rows})            # 128 × 128 → sin reescalado
    ds.PhotometricInterpretation = "MONOCHROME1"
    m1 = dicom_a_matriz(ds, {"lado": ds.Rows})
    assert np.array_equal(m1, 255 - m2)


def test_ventana_voi_se_aplica(ds):
    sin = dicom_a_matriz(ds)
    ds.WindowCenter, ds.WindowWidth = 40, 80
    con = dicom_a_matriz(ds)
    assert not np.array_equal(sin, con)


def test_relleno_cuadrado_centrado():
    x = np.ones((2, 4), np.uint8) * 7
    r = rellenar_cuadrado(x)
    assert r.shape == (4, 4) and r[0].sum() == 0 and r[1].sum() == 28 and r[3].sum() == 0


def test_imagen_rectangular_y_8_bits():
    assert a_8_bits(np.array([[0, 1000]])).tolist() == [[0, 255]]
    ds = pydicom.dcmread(get_testdata_file("MR_small.dcm"))
    assert dicom_a_matriz(ds).shape == (512, 512)


def test_desidentificacion_quita_identificadores(ds):
    assert "PatientName" in ds and "PatientBirthDate" in ds
    uid_original = ds.SOPInstanceUID
    b = desidentificar(ds, "HNERM-0001", sal_uid="sal-de-prueba")
    assert "PatientName" not in ds and "PatientBirthDate" not in ds
    assert ds.PatientID == "HNERM-0001"
    assert ds.SOPInstanceUID != uid_original
    assert ds.PatientIdentityRemoved == "YES" and not any(e.tag.is_private for e in ds)
    assert b.revision_visual == "pendiente"
    texto = repr(b.cambios)
    assert "CompressedSamples" not in texto            # la bitácora no guarda valores originales
    assert ("PatientName", "eliminado") in b.cambios
