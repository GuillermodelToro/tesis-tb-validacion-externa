"""Verificación de EN-01 (solo validación de desarrollo, 1 265 imágenes; NO toca la prueba interna).

Pregunta: ¿qué definición operativa de «puntuación» reproduce exactamente las clases con que se fijaron τ y τ′?
Los umbrales se calcularon (src/modelos/umbrales.py) sobre `runs/<id>/pred_validacion.csv`, que escribe
`src/modelos/entrenar.py` con `predecir(..., amp=cfg['amp'])` y formato `f"{s:.6f}"`.

Se reinfiere el modelo congelado dos veces con el MISMO código congelado (cargador sin aumento, tam_lote del YAML,
autocast FP16) y se comparan cuatro definiciones candidatas frente a las clases del registro:
  A) AMP sin redondeo; B) AMP redondeada a 6 decimales (= procedimiento congelado);
  C) FP32 sin redondeo; D) FP32 redondeada a 6 decimales.
Salida: auditoria_pre_oe2/evidencias/verificacion_en01.json
"""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

from src.comun import cargar_config, ruta
from src.datos.preprocesamiento import cargador, cargar_muestras
from src.modelos.entrenar import construir_modelo, predecir

R = Path(__file__).resolve().parents[2]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    cfg_e = cargar_config("entrenamiento")
    reg = json.loads((R / "registros/registro_congelamiento.json").read_text(encoding="utf-8"))
    umb = json.loads((R / "registros/umbrales.json").read_text(encoding="utf-8"))
    tau, tauy = float(umb["tau"]), float(umb["tau_youden"])
    pesos = R / "modelo_congelado/principal.pt"
    sha_esp = reg["modelo"]["sha256_pesos"]
    assert sha(pesos) == sha_esp, "SHA del modelo congelado no coincide"
    disp = torch.device("cuda")
    m = construir_modelo("efficientnet_b0", None)
    m.load_state_dict(torch.load(pesos, map_location="cpu", weights_only=True))
    m.to(disp)
    muestras = cargar_muestras("validacion_desarrollo")
    dl = cargador(muestras, cfg_e, entrenamiento=False, semilla=0)
    ids_reg, s_reg = {}, None
    with open(R / "runs/efficientnet_b0_1e-04_1/pred_validacion.csv", encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    reg_score = {r["id"]: float(r["score"]) for r in filas}
    reg_y = {r["id"]: int(r["y"]) for r in filas}
    corridas = []
    for k in range(2):
        y, s, idx = predecir(m, dl, disp, amp=bool(cfg_e["amp"]))
        corridas.append((y, s.astype(np.float64), idx))
    y, s_fp32, idx = predecir(m, dl, disp, amp=False)
    ids = [muestras[i].id for i in idx]
    s_reg = np.array([reg_score[i] for i in ids])
    yv = np.array([reg_y[i] for i in ids])
    assert (yv == y).all()
    s_amp1, s_amp2 = corridas[0][1], corridas[1][1]
    cands = {"A_amp_sin_redondeo": s_amp1, "B_amp_redondeo_6": np.round(s_amp1, 6),
             "C_fp32_sin_redondeo": s_fp32.astype(np.float64), "D_fp32_redondeo_6": np.round(s_fp32.astype(np.float64), 6)}
    res = {}
    for nom, s in cands.items():
        d = {}
        for tn, t in (("tau", tau), ("tau_youden", tauy)):
            cr, cc = s_reg >= t, s >= t
            dif = [ids[i] for i in np.where(cr != cc)[0]]
            vp, fn = int((cc & (yv == 1)).sum()), int((~cc & (yv == 1)).sum())
            vn, fp = int((~cc & (yv == 0)).sum()), int((cc & (yv == 0)).sum())
            d[tn] = {"cambios_clase_vs_registro": len(dif), "ids": dif, "VP": vp, "FN": fn, "VN": vn, "FP": fp}
        d["max_abs_vs_registro"] = float(np.abs(s - s_reg).max())
        res[nom] = d
    imax = int(np.argmax(np.abs(s_amp1 - s_reg)))
    out = {
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
        "conjunto": "validacion_desarrollo", "n": len(ids), "tau": tau, "tau_youden": tauy,
        "procedimiento_congelado": "src/modelos/entrenar.py::predecir(amp=configs/entrenamiento.yaml:amp) + formato f'{s:.6f}' (pred_validacion.csv)",
        "tam_lote": cfg_e["tam_lote"], "amp": cfg_e["amp"], "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__,
        "determinismo_amp_entre_corridas_max_abs": float(np.abs(s_amp1 - s_amp2).max()),
        "determinismo_amp_redondeo6_identico": bool((np.round(s_amp1, 6) == np.round(s_amp2, 6)).all()),
        "max_diferencia_amp_vs_registro": {"id": ids[imax], "registro": float(s_reg[imax]), "amp": float(s_amp1[imax]), "y": int(yv[imax])},
        "candidatas": res,
        "margen_minimo_a_tau_registro": float(np.min(np.abs(s_reg - tau)[s_reg != tau])) if (s_reg != tau).any() else None,
    }
    p = R / "auditoria_pre_oe2/evidencias/verificacion_en01.json"
    p.write_bytes((json.dumps(out, ensure_ascii=False, indent=1) + "\n").encode())
    print(json.dumps({k: (v if k != "candidatas" else {n: {t: c[t]["cambios_clase_vs_registro"] for t in ("tau", "tau_youden")} | {"max": c["max_abs_vs_registro"]} for n, c in v.items()}) for k, v in out.items()}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
