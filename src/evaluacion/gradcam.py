"""Paso 4.3: Grad-CAM sobre la prueba interna (EXPLORATORIO), después de la evaluación única del 4.2.

  env -u PYTHONPATH .venv/Scripts/python.exe -m src.evaluacion.gradcam            # ejecución única
  env -u PYTHONPATH .venv/Scripts/python.exe -m src.evaluacion.gradcam --verificar

Regla (plan v1.4, paso 4.3; Tabla 7 aplicada al hospital): hasta 30 radiografías al azar por celda de la matriz de
confusión con τ (semilla 2027), tomadas de las predicciones OFICIALES ya registradas. No se recalculan ni modifican
métricas, umbrales ni clases. La región dominante la clasifican los tesistas (columna vacía en el índice); el script
solo añade una medida auxiliar objetiva (proporción de la activación en el marco exterior del 10 %).
Autorización: registros/autorizacion_gradcam_interna.json.
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime

import numpy as np
import torch

from src.comun import cargar_config, ruta, sha256_archivo
from src.datos.preprocesamiento import cargar_muestras, transformacion
from src.evaluacion import resultados_oe2 as R
from src.modelos.entrenar import construir_modelo

N_POR_CELDA, SEMILLA, MARCO = 30, 2027, 0.10
CELDAS = ("VP", "FN", "FP", "VN")
DIR = "registros/gradcam_interna"            # PNG y mapas (fuera de Git: contienen imágenes de TBX11K)
INDICE = "registros/gradcam_interna_indice.csv"
AUTORIZACION = "registros/autorizacion_gradcam_interna.json"


def seleccionar(filas: list[dict], n: int = N_POR_CELDA, semilla: int = SEMILLA) -> dict[str, list[dict]]:
    """Hasta n por celda, al azar con semilla fija, sobre las filas ordenadas por id (reproducible)."""
    rng = np.random.default_rng(semilla)
    out = {}
    for c in CELDAS:
        cand = sorted((f for f in filas if f["resultado_tau"] == c), key=lambda f: f["id"])
        k = min(n, len(cand))
        idx = sorted(rng.choice(len(cand), size=k, replace=False).tolist()) if k else []
        out[c] = [cand[i] for i in idx]
    return out


def proporcion_marco(mapa: np.ndarray, marco: float = MARCO) -> float:
    h, w = mapa.shape
    b = max(1, int(round(min(h, w) * marco)))
    total = float(mapa.sum())
    centro = float(mapa[b:h - b, b:w - b].sum())
    return (total - centro) / total if total > 0 else float("nan")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verificar", action="store_true")
    a = ap.parse_args(argv)
    if a.verificar:
        filas = list(csv.DictReader(open(ruta(INDICE), encoding="utf-8")))
        ok = all(ruta(f["ruta_png"]).is_file() and sha256_archivo(ruta(f["ruta_png"])) == f["sha256_png"] for f in filas)
        print(f"{len(filas)} mapas; {'OK' if ok else 'FALLA'}")
        return 0 if ok else 1
    if not ruta(AUTORIZACION).is_file():
        print("DETENIDO: falta la autorización expresa (", AUTORIZACION, ")")
        return 3
    if ruta(INDICE).exists():
        print("Ya existe un Grad-CAM de la prueba interna; no se repite.")
        return 3
    man = json.loads(ruta("registros/evaluacion_interna.json").read_text(encoding="utf-8"))
    reg = json.loads(ruta("registros/registro_congelamiento.json").read_text(encoding="utf-8"))
    cfg = cargar_config("evaluacion")
    pred = [f for f in csv.DictReader(open(ruta(cfg["salidas"]["predicciones_detalle"]), encoding="utf-8"))
            if f["arquitectura"] == R.PRINCIPAL]
    assert sha256_archivo(ruta(cfg["salidas"]["predicciones_detalle"])) == man["salidas"]["predicciones_detalle"]["sha256"]
    sel = seleccionar(pred)
    m = reg["modelo"]
    pesos = ruta(m["archivo"])
    assert sha256_archivo(pesos) == m["sha256_pesos"], "SHA del modelo congelado no coincide"
    disp = torch.device("cuda")
    red = construir_modelo(m["arquitectura"], None)
    red.load_state_dict(torch.load(pesos, map_location="cpu", weights_only=True))
    red.to(disp).eval()
    tf = transformacion(cargar_config("entrenamiento"), entrenamiento=False)
    muestras = {mu.id: mu for mu in cargar_muestras("prueba_interna", permitir_prueba_interna=bool(man))}
    from PIL import Image
    from pytorch_grad_cam import GradCAM
    from pytorch_grad_cam.utils.image import show_cam_on_image
    from pytorch_grad_cam.utils.model_targets import BinaryClassifierOutputTarget
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 9})
    fecha = datetime.now().astimezone().isoformat(timespec="seconds")
    indice = []
    with GradCAM(model=red, target_layers=[red.features[-1]]) as cam:
        for celda, filas in sel.items():
            d = ruta(DIR) / celda
            d.mkdir(parents=True, exist_ok=True)
            for f in filas:
                mu = muestras[f["id"]]
                with Image.open(mu.ruta) as im:
                    gris = im.convert("L")
                x = tf(gris).unsqueeze(0).to(disp)
                with torch.no_grad():
                    s32 = float(torch.sigmoid(red(x).float()).item())
                mapa = cam(input_tensor=x, targets=[BinaryClassifierOutputTarget(1)])[0]
                base = np.asarray(gris.resize((mapa.shape[1], mapa.shape[0])), dtype=np.float32) / 255.0
                sup = show_cam_on_image(np.repeat(base[..., None], 3, axis=2), mapa, use_rgb=True, image_weight=0.6)
                fig, axs = plt.subplots(1, 2, figsize=(6.4, 3.4))
                axs[0].imshow(base, cmap="gray")
                axs[1].imshow(sup)
                for ax in axs:
                    ax.axis("off")
                fig.suptitle(f"{f['id']} · {celda} · {f['categoria_original']} · puntuación oficial {f['puntuacion']}", fontsize=9)
                png = d / f"{f['id']}.png"
                fig.savefig(png, dpi=150, bbox_inches="tight")
                plt.close(fig)
                np.save(d / f"{f['id']}_mapa.npy", mapa.astype(np.float32))
                indice.append({"id": f["id"], "celda": celda, "categoria_original": f["categoria_original"],
                               "clase_referencia": f["clase_referencia"], "puntuacion_oficial": f["puntuacion"],
                               "puntuacion_fp32_gradcam": f"{s32:.6f}",
                               "ruta_png": png.relative_to(ruta(".")).as_posix(), "sha256_png": sha256_archivo(png),
                               "prop_activacion_marco10": f"{proporcion_marco(mapa):.4f}",
                               "region_dominante": "", "revisor_1": "", "revisor_2": "", "decision_final": "", "fecha_revision": "",
                               "fecha_gradcam": fecha})
    R.escribir_csv(ruta(INDICE), indice)
    resumen = {"fecha": fecha, "regla": f"hasta {N_POR_CELDA} por celda con τ, semilla {SEMILLA}",
               "n_por_celda": {c: len(v) for c, v in sel.items()},
               "disponibles_por_celda": {c: sum(f["resultado_tau"] == c for f in pred) for c in CELDAS},
               "capa": "features[-1] (EfficientNet-B0)", "objetivo": "BinaryClassifierOutputTarget(1)", "precision": "FP32",
               "sha256_modelo": m["sha256_pesos"], "indice": INDICE, "sha256_indice": sha256_archivo(ruta(INDICE)),
               "prop_activacion_marco10_mediana_por_celda": {c: float(np.median([float(i["prop_activacion_marco10"]) for i in indice if i["celda"] == c]))
                                                            for c in CELDAS if any(i["celda"] == c for i in indice)},
               "nota": "Exploratorio. La región dominante la clasifican los tesistas. Grad-CAM no demuestra localización de lesiones ni ausencia de atajos."}
    ruta("registros/gradcam_interna_resumen.json").write_bytes((json.dumps(resumen, ensure_ascii=False, indent=1) + "\n").encode())
    print(json.dumps(resumen, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
