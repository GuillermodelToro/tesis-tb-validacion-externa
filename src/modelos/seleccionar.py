"""Paso 3.1: regla de selección de la Tabla 9, aplicada tal cual a la ficha F.

1. Para cada arquitectura, la tasa con mayor AUC medio de validación en sus 3 semillas.
2. Entre arquitecturas, la de mayor AUC medio.
3. Si la diferencia entre las dos primeras es < 0,005, gana la de mayor sensibilidad media con
   especificidad ≥ 0,70; si esa diferencia también es < 0,01, gana la de menos parámetros.
4. Modelo final: la semilla cuyo AUC es la mediana de la configuración elegida.

A las otras dos arquitecturas se les aplican (1) y (4): son los modelos secundarios del OE2.
No cambian la selección.

Los empates exactos que la regla no resuelve detienen el paso (no se improvisa un desempate).

Uso:  python -m src.modelos.seleccionar
Escribe registros/seleccion.json (traza de cada paso) y la columna `seleccionada` de la ficha F.
"""
from __future__ import annotations

import csv
import io
import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime

from src.comun import cargar_config, ruta


class EmpateNoResuelto(RuntimeError):
    pass


def _f(x) -> float:
    return float(x)


def mejor_tasa(filas: list[dict]) -> tuple[float, dict]:
    """Criterio (1) para una arquitectura. Devuelve (lr elegida, traza)."""
    por_lr = defaultdict(list)
    for r in filas:
        por_lr[_f(r["tasa_aprendizaje"])].append(r)
    medias = {lr: statistics.fmean(_f(r["auc_validacion"]) for r in rs) for lr, rs in por_lr.items()}
    for lr, rs in por_lr.items():
        if len(rs) != 3:
            raise ValueError(f"{filas[0]['arquitectura']} lr={lr}: {len(rs)} semillas (se esperaban 3)")
    orden = sorted(medias, key=medias.get, reverse=True)
    if len(orden) > 1 and medias[orden[0]] == medias[orden[1]]:
        raise EmpateNoResuelto(f"{filas[0]['arquitectura']}: empate exacto de AUC medio entre tasas {orden[:2]}")
    return orden[0], {str(lr): round(m, 6) for lr, m in sorted(medias.items())}


def semilla_mediana(filas: list[dict]) -> dict:
    """Criterio (4): fila cuya AUC es la mediana de las 3 semillas."""
    orden = sorted(filas, key=lambda r: _f(r["auc_validacion"]))
    aucs = [_f(r["auc_validacion"]) for r in orden]
    if len(set(aucs)) < 3 and aucs[0] != aucs[2]:
        # dos semillas empatadas: si la mediana coincide con dos filas, no hay criterio preestablecido
        if aucs[1] in (aucs[0], aucs[2]):
            raise EmpateNoResuelto(f"Semilla mediana ambigua: AUC {aucs}")
    return orden[1]


def resumen_config(filas: list[dict]) -> dict:
    return {"auc_medio": statistics.fmean(_f(r["auc_validacion"]) for r in filas),
            "auc_de": statistics.stdev(_f(r["auc_validacion"]) for r in filas),
            "sens_esp70_media": statistics.fmean(_f(r["sens_con_esp70"]) for r in filas),
            "parametros": int(filas[0]["parametros"])}


def seleccionar(ficha: list[dict], cfg: dict) -> dict:
    por_arq = defaultdict(list)
    for r in ficha:
        por_arq[r["arquitectura"]].append(r)
    traza = {"criterio_1_tasa_por_arquitectura": {}, "configuraciones": {}}
    elegidas = {}
    for arq, filas in sorted(por_arq.items()):
        lr, medias = mejor_tasa(filas)
        conf = [r for r in filas if _f(r["tasa_aprendizaje"]) == lr]
        elegidas[arq] = (lr, conf)
        res = resumen_config(conf)
        traza["criterio_1_tasa_por_arquitectura"][arq] = {"auc_medio_por_tasa": medias, "tasa_elegida": lr}
        traza["configuraciones"][arq] = {k: (round(v, 6) if isinstance(v, float) else v) for k, v in res.items()}

    orden = sorted(elegidas, key=lambda a: resumen_config(elegidas[a][1])["auc_medio"], reverse=True)
    r1, r2 = (resumen_config(elegidas[a][1]) for a in orden[:2])
    dif_auc = r1["auc_medio"] - r2["auc_medio"]
    paso3 = {"orden_por_auc_medio": orden, "diferencia_auc_1_2": round(dif_auc, 6),
             "margen_auc": cfg["margen_empate_auc"]}
    ganadora = orden[0]
    if dif_auc < cfg["margen_empate_auc"]:
        dif_sens = r1["sens_esp70_media"] - r2["sens_esp70_media"]
        paso3.update(empate_auc=True, diferencia_sens_1_2=round(dif_sens, 6),
                     margen_sens=cfg["margen_empate_sensibilidad"])
        if abs(dif_sens) >= cfg["margen_empate_sensibilidad"]:
            ganadora = orden[0] if dif_sens > 0 else orden[1]
            paso3["resuelto_por"] = "sensibilidad_con_esp70"
        else:
            if r1["parametros"] == r2["parametros"]:
                raise EmpateNoResuelto("Empate en AUC, sensibilidad y parámetros")
            ganadora = orden[0] if r1["parametros"] < r2["parametros"] else orden[1]
            paso3["resuelto_por"] = "menos_parametros"
    else:
        paso3.update(empate_auc=False, resuelto_por="auc_medio")
    if ganadora == orden[0] and paso3.get("empate_auc") and paso3["resuelto_por"] == "sensibilidad_con_esp70":
        pass
    traza["criterio_2_3"] = paso3 | {"arquitectura_elegida": ganadora}

    modelos = {}
    for arq, (lr, conf) in elegidas.items():
        fila = semilla_mediana(conf)
        modelos[arq] = {"rol": "principal" if arq == ganadora else "secundario",
                        "id_ejecucion": fila["id_ejecucion"], "tasa_aprendizaje": lr,
                        "semilla": int(fila["semilla"]), "auc_validacion": _f(fila["auc_validacion"]),
                        "aucs_semillas": sorted(_f(r["auc_validacion"]) for r in conf),
                        "sha256_pesos": fila["sha256_pesos"]}
    traza["criterio_4_semilla_mediana"] = modelos
    return {"principal": modelos[ganadora], "secundarios": [m for a, m in modelos.items() if a != ganadora],
            "traza": traza}


def main() -> int:
    cfg = cargar_config("seleccion")
    p = ruta(cfg["ficha_entrenamiento"])
    with open(p, encoding="utf-8", newline="") as f:
        ficha = list(csv.DictReader(f))
    if len(ficha) != 27:
        print(f"DETENIDO: la ficha F tiene {len(ficha)} filas; hacen falta las 27 ejecuciones (paso 2.3).")
        return 2
    try:
        sel = seleccionar(ficha, cfg)
    except EmpateNoResuelto as e:
        print(f"DETENIDO: {e}. La regla de la Tabla 9 no lo resuelve; decidan los tesistas.")
        return 3
    sel["fecha"] = datetime.now().astimezone().isoformat(timespec="seconds")
    ruta(cfg["salida_seleccion"]).write_bytes((json.dumps(sel, ensure_ascii=False, indent=2) + "\n").encode())
    roles = {sel["principal"]["id_ejecucion"]: "principal"}
    roles |= {m["id_ejecucion"]: "secundario" for m in sel["secundarios"]}
    for r in ficha:
        r["seleccionada"] = roles.get(r["id_ejecucion"], "no")
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=list(ficha[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(ficha)
    p.write_bytes(buf.getvalue().encode("utf-8"))
    print(json.dumps({"principal": sel["principal"], "secundarios": sel["secundarios"],
                      "criterio_2_3": sel["traza"]["criterio_2_3"]}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
