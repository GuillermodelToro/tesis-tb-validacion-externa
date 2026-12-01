"""Genera los entregables tabulares de OE2 (Prompt 2, §12) a partir de los registros oficiales, sin inferencia.

  env -u PYTHONPATH .venv/Scripts/python.exe -m oe2.generar_entregables
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from src.comun import ruta, sha256_archivo

O = ruta("oe2")


def leer(p):
    return list(csv.DictReader(open(ruta(p), encoding="utf-8")))


def escribir(p: Path, filas, campos=None):
    p.parent.mkdir(parents=True, exist_ok=True)
    b = io.StringIO(newline="")
    w = csv.DictWriter(b, fieldnames=campos or list(filas[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(filas)
    p.write_bytes(b.getvalue().encode("utf-8"))


def c(v, n=4):
    return f"{float(v):.{n}f}".replace(".", ",")


def main() -> int:
    res = leer("registros/resultados_internos.csv")
    escribir(O / "05_Metricas_principales_OE2.csv", [r for r in res if r["analisis"] == "principal"])
    escribir(O / "06_Metricas_secundarias_OE2.csv", [r for r in res if r["analisis"] != "principal"])
    man = json.loads(ruta("registros/evaluacion_interna.json").read_text(encoding="utf-8"))
    cal = {"metodo": "Regresión logística de la clase de referencia sobre logit(puntuación); puntuaciones acotadas a [1e-6; 1-1e-6] solo para el logit; intercepto con offset (calibration-in-the-large). Descriptivo: no se recalibra.",
           "n": 1749, "n_pos": 164, "resultado": man["calibracion"], "curva_deciles": man["curva_calibracion"],
           "brier": next(r for r in res if r["medida"] == "brier")}
    (O / "07_Resultados_calibracion.json").write_bytes((json.dumps(cal, ensure_ascii=False, indent=1) + "\n").encode())
    escribir(O / "08_Comparacion_arquitecturas.csv", leer("registros/secundario_arquitecturas.csv"))
    (O / "12_Manifiesto_ejecucion.json").write_bytes((json.dumps(man, ensure_ascii=False, indent=1) + "\n").encode())
    # Tablas para el informe (formato con coma decimal)
    d = {(r["medida"], r["umbral"]): r for r in res}
    T = []
    for etq, k in (("AUC-ROC", ("auc_roc", "")), ("Sensibilidad (τ)", ("sensibilidad", "0.898767")), ("Especificidad (τ)", ("especificidad", "0.898767"))):
        r = d[k]
        T.append({"Medida": etq, "Estimación": c(r["estimacion"]), "IC 95 %": f"{c(r['li'])} – {c(r['ls'])}", "Método": r["metodo_ic"],
                  "n": f"{r['numerador']}/{r['denominador']}" if r["numerador"] else r["denominador"]})
    escribir(O / "tablas/tabla_metricas_principales.csv", T)
    T2 = []
    for etq, med in (("VPP", "vpp"), ("VPN", "vpn"), ("Exactitud", "exactitud"), ("F1", "f1")):
        for u, nu in (("τ", "0.898767"), ("τ′", "0.051942")):
            r = d[(med, nu)]
            T2.append({"Medida": f"{etq} ({u})", "Estimación": c(r["estimacion"]), "IC 95 %": f"{c(r['li'])} – {c(r['ls'])}", "Método": r["metodo_ic"]})
    for etq, med in (("Sensibilidad (τ′)", "sensibilidad"), ("Especificidad (τ′)", "especificidad")):
        r = d[(med, "0.051942")]
        T2.append({"Medida": etq, "Estimación": c(r["estimacion"]), "IC 95 %": f"{c(r['li'])} – {c(r['ls'])}", "Método": "Wilson"})
    for etq, med in (("AUC-PR (precisión promedio)", "auc_pr_precision_promedio"), ("Puntaje de Brier", "brier")):
        r = d[(med, "")]
        T2.append({"Medida": etq, "Estimación": c(r["estimacion"]), "IC 95 %": f"{c(r['li'])} – {c(r['ls'])}", "Método": "Bootstrap estratificado (2 000; semilla 2027)"})
    r = d[("calibracion_pendiente", "")]
    T2.append({"Medida": "Pendiente de calibración", "Estimación": c(r["estimacion"], 2), "IC 95 %": f"{c(r['li'], 2)} – {c(r['ls'], 2)}", "Método": "Regresión logística (Wald)"})
    r = d[("calibracion_intercepto", "")]
    T2.append({"Medida": "Intercepto de calibración", "Estimación": c(r["estimacion"], 2), "IC 95 %": "—", "Método": "Regresión logística con offset"})
    escribir(O / "tablas/tabla_metricas_secundarias.csv", T2)
    sec = leer("registros/secundario_arquitecturas.csv")
    nom = {"efficientnet_b0": "EfficientNet-B0 (seleccionado)", "densenet121": "DenseNet121", "resnet50": "ResNet50"}
    escribir(O / "tablas/tabla_arquitecturas.csv", [{"Arquitectura": nom[r["arquitectura"]], "AUC-ROC": c(r["auc"]), "IC 95 % (DeLong)": f"{c(r['li'])} – {c(r['ls'])}",
                                                     "Diferencia frente al seleccionado": c(r["diferencia_vs_seleccionado"], 5) if r["diferencia_vs_seleccionado"] else "—",
                                                     "p (DeLong pareada, exploratorio)": c(r["p_bilateral"], 3) if r["p_bilateral"] else "—"}
                                                    for r in sorted(sec, key=lambda r: r["rol"] != "seleccionado")])
    # Hashes
    archivos = sorted({*(ruta(v["ruta"]) for v in man["salidas"].values()), *O.rglob("*.csv"), *O.rglob("*.json"), *O.rglob("*.png"),
                       *O.rglob("*.svg"), *O.rglob("*.md"), ruta("registros/evaluacion_interna.json"), ruta("registros/H3_declaracion_provisional.json"),
                       ruta("registros/decisiones_pre_oe2.json"), ruta("src/evaluacion/inferencia.py"), ruta("src/evaluacion/resultados_oe2.py"),
                       ruta("src/evaluacion/figuras_oe2.py"), ruta("configs/evaluacion.yaml"),
                       *(ruta(m["archivo"]) for m in [man["modelos"][0]] + man["modelos"][1:])})
    lineas = [f"{sha256_archivo(p)}  {p.relative_to(ruta('.')).as_posix()}" for p in archivos if p.is_file() and p.name != "13_Hashes_SHA256.txt"]
    (O / "13_Hashes_SHA256.txt").write_bytes(("\n".join(lineas) + "\n").encode())
    print("entregables generados;", len(lineas), "hashes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
