"""Auditoría pre-OE2 (D06, O40, O43): paridad PyTorch–ONNX en la validación de desarrollo completa
(1 265 imágenes). Entorno aparte `.venv-onnx` (no altera requirements.lock). Solo lectura.
Compara: ONNX (CPU) frente a PyTorch FP32 (CPU) y frente a la puntuación registrada (AMP, 6 decimales).
Salida: auditoria_pre_oe2/evidencias/paridad_onnx_desarrollo.json
Uso: env -u PYTHONPATH .venv-onnx/Scripts/python.exe auditoria_pre_oe2/scripts/paridad_onnx.py
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from src.comun import cargar_config, sha256_archivo  # noqa: E402
from src.datos.preprocesamiento import cargar_muestras, transformacion  # noqa: E402
from src.modelos.entrenar import construir_modelo  # noqa: E402

reg = json.loads((RAIZ / "registros/registro_congelamiento.json").read_text(encoding="utf-8"))
web = json.loads((RAIZ / "registros/modelo_web.json").read_text(encoding="utf-8"))
tau, tau_y = reg["umbrales"]["tau"], reg["umbrales"]["tau_youden"]
onnx_p = RAIZ / "modelo_congelado/principal_web.onnx"
assert sha256_archivo(onnx_p) == web["sha256"]
assert sha256_archivo(RAIZ / reg["modelo"]["archivo"]) == reg["modelo"]["sha256_pesos"]
t0 = time.perf_counter()
so = ort.InferenceSession(str(onnx_p), providers=["CPUExecutionProvider"])
t_carga = time.perf_counter() - t0
mod = construir_modelo(reg["modelo"]["arquitectura"], None)
mod.load_state_dict(torch.load(RAIZ / reg["modelo"]["archivo"], map_location="cpu", weights_only=True))
mod.eval()
tf = transformacion(cargar_config("entrenamiento"), entrenamiento=False)
muestras = cargar_muestras("validacion_desarrollo")
regs = {r["id"]: float(r["score"]) for r in csv.DictReader(open(RAIZ / "runs" / reg["modelo"]["id_ejecucion"] / "pred_validacion.csv", encoding="utf-8"))}
s_onnx, s_pt, s_reg, y, t_inf = [], [], [], [], []
torch.set_num_threads(8)
with torch.no_grad():
    for m in muestras:
        with Image.open(m.ruta) as im:
            g = im.convert("L").resize((512, 512), Image.BILINEAR)
        x01 = (np.asarray(g, dtype=np.float32) / 255.0)[None, None]
        t1 = time.perf_counter()
        lg = so.run(["logit"], {"imagen": x01})[0].ravel()[0]
        t_inf.append(time.perf_counter() - t1)
        s_onnx.append(1 / (1 + np.exp(-float(lg))))
        s_pt.append(float(torch.sigmoid(mod(tf(g).unsqueeze(0))).item()))
        s_reg.append(regs[m.id])
        y.append(m.y)
s_onnx, s_pt, s_reg, y = map(np.array, (s_onnx, s_pt, s_reg, y))


def flips(a, b, t):
    return int(((a >= t) != (b >= t)).sum())


d = np.abs(s_onnx - s_pt)
res = {
    "conjunto": "validacion_desarrollo", "n": int(len(y)), "onnxruntime": ort.__version__, "proveedor": "CPUExecutionProvider",
    "onnx_vs_pytorch_fp32": {"max_abs": float(d.max()), "media_abs": float(d.mean()), "p99_abs": float(np.quantile(d, .99)),
                             "n_sobre_1e-4": int((d > 1e-4).sum()), "cambios_clase_tau": flips(s_onnx, s_pt, tau),
                             "cambios_clase_tau_youden": flips(s_onnx, s_pt, tau_y)},
    "onnx_vs_registro_amp": {"max_abs": float(np.abs(s_onnx - s_reg).max()), "media_abs": float(np.abs(s_onnx - s_reg).mean()),
                             "cambios_clase_tau": flips(s_onnx, s_reg, tau), "cambios_clase_tau_youden": flips(s_onnx, s_reg, tau_y),
                             "casos_que_cambian": [{"id": muestras[i].id, "y": int(y[i]), "registro": float(s_reg[i]), "onnx": round(float(s_onnx[i]), 7)}
                                                   for i in np.where(((s_onnx >= tau) != (s_reg >= tau)) | ((s_onnx >= tau_y) != (s_reg >= tau_y)))[0]]},
    "pytorch_fp32_vs_registro_amp": {"max_abs": float(np.abs(s_pt - s_reg).max()), "cambios_clase_tau": flips(s_pt, s_reg, tau),
                                     "cambios_clase_tau_youden": flips(s_pt, s_reg, tau_y)},
    "tiempos_cpu": {"carga_sesion_s": round(t_carga, 3), "inferencia_media_ms": round(1000 * float(np.mean(t_inf)), 1),
                    "inferencia_p95_ms": round(1000 * float(np.quantile(t_inf, .95)), 1)},
    "criterio_original_plan": "diferencia < 1e-4 (paridad del modelo exportado)",
    "nota": "PyTorch FP32 en CPU; el registro de validación se generó con AMP (FP16) en GPU y 6 decimales.",
}
(RAIZ / "auditoria_pre_oe2/evidencias/paridad_onnx_desarrollo.json").write_bytes((json.dumps(res, ensure_ascii=False, indent=1) + "\n").encode())
print(json.dumps(res, ensure_ascii=False, indent=1))
