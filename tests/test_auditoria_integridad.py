"""Pruebas añadidas en la auditoría pre-OE2 (Fase 5): integridad de registros, separación de conjuntos,
selección, umbrales y entradas inválidas. Solo leen registros versionados o generan datos sintéticos;
ninguna abre la prueba interna ni las latentes."""
import csv
import json
import re
from pathlib import Path

import numpy as np
import pytest

from src.comun import ruta

RAIZ = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ conjuntos reservados
def test_ningun_codigo_ni_prueba_abre_conjuntos_reservados():
    """Solo la definición de cargar_muestras puede mencionar el permiso; nadie lo activa todavía."""
    patron = re.compile(r"(?<!`)permitir_prueba_interna\s*=\s*True(?!`)")  # entre comillas invertidas = documentación
    usos = [p for d in ("src", "tests", "auditoria_pre_oe2/scripts") for p in (RAIZ / d).rglob("*.py")
            if patron.search(p.read_text(encoding="utf-8")) and p.name != Path(__file__).name]
    assert usos == []


def test_cargar_prueba_interna_sin_permiso_se_bloquea():
    from src.datos.preprocesamiento import PruebaInternaBloqueada, cargar_muestras
    for c in ("prueba_interna", "latente_interna"):
        with pytest.raises(PruebaInternaBloqueada):
            cargar_muestras(c)


# ------------------------------------------------------------------ partición y registros
def test_particion_recuentos_tabla_congelada():
    filas = list(csv.DictReader(open(ruta("registros/particion.csv"), encoding="utf-8", newline="")))
    ficha = {f["id_imagen"]: f for f in csv.DictReader(open(ruta("registros/ficha_auditoria_tbx11k.csv"), encoding="utf-8", newline=""))}
    assert len({r["id"] for r in filas}) == len(filas)
    cuenta = {}
    for r in filas:
        c = cuenta.setdefault(r["conjunto"], [0, 0])
        c[0] += 1
        c[1] += ficha[r["id"]]["clase_estudio"] == "1"
    assert cuenta == {"entrenamiento": [5056, 396], "validacion_desarrollo": [1265, 100],
                      "prueba_interna": [1749, 164], "latente_interna": [36, 0]}


def test_registros_de_congelamiento_coherentes():
    reg = json.loads(ruta("registros/registro_congelamiento.json").read_text(encoding="utf-8"))
    sel = json.loads(ruta("registros/seleccion.json").read_text(encoding="utf-8"))
    umb = json.loads(ruta("registros/umbrales.json").read_text(encoding="utf-8"))
    assert reg["modelo"]["id_ejecucion"] == sel["principal"]["id_ejecucion"] == umb["modelo"] == "efficientnet_b0_1e-04_1"
    assert reg["umbrales"]["tau"] == umb["tau"] == 0.898767
    assert reg["umbrales"]["tau_youden"] == umb["tau_youden"] == 0.051942


def test_ficha_27_ejecuciones_completa():
    f = list(csv.DictReader(open(ruta("registros/ficha_entrenamiento.csv"), encoding="utf-8", newline="")))
    combos = {(r["arquitectura"], float(r["tasa_aprendizaje"]), int(r["semilla"])) for r in f}
    assert len(f) == 27 and len(combos) == 27 and len({r["commit"] for r in f}) == 1


# ------------------------------------------------------------------ selección: ambigüedad del criterio 3
def test_seleccion_criterio3_compara_solo_las_dos_primeras():
    """Documenta la interpretación implementada (O26): con tres arquitecturas dentro del margen, el
    desempate se decide entre las dos primeras por AUC medio; la tercera no participa."""
    from src.modelos.seleccionar import seleccionar
    cfg = {"margen_empate_auc": 0.005, "margen_empate_sensibilidad": 0.01}
    filas = []
    for arq, auc, par in (("a", 0.9990, 20), ("b", 0.9985, 30), ("c", 0.9980, 10)):
        for lr in (1e-4, 3e-4, 1e-3):
            for s in (1, 2, 3):
                filas.append({"id_ejecucion": f"{arq}_{lr}_{s}", "arquitectura": arq, "tasa_aprendizaje": lr,
                              "semilla": s, "auc_validacion": auc - (0 if lr == 1e-4 else 0.01) + s * 1e-6,
                              "sens_con_esp70": 1.0, "parametros": par, "sha256_pesos": "x"})
    sel = seleccionar(filas, cfg)
    assert sel["traza"]["criterio_2_3"]["arquitectura_elegida"] == "a"   # «c» tiene menos parámetros pero es tercera


def test_seleccion_real_es_igual_con_ambas_interpretaciones():
    import statistics
    sel = json.loads(ruta("registros/seleccion.json").read_text(encoding="utf-8"))
    conf = sel["traza"]["configuraciones"]
    mejor = max(c["auc_medio"] for c in conf.values())
    empatadas = [a for a, c in conf.items() if mejor - c["auc_medio"] < 0.005]
    smax = max(conf[a]["sens_esp70_media"] for a in empatadas)
    emp2 = [a for a in empatadas if smax - conf[a]["sens_esp70_media"] < 0.01]
    assert min(emp2, key=lambda a: conf[a]["parametros"]) == sel["traza"]["criterio_2_3"]["arquitectura_elegida"]
    assert statistics.median(sel["principal"]["aucs_semillas"]) == sel["principal"]["auc_validacion"]


# ------------------------------------------------------------------ umbrales: regla y precisión
def test_tau_reproduce_sens_090_con_las_puntuaciones_registradas():
    f = list(csv.DictReader(open(ruta("runs/efficientnet_b0_1e-04_1/pred_validacion.csv"), encoding="utf-8"))) \
        if ruta("runs/efficientnet_b0_1e-04_1/pred_validacion.csv").exists() else pytest.skip("runs/ no disponible")
    y = np.array([int(r["y"]) for r in f])
    s = np.array([float(r["score"]) for r in f])
    tau = 0.898767
    assert (s[y == 1] >= tau).mean() == 0.90 and (s[y == 0] < tau).mean() == 1.0
    # τ es el 11.º positivo de menor puntuación (90.º de mayor a menor): excluye 10 positivos
    assert int((s[y == 1] < tau).sum()) == 10 and np.sort(s[y == 1])[10] == tau


def test_comparacion_con_tau_depende_de_la_precision_de_la_puntuacion():
    """O29/NUEVO-04: τ se obtuvo de puntuaciones redondeadas a 6 decimales; una puntuación sin redondear
    0,8987666 queda por debajo de τ = 0,898767 aunque su valor redondeado sea igual a τ."""
    tau = 0.898767
    sin_redondeo = 0.8987666
    assert sin_redondeo < tau and round(sin_redondeo, 6) >= tau


# ------------------------------------------------------------------ entradas inválidas
def test_archivo_corrupto_no_se_procesa_en_silencio(tmp_path):
    from src.prototipo.app import Prototipo
    p = tmp_path / "corrupto.png"
    p.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 20)
    with pytest.raises(Exception):
        Prototipo.leer_imagen(p)


def test_archivo_vacio_no_se_procesa_en_silencio(tmp_path):
    from src.prototipo.app import Prototipo
    p = tmp_path / "vacio.jpg"
    p.write_bytes(b"")
    with pytest.raises(Exception):
        Prototipo.leer_imagen(p)


def test_dicom_truncado_falla(tmp_path):
    import pydicom
    from pydicom.data import get_testdata_file
    from src.datos.conversion_dicom import dicom_a_matriz
    origen = Path(get_testdata_file("CT_small.dcm"))
    p = tmp_path / "truncado.dcm"
    p.write_bytes(origen.read_bytes()[:2000])
    with pytest.raises(Exception):
        dicom_a_matriz(pydicom.dcmread(p), {"lado": 512, "relleno": 0, "interpolacion": "bilineal"})
