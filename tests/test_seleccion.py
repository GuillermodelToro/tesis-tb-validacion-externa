"""Paso 3.1: tres casos sintéticos de la regla de selección (Tabla 9)."""
import pytest

from src.comun import cargar_config
from src.modelos.seleccionar import EmpateNoResuelto, seleccionar

CFG = cargar_config("seleccion")
PARAMS = {"resnet50": 23_510_081, "densenet121": 6_954_881, "efficientnet_b0": 4_008_829}
LRS = (1e-4, 3e-4, 1e-3)


def ficha(aucs: dict, sens: dict | None = None) -> list[dict]:
    """aucs[arq][lr] = (auc_s1, auc_s2, auc_s3); sens[arq] = sens_con_esp70 de todas sus filas."""
    filas = []
    for arq, por_lr in aucs.items():
        for lr in LRS:
            for sem, auc in zip((1, 2, 3), por_lr[lr]):
                filas.append({"id_ejecucion": f"{arq}_{lr:.0e}_{sem}", "arquitectura": arq,
                              "tasa_aprendizaje": str(lr), "semilla": str(sem), "auc_validacion": str(auc),
                              "sens_con_esp70": str((sens or {}).get(arq, 0.9)),
                              "parametros": str(PARAMS[arq]), "sha256_pesos": f"sha-{arq}-{lr}-{sem}"})
    return filas


def base(auc_r, auc_d, auc_e):
    """Cada arquitectura: la tasa 3e-4 es la mejor, con AUC medio = auc_x."""
    def arq(a):
        return {1e-4: (a - .02, a - .02, a - .02), 3e-4: (a - .001, a, a + .001), 1e-3: (a - .03,) * 3}
    return {"resnet50": arq(auc_r), "densenet121": arq(auc_d), "efficientnet_b0": arq(auc_e)}


def test_ganador_claro():
    sel = seleccionar(ficha(base(0.95, 0.93, 0.92)), CFG)
    assert sel["principal"]["id_ejecucion"] == "resnet50_3e-04_2"          # semilla mediana
    assert sel["principal"]["tasa_aprendizaje"] == 3e-4
    assert {m["id_ejecucion"] for m in sel["secundarios"]} == {"densenet121_3e-04_2", "efficientnet_b0_3e-04_2"}
    assert sel["traza"]["criterio_2_3"]["resuelto_por"] == "auc_medio"


def test_empate_resuelto_por_sensibilidad():
    sel = seleccionar(ficha(base(0.950, 0.948, 0.90), sens={"resnet50": 0.80, "densenet121": 0.86}), CFG)
    assert sel["traza"]["criterio_2_3"]["empate_auc"]
    assert sel["traza"]["criterio_2_3"]["resuelto_por"] == "sensibilidad_con_esp70"
    assert sel["principal"]["id_ejecucion"].startswith("densenet121")


def test_empate_resuelto_por_parametros():
    sel = seleccionar(ficha(base(0.950, 0.90, 0.948), sens={"resnet50": 0.85, "efficientnet_b0": 0.855}), CFG)
    assert sel["traza"]["criterio_2_3"]["resuelto_por"] == "menos_parametros"
    assert sel["principal"]["id_ejecucion"].startswith("efficientnet_b0")   # 4,0 M < 23,5 M


def test_mejor_tasa_por_media_no_por_maximo():
    a = base(0.95, 0.93, 0.92)
    a["resnet50"][1e-3] = (0.99, 0.80, 0.80)      # máximo alto pero media baja
    sel = seleccionar(ficha(a), CFG)
    assert sel["principal"]["tasa_aprendizaje"] == 3e-4


def test_empate_exacto_de_tasas_detiene():
    a = base(0.95, 0.93, 0.92)
    a["resnet50"][1e-4] = a["resnet50"][3e-4]
    with pytest.raises(EmpateNoResuelto):
        seleccionar(ficha(a), CFG)
