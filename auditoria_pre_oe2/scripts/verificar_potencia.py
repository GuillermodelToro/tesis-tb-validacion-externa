"""Auditoría pre-OE2 (O32): verificación reproducible del cálculo de tamaño muestral y potencia de HE1.
1) Ejecuta docs/calculos/calc_muestra_potencia.py en una copia temporal y compara con el JSON versionado.
2) Contraste independiente por simulación (modelo binormal de varianzas iguales; DeLong por muestra y
   z unilateral con varianzas sumadas, como en src/evaluacion/contrastes.py). Datos sintéticos.
Salida: auditoria_pre_oe2/evidencias/verificacion_potencia.json
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.stats import norm

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from src.evaluacion.contrastes import he1_z_unilateral  # noqa: E402
from src.evaluacion.delong import auc_delong  # noqa: E402

orig = json.loads((RAIZ / "docs/calculos/calc_muestra_potencia.json").read_text(encoding="utf-8"))
with tempfile.TemporaryDirectory() as d:
    shutil.copy(RAIZ / "docs/calculos/calc_muestra_potencia.py", d)
    subprocess.run([sys.executable, "calc_muestra_potencia.py"], cwd=d, capture_output=True, check=True)
    nuevo = json.loads((Path(d) / "calc_muestra_potencia.json").read_text(encoding="utf-8"))
res = {"recalculo_identico": nuevo == orig}


def simular(a_int, delta, n_int=(164, 1585), n_ext=(71, 196), reps=2000, semilla=2027):
    rng = np.random.default_rng(semilla)
    d_i, d_e = norm.ppf(a_int) * np.sqrt(2), norm.ppf(a_int - delta) * np.sqrt(2)   # AUC = Φ(d/√2)
    rech = 0
    for _ in range(reps):
        yi = np.r_[np.ones(n_int[0]), np.zeros(n_int[1])]
        si = np.r_[rng.normal(d_i, 1, n_int[0]), rng.normal(0, 1, n_int[1])]
        ye = np.r_[np.ones(n_ext[0]), np.zeros(n_ext[1])]
        se = np.r_[rng.normal(d_e, 1, n_ext[0]), rng.normal(0, 1, n_ext[1])]
        ri, re_ = auc_delong(yi, si), auc_delong(ye, se)
        rech += he1_z_unilateral(ri["auc"], ri["varianza"], re_["auc"], re_["varianza"])["rechaza_h0"]
    return rech / reps


comp = []
for a, dl in ((0.95, 0.08), (0.95, 0.05), (0.98, 0.05), (0.90, 0.10)):
    analitica = next(f for f in orig["potencia_he1"] if f["auc_interno_supuesto"] == a)[f"potencia_delta_{dl:.2f}"]
    comp.append({"auc_interno": a, "delta": dl, "potencia_analitica_hanley_mcneil": analitica,
                 "potencia_simulada_delong_binormal": round(simular(a, dl), 3), "repeticiones": 2000, "semilla": 2027})
res["comparacion_potencia"] = comp
res["nota"] = ("La simulación usa un modelo binormal de varianzas iguales; Hanley y McNeil suponen una distribución "
               "exponencial. Con AUC altos la varianza binormal es menor, por lo que la potencia analítica informada resulta conservadora; la potencia depende del supuesto de distribución.")
(RAIZ / "auditoria_pre_oe2/evidencias/verificacion_potencia.json").write_bytes((json.dumps(res, ensure_ascii=False, indent=1) + "\n").encode())
print(json.dumps(res, ensure_ascii=False, indent=1))
