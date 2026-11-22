"""Paso 3.2: umbrales τ y τ′ en las predicciones de validación del modelo elegido.

- τ: el **mayor** umbral con sensibilidad ≥ 0,90 (regla: puntuación ≥ umbral → positiva).
- τ′: umbral de Youden (máximo de sensibilidad + especificidad − 1). Si varios umbrales empatan,
  se toma el mayor (decisión registrada en el plan v1.4).
Se informan la sensibilidad y la especificidad de validación de cada uno, aunque la
especificidad con τ sea menor que 0,70.

Uso:  python -m src.modelos.umbrales
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import datetime

import numpy as np

from src.comun import cargar_config, ruta


def _sens_esp(y, s, t):
    pred = s >= t
    return float(pred[y == 1].mean()), float((~pred[y == 0]).mean())


def tau_sensibilidad(y, s, objetivo: float) -> float:
    y, s = np.asarray(y).astype(int), np.asarray(s, float)
    for t in np.unique(s)[::-1]:              # de mayor a menor: el primero que cumple es el mayor
        if _sens_esp(y, s, t)[0] >= objetivo:
            return float(t)
    raise ValueError("Ningún umbral alcanza la sensibilidad objetivo")


def tau_youden(y, s) -> float:
    y, s = np.asarray(y).astype(int), np.asarray(s, float)
    mejor_t, mejor_j = None, -np.inf
    for t in np.unique(s)[::-1]:
        se, sp = _sens_esp(y, s, t)
        if se + sp - 1 > mejor_j + 1e-12:     # empate → se queda el mayor (visto primero)
            mejor_t, mejor_j = float(t), se + sp - 1
    return mejor_t


def fijar_umbrales(y, s, objetivo: float) -> dict:
    y, s = np.asarray(y).astype(int), np.asarray(s, float)
    t, ty = tau_sensibilidad(y, s, objetivo), tau_youden(y, s)
    se_t, sp_t = _sens_esp(y, s, t)
    se_y, sp_y = _sens_esp(y, s, ty)
    return {"tau": t, "tau_sensibilidad_validacion": se_t, "tau_especificidad_validacion": sp_t,
            "tau_youden": ty, "tau_youden_sensibilidad_validacion": se_y,
            "tau_youden_especificidad_validacion": sp_y, "n_pos": int(y.sum()), "n_neg": int((1 - y).sum())}


def main() -> int:
    cfg = cargar_config("seleccion")
    sel = json.loads(ruta(cfg["salida_seleccion"]).read_text(encoding="utf-8"))
    d = ruta(cargar_config("entrenamiento")["dir_runs"]) / sel["principal"]["id_ejecucion"]
    with open(d / "pred_validacion.csv", encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    y = np.array([int(r["y"]) for r in filas])
    s = np.array([float(r["score"]) for r in filas])
    u = fijar_umbrales(y, s, cfg["sensibilidad_objetivo_tau"])
    u |= {"modelo": sel["principal"]["id_ejecucion"], "fuente": "pred_validacion.csv (validación de desarrollo)",
          "fecha": datetime.now().astimezone().isoformat(timespec="seconds")}
    ruta(cfg["salida_umbrales"]).write_bytes((json.dumps(u, ensure_ascii=False, indent=2) + "\n").encode())
    print(json.dumps(u, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
