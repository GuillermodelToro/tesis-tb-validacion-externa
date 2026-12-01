"""Auditoría pre-OE2: reproducción técnica controlada y controles exploratorios SOLO con la
validación de desarrollo (1 265 imágenes, ya usada para la selección). No abre la prueba interna
ni las latentes; no modifica pesos ni registros (los .pt se cargan en memoria tras verificar SHA-256).

1. Reinferencia del modelo principal y de los secundarios en modo AMP (igual que `predecir`) y
   comparación con runs/*/pred_validacion.csv.
2. Modo FP32 (como el prototipo Gradio) frente a AMP: diferencias y concordancia de clase cerca de τ y τ′.
3. Controles de dependencia de regiones no pulmonares (copias en memoria): centro enmascarado y
   bordes enmascarados.
Salidas: auditoria_pre_oe2/evidencias/controles_desarrollo.json y manifiestos/controles_desarrollo_puntuaciones.csv
"""
from __future__ import annotations

import csv
import io
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from sklearn.metrics import roc_auc_score  # noqa: E402

from src.comun import cargar_config, sha256_archivo  # noqa: E402
from src.datos.preprocesamiento import cargar_muestras, transformacion  # noqa: E402
from src.modelos.entrenar import construir_modelo  # noqa: E402

AUD = RAIZ / "auditoria_pre_oe2"
reg = json.loads((RAIZ / "registros/registro_congelamiento.json").read_text(encoding="utf-8"))
tau, tau_y = reg["umbrales"]["tau"], reg["umbrales"]["tau_youden"]
cfg_e = cargar_config("entrenamiento")
tf = transformacion(cfg_e, entrenamiento=False)
disp = torch.device("cuda")
muestras = cargar_muestras("validacion_desarrollo")          # protegido: no admite prueba interna
y = np.array([m.y for m in muestras])
grises = []
for m in muestras:
    with Image.open(m.ruta) as im:
        grises.append(im.convert("L"))


def cargar(info):
    p = RAIZ / info["archivo"]
    assert sha256_archivo(p) == info["sha256_pesos"], f"SHA distinto: {p}"
    mod = construir_modelo(info["arquitectura"], None)
    mod.load_state_dict(torch.load(p, map_location="cpu", weights_only=True))
    return mod.to(disp).eval()


def mascara(g: Image.Image, modo: str) -> Image.Image:
    a = np.asarray(g).copy()
    relleno = np.uint8(np.median(a))
    b = int(0.10 * a.shape[0])
    if modo == "centro_enmascarado":          # quedan solo los bordes (10 %) y sus marcas
        a[b:-b, b:-b] = relleno
    elif modo == "bordes_enmascarados":       # queda solo la región central (tórax)
        c = a.copy()
        a[:] = relleno
        a[b:-b, b:-b] = c[b:-b, b:-b]
    return Image.fromarray(a)


@torch.no_grad()
def inferir(mod, imgs, amp: bool, lote=32):
    out = []
    for i in range(0, len(imgs), lote):
        x = torch.stack([tf(g) for g in imgs[i:i + lote]]).to(disp)
        with torch.autocast(device_type="cuda", dtype=torch.float16, enabled=amp):
            lg = mod(x).squeeze(1)
        out.append(torch.sigmoid(lg.float()).cpu().numpy())
    return np.concatenate(out).astype(np.float64)


def leer_pred(id_ej):
    f = list(csv.DictReader(open(RAIZ / "runs" / id_ej / "pred_validacion.csv", encoding="utf-8", newline="")))
    assert [r["id"] for r in f] == [m.id for m in muestras]
    return np.array([float(r["score"]) for r in f])


def concord(a, b, t):
    return int(((a >= t) != (b >= t)).sum())


res = {"conjunto": "validacion_desarrollo", "n": len(y), "n_pos": int(y.sum()),
       "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__}
filas = {m.id: {"id": m.id, "y": m.y} for m in muestras}
modelos = [reg["modelo"]] + reg["modelos_secundarios"]
for info in modelos:
    mod = cargar(info)
    t0 = time.perf_counter()
    s_amp = inferir(mod, grises, amp=True)
    t_amp = time.perf_counter() - t0
    reg_s = leer_pred(info["id_ejecucion"])
    r = {"id_ejecucion": info["id_ejecucion"],
         "amp_vs_registro_max_abs": float(np.abs(np.round(s_amp, 6) - reg_s).max()),
         "amp_vs_registro_media_abs": float(np.abs(np.round(s_amp, 6) - reg_s).mean()),
         "auc_amp_reinferido": float(roc_auc_score(y, s_amp)),
         "auc_registro_redondeado": float(roc_auc_score(y, reg_s)),
         "seg_amp_1265": round(t_amp, 2)}
    if info is reg["modelo"]:
        s32 = inferir(mod, grises, amp=False)
        d = np.abs(s32 - s_amp)
        cerca = np.abs(s_amp - tau) < 0.01
        r |= {"fp32_vs_amp_max_abs": float(d.max()), "fp32_vs_amp_media_abs": float(d.mean()),
              "fp32_vs_registro_max_abs": float(np.abs(np.round(s32, 6) - reg_s).max()),
              "cambios_clase_tau_fp32_vs_amp": concord(s32, s_amp, tau),
              "cambios_clase_tau_youden_fp32_vs_amp": concord(s32, s_amp, tau_y),
              "cambios_clase_tau_reinferido_vs_registro": concord(s_amp, reg_s, tau),
              "cambios_clase_tau_youden_reinferido_vs_registro": concord(s_amp, reg_s, tau_y),
              "casos_a_menos_de_0_01_de_tau": [{"id": muestras[i].id, "y": int(y[i]), "registro": float(reg_s[i]),
                                                 "amp": round(float(s_amp[i]), 7), "fp32": round(float(s32[i]), 7)}
                                                for i in np.where(cerca)[0]],
              "casos_a_menos_de_0_01_de_tau_youden": [{"id": muestras[i].id, "y": int(y[i]), "registro": float(reg_s[i]),
                                                        "amp": round(float(s_amp[i]), 7), "fp32": round(float(s32[i]), 7)}
                                                       for i in np.where(np.abs(s_amp - tau_y) < 0.01)[0]]}
        for i, m in enumerate(muestras):
            filas[m.id] |= {"registro": reg_s[i], "amp": round(float(s_amp[i]), 7), "fp32": round(float(s32[i]), 7)}
        ctrl = {}
        for modo in ("centro_enmascarado", "bordes_enmascarados"):
            sm = inferir(mod, [mascara(g, modo) for g in grises], amp=True)
            ctrl[modo] = {"auc": float(roc_auc_score(y, sm)), "sens_tau": float((sm[y == 1] >= tau).mean()),
                          "esp_tau": float((sm[y == 0] < tau).mean()),
                          "mediana_pos": float(np.median(sm[y == 1])), "mediana_neg": float(np.median(sm[y == 0]))}
            for i, m in enumerate(muestras):
                filas[m.id][modo] = round(float(sm[i]), 7)
        ctrl["original_amp"] = {"auc": float(roc_auc_score(y, s_amp)), "sens_tau": float((s_amp[y == 1] >= tau).mean()),
                                "esp_tau": float((s_amp[y == 0] < tau).mean())}
        ctrl["definicion"] = ("Relleno con la mediana de gris de cada imagen. 'centro_enmascarado': se borra el "
                              "rectángulo central (80 % × 80 %) y quedan los bordes; 'bordes_enmascarados': se borra el "
                              "marco exterior del 10 %. Copias en memoria; no se guardan imágenes.")
        res["controles_enmascarado"] = ctrl
    res.setdefault("reinferencia", []).append(r)
    del mod
    torch.cuda.empty_cache()

lista = list(filas.values())
buf = io.StringIO(newline="")
w = csv.DictWriter(buf, fieldnames=list(lista[0]), lineterminator="\n")
w.writeheader()
w.writerows(lista)
(AUD / "manifiestos/controles_desarrollo_puntuaciones.csv").write_bytes(buf.getvalue().encode())
(AUD / "evidencias/controles_desarrollo.json").write_bytes((json.dumps(res, ensure_ascii=False, indent=1) + "\n").encode())
print(json.dumps(res, ensure_ascii=False, indent=1))
