"""Exporta el modelo congelado a ONNX para el prototipo web (inferencia en el navegador).

  .venv-onnx/Scripts/python.exe -m src.prototipo.exportar_onnx

- Parte de `modelo_congelado/principal.pt` y **verifica antes su SHA-256** contra el registro de
  congelamiento. No cambia el modelo: solo lo reempaqueta.
- El grafo incluye el preprocesamiento posterior al redimensionamiento: entra una imagen en gris
  [1, 1, 512, 512] con valores en [0, 1], se replica a 3 canales y se normaliza con ImageNet.
  Así el navegador solo tiene que rellenar a cuadrado y redimensionar.
- Salidas: `logit` [1, 1] y `cam` [1, 16, 16]. El mapa es ReLU(Σ_k w_k·A_k) sobre la última capa
  convolucional. Con una cabeza lineal tras el promedio global, el Grad-CAM de Selvaraju et al.
  (2017) coincide con esto salvo un factor constante: α_k = w_k / (H·W). Tras la normalización
  min–max los dos mapas son idénticos, y la exportación lo comprueba contra pytorch-grad-cam.
- Escribe `modelo_congelado/principal_web.onnx` (fuera de Git; no se publica) y
  `registros/modelo_web.json` (SHA-256, umbrales y paridad), que la app web usa para verificar
  el archivo que carga el usuario.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime

import numpy as np
import torch
from torch import nn

from src.comun import cargar_config, ruta, sha256_archivo
from src.modelos.entrenar import construir_modelo


class ModeloWeb(nn.Module):
    def __init__(self, base: nn.Module, media, desv):
        super().__init__()
        self.base = base
        self.register_buffer("media", torch.tensor(media).view(1, 3, 1, 1))
        self.register_buffer("desv", torch.tensor(desv).view(1, 3, 1, 1))

    def forward(self, gris: torch.Tensor):
        x = (gris.repeat(1, 3, 1, 1) - self.media) / self.desv
        a = self.base.features(x)                                   # [1, 1280, 16, 16]
        logit = self.base.classifier(torch.flatten(self.base.avgpool(a), 1))
        w = self.base.classifier[-1].weight[0]                      # [1280]
        cam = torch.relu(torch.einsum("bchw,c->bhw", a, w))
        return logit, cam


def main() -> int:
    from PIL import Image
    from pytorch_grad_cam import GradCAM
    from pytorch_grad_cam.utils.model_targets import BinaryClassifierOutputTarget
    import onnxruntime as ort

    reg = json.loads(ruta(cargar_config("seleccion")["registro_congelamiento"]).read_text(encoding="utf-8"))
    m = reg["modelo"]
    if m["arquitectura"] != "efficientnet_b0":
        print("DETENIDO: la exportación web está escrita para EfficientNet-B0.")
        return 2
    pesos = ruta(m["archivo"])
    if sha256_archivo(pesos) != m["sha256_pesos"]:
        print("DETENIDO: el SHA-256 de los pesos no coincide con el registro de congelamiento.")
        return 1
    base = construir_modelo(m["arquitectura"], None)
    base.load_state_dict(torch.load(pesos, map_location="cpu", weights_only=True))
    base.eval()
    n = reg["preprocesamiento"]["normalizacion"]
    web = ModeloWeb(base, n["media"], n["desviacion"]).eval()

    salida = ruta("modelo_congelado/principal_web.onnx")
    ejemplo = torch.rand(1, 1, 512, 512)
    torch.onnx.export(web, (ejemplo,), salida, input_names=["imagen"], output_names=["logit", "cam"],
                      opset_version=17, dynamo=False)

    # --- paridad con PyTorch y con pytorch-grad-cam sobre imágenes reales de validación de desarrollo
    from src.prototipo.app import Prototipo
    proto = Prototipo()
    from src.datos.preprocesamiento import cargar_muestras
    sess = ort.InferenceSession(str(salida), providers=["CPUExecutionProvider"])
    va = cargar_muestras("validacion_desarrollo")
    casos = [x for x in va if x.y == 1][:4] + [x for x in va if x.y == 0][:4]
    dif_score, corr_cam = [], []
    for mu in casos:
        gris = Image.open(mu.ruta).convert("L").resize((512, 512), Image.BILINEAR)
        x = (np.asarray(gris, np.float32) / 255.0)[None, None]
        logit_o, cam_o = sess.run(None, {"imagen": x})
        s_onnx = 1 / (1 + np.exp(-logit_o[0, 0]))
        t = proto.tf(Image.open(mu.ruta).convert("L")).unsqueeze(0)
        with torch.no_grad():
            s_pt = torch.sigmoid(base(t)).item()
        with GradCAM(model=base, target_layers=[base.features[-1]]) as gc:
            g = gc(input_tensor=t, targets=[BinaryClassifierOutputTarget(1)])[0]
        cam = torch.nn.functional.interpolate(torch.tensor(cam_o)[None], size=g.shape, mode="bilinear",
                                              align_corners=False)[0, 0].numpy()
        cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-12)
        dif_score.append(abs(s_onnx - s_pt))
        corr_cam.append(float(np.corrcoef(cam.ravel(), g.ravel())[0, 1]) if g.std() > 0 else 1.0)
    ok = max(dif_score) < 1e-4 and min(corr_cam) > 0.99
    info = {
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
        "archivo": "principal_web.onnx", "sha256": sha256_archivo(salida), "bytes": salida.stat().st_size,
        "origen": {"archivo": m["archivo"], "sha256_pesos": m["sha256_pesos"], "id_ejecucion": m["id_ejecucion"]},
        "arquitectura": m["arquitectura"], "tau": reg["umbrales"]["tau"], "tau_youden": reg["umbrales"]["tau_youden"],
        "congelado": reg["fecha"], "commit_congelamiento": reg["commit_git"],
        "entrada": {"nombre": "imagen", "forma": [1, 1, 512, 512], "rango": [0, 1], "escala_de_grises": True},
        "salidas": {"logit": [1, 1], "cam": [1, 16, 16]},
        "paridad": {"n_imagenes": len(casos), "max_dif_puntuacion": float(max(dif_score)),
                    "min_correlacion_cam_vs_gradcam": float(min(corr_cam)), "ok": bool(ok)},
    }
    ruta("registros/modelo_web.json").write_bytes((json.dumps(info, ensure_ascii=False, indent=2) + "\n").encode())
    print(json.dumps(info, ensure_ascii=False, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
