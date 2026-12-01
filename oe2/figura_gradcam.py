"""Figura del informe con ejemplos de Grad-CAM de la prueba interna (exploratorio), desde los mapas guardados.

  env -u PYTHONPATH .venv/Scripts/python.exe -m oe2.figura_gradcam
Muestra hasta 4 radiografías por celda (las primeras por id dentro de la muestra aleatoria del paso 4.3).
"""
import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from pytorch_grad_cam.utils.image import show_cam_on_image  # noqa: E402

from src.comun import ruta  # noqa: E402
from src.datos.preprocesamiento import cargar_muestras  # noqa: E402

plt.rcParams.update({"font.family": "Times New Roman", "font.size": 8.5, "savefig.dpi": 300, "savefig.bbox": "tight"})
NOM = {"VP": "Verdaderos positivos", "FN": "Falsos negativos", "FP": "Falso positivo", "VN": "Verdaderos negativos"}


def main():
    idx = list(csv.DictReader(open(ruta("registros/gradcam_interna_indice.csv"), encoding="utf-8")))
    mu = {m.id: m for m in cargar_muestras("prueba_interna", permitir_prueba_interna=True)}
    fig, axs = plt.subplots(4, 4, figsize=(7.0, 7.6))
    for r, c in enumerate(("VP", "FN", "FP", "VN")):
        filas = sorted((f for f in idx if f["celda"] == c), key=lambda f: f["id"])[:4]
        for k in range(4):
            ax = axs[r, k]
            ax.axis("off")
            if k >= len(filas):
                continue
            f = filas[k]
            mapa = np.load(ruta(f["ruta_png"]).with_name(f"{f['id']}_mapa.npy"))
            with Image.open(mu[f["id"]].ruta) as im:
                base = np.asarray(im.convert("L").resize((mapa.shape[1], mapa.shape[0])), dtype=np.float32) / 255.0
            ax.imshow(show_cam_on_image(np.repeat(base[..., None], 3, axis=2), mapa, use_rgb=True, image_weight=0.6))
            ax.set_title(f"{f['id']} · {f['puntuacion_oficial'][:5].replace('.', ',')}", fontsize=8)
        axs[r, 0].text(-0.08, 0.5, NOM[c], transform=axs[r, 0].transAxes, rotation=90, va="center", ha="right", fontsize=9)
    out = ruta("oe2/figuras/oe2_gradcam_ejemplos.png")
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    main()
