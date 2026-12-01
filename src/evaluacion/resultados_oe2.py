"""OE2: medidas a partir de las predicciones guardadas (no ejecuta inferencia).

Se separa de la inferencia para que las cifras se puedan recalcular desde `04_Predicciones_prueba_interna.csv`
sin volver a puntuar ninguna imagen (control de calidad, Prompt 2, Fase 7).
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np
from sklearn.metrics import auc as area, precision_recall_curve

from src.evaluacion.bootstrap import auc_pr, bootstrap_estratificado
from src.evaluacion.calibracion import calibracion, curva_calibracion
from src.evaluacion.delong import auc_delong, delong_pareada
from src.evaluacion.metricas import brier, matriz_confusion, medidas_en_umbral, wilson

PRINCIPAL = "efficientnet_b0"
CAMPOS = ["analisis", "modelo", "medida", "umbral", "estimacion", "li", "ls", "metodo_ic",
          "numerador", "denominador", "estado", "nota"]


def leer_predicciones(path: Path) -> dict[str, dict]:
    """Devuelve {arquitectura: {'ids', 'y', 's'}} ordenado por id, con la puntuación oficial (EN-01)."""
    out: dict[str, dict] = {}
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            d = out.setdefault(r["arquitectura"], {"ids": [], "y": [], "s": []})
            d["ids"].append(r["id"])
            d["y"].append(int(r["clase_referencia"]))
            d["s"].append(float(r["puntuacion"]) if r["puntuacion"] not in ("", "nan") else math.nan)
    for d in out.values():
        orden = np.argsort(d["ids"])
        d["ids"] = [d["ids"][i] for i in orden]
        d["y"], d["s"] = np.asarray(d["y"])[orden], np.asarray(d["s"], float)[orden]
    return out


def _fila(analisis, modelo, medida, est, li=None, ls=None, metodo="", num=None, den=None, umbral=None,
          estado="estimado", nota=""):
    def f(v):
        return "" if v is None or (isinstance(v, float) and math.isnan(v)) else repr(float(v)) if isinstance(v, float) else str(v)
    return dict(zip(CAMPOS, [analisis, modelo, medida, f(umbral), f(est), f(li), f(ls), metodo, f(num), f(den), estado, nota]))


def auc_pr_trapecio(y, s) -> float:
    p, r, _ = precision_recall_curve(y, s)
    return float(area(r, p))


def medidas_principales(y, s, tau: float, tauy: float, cfg: dict, modelo: str = PRINCIPAL) -> tuple[list[dict], dict]:
    y, s = np.asarray(y).astype(int), np.asarray(s, float)
    filas, extra = [], {}
    b = cfg["bootstrap"]
    # AUC-ROC (DeLong); EN-06: si la varianza es nula, IC no estimable + bootstrap complementario
    d = auc_delong(y, s, cfg["nivel_confianza"])
    if d["degenerado"]:
        filas.append(_fila("principal", modelo, "auc_roc", d["auc"], metodo="DeLong", num=None, den=len(y),
                           estado="ic_no_estimable", nota="varianza de DeLong nula (separación perfecta); no implica ausencia de incertidumbre"))
        bb = bootstrap_estratificado(y, s, lambda a, c: float(auc_delong(a, c)["auc"]), b["n_remuestreos"], b["semilla"])
        filas.append(_fila("complementario", modelo, "auc_roc", bb["estimacion"], bb["li"], bb["ls"], "bootstrap percentil estratificado"))
    else:
        filas.append(_fila("principal", modelo, "auc_roc", d["auc"], d["li"], d["ls"], "DeLong", den=len(y),
                           nota=f"ee={d['ee']:.6g}; n_pos={d['n_pos']}; n_neg={d['n_neg']}"))
    extra["delong"] = d
    # Medidas en los umbrales: τ principal; τ′ secundario preespecificado (registro de congelamiento, D-H11)
    for nombre_u, u, tipo in (("tau", tau, "principal"), ("tau_youden", tauy, "secundario")):
        m = medidas_en_umbral(y, s, u, cfg["nivel_confianza"])
        extra[f"umbral_{nombre_u}"] = m
        cuentas = {"sensibilidad": (m["vp"], m["vp"] + m["fn"]), "especificidad": (m["vn"], m["vn"] + m["fp"]),
                   "vpp": (m["vp"], m["vp"] + m["fp"]), "vpn": (m["vn"], m["vn"] + m["fn"]),
                   "exactitud": (m["vp"] + m["vn"], len(y))}
        for med, (k, n) in cuentas.items():
            an = tipo if med in ("sensibilidad", "especificidad") else ("secundario" if tipo == "principal" else tipo)
            if n == 0:
                filas.append(_fila(an, modelo, med, None, umbral=u, num=k, den=n, estado="no_estimable", nota="denominador cero"))
            else:
                filas.append(_fila(an, modelo, med, m[med], m[f"{med}_li"], m[f"{med}_ls"], "Wilson", k, n, u))
        bf = bootstrap_estratificado(y, s, lambda a, c, u=u: _f1(a, c, u), b["n_remuestreos"], b["semilla"])
        filas.append(_fila("secundario", modelo, "f1", m["f1"], bf["li"], bf["ls"], "bootstrap percentil estratificado", umbral=u))
        for celda in ("vp", "fn", "vn", "fp"):
            filas.append(_fila("secundario", modelo, f"matriz_{celda}", None, num=m[celda], umbral=u, metodo="recuento"))
    # AUC-PR = precisión promedio (average precision, escalonada; definición del módulo). Trapecio: complementario
    ap = bootstrap_estratificado(y, s, auc_pr, b["n_remuestreos"], b["semilla"])
    filas.append(_fila("secundario", modelo, "auc_pr_precision_promedio", ap["estimacion"], ap["li"], ap["ls"],
                       "bootstrap percentil estratificado", nota=f"prevalencia de referencia={y.mean():.6f}"))
    filas.append(_fila("complementario", modelo, "auc_pr_trapecio", auc_pr_trapecio(y, s), metodo="",
                       nota="interpolación lineal; puede sobrestimar respecto de la precisión promedio"))
    # Calibración (descriptiva; logit acotado solo aquí)
    bs = bootstrap_estratificado(y, s, brier, b["n_remuestreos"], b["semilla"])
    filas.append(_fila("secundario", modelo, "brier", bs["estimacion"], bs["li"], bs["ls"], "bootstrap percentil estratificado"))
    c = calibracion(y, s)
    extra["calibracion"] = c
    extra["curva_calibracion"] = curva_calibracion(y, s, cfg["calibracion"]["n_bins_curva"])
    if c["separacion"] or not c["convergio"]:
        for med in ("calibracion_intercepto", "calibracion_pendiente"):
            filas.append(_fila("secundario", modelo, med, None, metodo="regresión logística (logit acotado)",
                               estado="no_estimable", nota=f"separacion={c['separacion']}; convergio={c['convergio']}; avisos={c['avisos']}"))
    else:
        filas.append(_fila("secundario", modelo, "calibracion_intercepto", c["intercepto"], metodo="regresión logística con offset"))
        filas.append(_fila("secundario", modelo, "calibracion_pendiente", c["pendiente"], c["pendiente_li"], c["pendiente_ls"],
                           "Wald (regresión logística)", nota=f"avisos={c['avisos']}"))
    return filas, extra


def _f1(y, s, u):
    m = matriz_confusion(y, s, u)
    d = 2 * m["vp"] + m["fp"] + m["fn"]
    return 2 * m["vp"] / d if d else float("nan")


def comparacion_arquitecturas(pred: dict, nivel: float) -> list[dict]:
    """Secundario descriptivo (Tabla 8): AUC por arquitectura y diferencias pareadas por DeLong frente al
    modelo seleccionado. Sin ajuste por multiplicidad: no es un contraste de hipótesis del estudio."""
    filas = []
    p = pred[PRINCIPAL]
    for arq, d in sorted(pred.items()):
        assert d["ids"] == p["ids"] and (d["y"] == p["y"]).all(), "las arquitecturas no puntuaron las mismas imágenes"
        a = auc_delong(d["y"], d["s"], nivel)
        fila = {"arquitectura": arq, "rol": "seleccionado" if arq == PRINCIPAL else "secundario", "n": len(d["y"]),
                "auc": repr(float(a["auc"])), "li": repr(float(a["li"])), "ls": repr(float(a["ls"])), "ic_degenerado": a["degenerado"],
                "diferencia_vs_seleccionado": "", "ee_diferencia": "", "z": "", "p_bilateral": "", "contraste_estimable": ""}
        if arq != PRINCIPAL:
            c = delong_pareada(p["y"], p["s"], d["s"])
            fila.update({"diferencia_vs_seleccionado": repr(float(c["diferencia"])), "ee_diferencia": repr(float(c["ee_diferencia"])),
                         "z": repr(float(c["z"])), "p_bilateral": repr(float(c["p_bilateral"])) if c["estimable"] else "",
                         "contraste_estimable": c["estimable"]})
        filas.append(fila)
    return filas


def latente(s, tau: float, tauy: float, nivel: float) -> list[dict]:
    s = np.asarray(s, float)
    filas = []
    for nombre, u in (("tau", tau), ("tau_youden", tauy)):
        k, n = int((s >= u).sum()), len(s)
        p, li, ls = wilson(k, n, nivel)
        filas.append({"umbral": nombre, "valor_umbral": u, "clasificadas_positivas": k, "n": n,
                      "proporcion": repr(float(p)), "li": repr(float(li)), "ls": repr(float(ls)), "metodo_ic": "Wilson"})
    q = np.quantile(s, [0, .25, .5, .75, 1])
    filas.append({"umbral": "distribucion", "valor_umbral": "", "clasificadas_positivas": "", "n": len(s),
                  "proporcion": "", "li": "", "ls": "",
                  "metodo_ic": "min/q1/mediana/q3/max=" + "/".join(f"{v:.6f}" for v in q)})
    return filas


def escribir_csv(path: Path, filas: list[dict]) -> None:
    import io
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=list(filas[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(filas)
    path.write_bytes(buf.getvalue().encode("utf-8"))
