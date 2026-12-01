"""Control de calidad de OE2 (Prompt 2, Fase 7): recálculo INDEPENDIENTE desde las predicciones guardadas.

No ejecuta inferencia. Usa implementaciones distintas de las del módulo (sklearn, statsmodels y una DeLong directa
O(m·n) con componentes de colocación) y compara con registros/resultados_internos.csv.
  env -u PYTHONPATH .venv/Scripts/python.exe -m oe2.pruebas.control_calidad_oe2
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
from scipy.stats import norm
from sklearn.metrics import average_precision_score, roc_auc_score
from statsmodels.stats.proportion import proportion_confint

from src.comun import ruta, sha256_archivo

TOL = 1e-9


def delong_directa(y, s):
    pos, neg = s[y == 1], s[y == 0]
    psi = (pos[:, None] > neg[None, :]).astype(float) + 0.5 * (pos[:, None] == neg[None, :])
    v10, v01 = psi.mean(1), psi.mean(0)
    a = psi.mean()
    var = v10.var(ddof=1) / len(pos) + v01.var(ddof=1) / len(neg)
    return a, var


def main() -> int:
    reg = json.loads(ruta("registros/registro_congelamiento.json").read_text(encoding="utf-8"))
    tau, tauy = reg["umbrales"]["tau"], reg["umbrales"]["tau_youden"]
    filas = list(csv.DictReader(open(ruta("oe2/predicciones/04_Predicciones_prueba_interna.csv"), encoding="utf-8")))
    lat = list(csv.DictReader(open(ruta("oe2/predicciones/09_Predicciones_TB_latente.csv"), encoding="utf-8")))
    res = {(r["analisis"], r["medida"], r["umbral"]): r for r in csv.DictReader(open(ruta("registros/resultados_internos.csv"), encoding="utf-8"))}
    sec = {r["arquitectura"]: r for r in csv.DictReader(open(ruta("registros/secundario_arquitecturas.csv"), encoding="utf-8"))}
    asign = {r["id"]: r["conjunto"] for r in csv.DictReader(open(ruta("registros/particion.csv"), encoding="utf-8"))}
    ch = []

    def chk(nombre, ok, detalle=""):
        ch.append({"control": nombre, "resultado": "aprobado" if ok else "FALLA", "detalle": detalle})

    ids_part = sorted(i for i, c in asign.items() if c == "prueba_interna")
    ids_lat = sorted(i for i, c in asign.items() if c == "latente_interna")
    por = {}
    for f in filas:
        por.setdefault(f["arquitectura"], []).append(f)
    for arq, ff in por.items():
        ids = sorted(f["id"] for f in ff)
        chk(f"{arq}: cada imagen de la partición una sola vez", ids == ids_part, f"n={len(ids)}")
        chk(f"{arq}: SHA del modelo = registro", {f["sha256_modelo"] for f in ff} == {m["sha256_pesos"] for m in [reg["modelo"]] + reg["modelos_secundarios"] if m["arquitectura"] == arq})
        okc = all(int(f["clase_predicha_tau"]) == int(float(f["puntuacion"]) >= tau) and int(f["clase_predicha_tauY"]) == int(float(f["puntuacion"]) >= tauy) for f in ff)
        chk(f"{arq}: clases = (puntuación ≥ umbral)", okc)
        okp = all(f["puntuacion"] == f"{float(f['puntuacion_bruta']):.6f}" for f in ff)
        chk(f"{arq}: puntuación oficial = bruta con 6 decimales (EN-01)", okp)
        okl = all(abs(1 / (1 + np.exp(-float(f["logit"]))) - float(f["puntuacion_bruta"])) < 1e-6 for f in ff)
        chk(f"{arq}: sigmoide(logit) = puntuación bruta", okl)
    chk("latentes: las 36 de la partición, una vez", sorted(f["id"] for f in lat) == ids_lat, f"n={len(lat)}")
    p = sorted(por["efficientnet_b0"], key=lambda f: f["id"])
    y = np.array([int(f["clase_referencia"]) for f in p])
    s = np.array([float(f["puntuacion"]) for f in p])
    chk("VP + FN = 164; VN + FP = 1 585; total = 1 749", (y == 1).sum() == 164 and (y == 0).sum() == 1585 and len(y) == 1749)
    a_sk = roc_auc_score(y, s)
    a_d, v_d = delong_directa(y, s)
    r = res[("principal", "auc_roc", "")]
    chk("AUC (sklearn) = AUC informado", abs(a_sk - float(r["estimacion"])) < TOL, f"{a_sk!r}")
    z = norm.ppf(0.975)
    chk("IC DeLong (implementación directa) = informado", abs(max(0, a_d - z * v_d ** .5) - float(r["li"])) < 1e-9 and abs(min(1, a_d + z * v_d ** .5) - float(r["ls"])) < 1e-9,
        f"li={max(0, a_d - z * v_d ** .5)!r}")
    for u, nu in ((tau, "0.898767"), (tauy, "0.051942")):
        pr = s >= u
        vp, fn, vn, fp = int((pr & (y == 1)).sum()), int((~pr & (y == 1)).sum()), int((~pr & (y == 0)).sum()), int((pr & (y == 0)).sum())
        an = "principal" if u == tau else "secundario"
        for med, k, n in (("sensibilidad", vp, vp + fn), ("especificidad", vn, vn + fp)):
            rr = res[(an, med, nu)]
            li, ls = proportion_confint(k, n, 0.05, method="wilson")
            chk(f"{med} con {nu}: recuento y Wilson (statsmodels)", int(rr["numerador"]) == k and int(rr["denominador"]) == n
                and abs(float(rr["li"]) - li) < 1e-9 and abs(float(rr["ls"]) - ls) < 1e-9, f"{k}/{n} [{li:.6f}; {ls:.6f}]")
        for cel, v in (("vp", vp), ("fn", fn), ("vn", vn), ("fp", fp)):
            chk(f"matriz {cel} con {nu}", int(res[("secundario", f"matriz_{cel}", nu)]["numerador"]) == v, str(v))
    chk("AUC-PR (precisión promedio, sklearn)", abs(average_precision_score(y, s) - float(res[("secundario", "auc_pr_precision_promedio", "")]["estimacion"])) < TOL)
    chk("Brier", abs(np.mean((s - y) ** 2) - float(res[("secundario", "brier", "")]["estimacion"])) < TOL)
    for arq in ("densenet121", "resnet50"):
        q = sorted(por[arq], key=lambda f: f["id"])
        s2 = np.array([float(f["puntuacion"]) for f in q])
        chk(f"AUC {arq} (sklearn)", abs(roc_auc_score(y, s2) - float(sec[arq]["auc"])) < TOL)
        chk(f"diferencia de AUC frente a {arq}", abs((a_sk - roc_auc_score(y, s2)) - float(sec[arq]["diferencia_vs_seleccionado"])) < TOL)
    sl = np.array([float(f["puntuacion"]) for f in lat])
    lr = {r["umbral"]: r for r in csv.DictReader(open(ruta("registros/latente_interna.csv"), encoding="utf-8"))}
    chk("latentes ≥ τ", int(lr["tau"]["clasificadas_positivas"]) == int((sl >= tau).sum()), str(int((sl >= tau).sum())))
    hashes = {m["archivo"]: sha256_archivo(ruta(m["archivo"])) == m["sha256_pesos"] for m in [reg["modelo"]] + reg["modelos_secundarios"]}
    chk("SHA de los modelos congelados sin cambios después de la evaluación", all(hashes.values()), str(hashes))
    out = {"n_controles": len(ch), "aprobados": sum(c["resultado"] == "aprobado" for c in ch), "controles": ch}
    Path(ruta("oe2/pruebas/control_calidad_oe2.json")).write_bytes((json.dumps(out, ensure_ascii=False, indent=1) + "\n").encode())
    print(f"{out['aprobados']}/{out['n_controles']} controles aprobados")
    for c in ch:
        if c["resultado"] != "aprobado":
            print("FALLA:", c)
    return 0 if out["aprobados"] == out["n_controles"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
