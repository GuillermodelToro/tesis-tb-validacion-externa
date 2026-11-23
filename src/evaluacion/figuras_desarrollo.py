"""Figuras del Capítulo V (datos de desarrollo únicamente; nunca la prueba interna).

  env -u PYTHONPATH .venv/Scripts/python.exe -m src.evaluacion.figuras_desarrollo

Escribe registros/figuras/fig05..fig10 (PNG, 300 ppp) y figuras_desarrollo.json con las cifras usadas.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import FuncFormatter, MultipleLocator  # noqa: E402
from sklearn.metrics import roc_curve  # noqa: E402

from src.comun import ruta  # noqa: E402

plt.rcParams.update({
    "font.family": "Times New Roman", "font.size": 10, "axes.titlesize": 10.5, "axes.labelsize": 10,
    "legend.fontsize": 8.5, "xtick.labelsize": 9, "ytick.labelsize": 9, "axes.spines.top": False,
    "axes.spines.right": False, "savefig.dpi": 300, "savefig.bbox": "tight", "figure.dpi": 110,
})
COMA = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
def COMA_N(n):
    return FuncFormatter(lambda v, _: f"{v:.{n}f}".replace(".", ","))
COLORES = {"resnet50": "#4C72B0", "densenet121": "#DD8452", "efficientnet_b0": "#55A868"}
NOMBRE = {"resnet50": "ResNet50", "densenet121": "DenseNet121", "efficientnet_b0": "EfficientNet-B0"}
TASAS = ["0.0001", "0.0003", "0.001"]
ETQ_TASA = {"0.0001": "1 × 10⁻⁴", "0.0003": "3 × 10⁻⁴", "0.001": "1 × 10⁻³"}
SALIDA = ruta("registros/figuras")
SALIDA.mkdir(parents=True, exist_ok=True)
SEL = "efficientnet_b0_1e-04_1"
MEDIANAS = {"resnet50": "resnet50_1e-04_3", "densenet121": "densenet121_1e-04_3", "efficientnet_b0": SEL}
reg = json.loads(ruta("registros/umbrales.json").read_text(encoding="utf-8"))
TAU, TAU_Y = reg["tau"], reg["tau_youden"]
cifras: dict = {}


def leer_pred(run):
    r = list(csv.DictReader(open(ruta(f"runs/{run}/pred_validacion.csv"), encoding="utf-8")))
    return np.array([int(x["y"]) for x in r]), np.array([float(x["score"]) for x in r]), [x["id"] for x in r]


def historial(run):
    return list(csv.DictReader(open(ruta(f"runs/{run}/historial.csv"), encoding="utf-8")))


# ---------------------------------------------------------------- Figura 5: AUC de las 27 ejecuciones
ficha = list(csv.DictReader(open(ruta("registros/ficha_entrenamiento.csv"), encoding="utf-8")))
fig, ax = plt.subplots(figsize=(6.3, 3.4))
desp = {"resnet50": -0.22, "densenet121": 0.0, "efficientnet_b0": 0.22}
for arq in NOMBRE:
    for k, t in enumerate(TASAS):
        v = [float(f["auc_validacion"]) for f in ficha if f["arquitectura"] == arq and f["tasa_aprendizaje"] == t]
        x = k + desp[arq]
        ax.scatter([x] * 3, v, s=22, color=COLORES[arq], alpha=0.85, zorder=3,
                   label=NOMBRE[arq] if k == 0 else None, edgecolor="white", linewidth=0.5)
        ax.hlines(np.mean(v), x - 0.08, x + 0.08, color=COLORES[arq], linewidth=1.6, zorder=4)
sel = next(f for f in ficha if f["id_ejecucion"] == SEL)
ax.scatter([0 + desp["efficientnet_b0"]], [float(sel["auc_validacion"])], s=110, facecolor="none", edgecolor="black",
           linewidth=1.1, zorder=5, label="Modelo seleccionado")
ax.set_xticks(range(3), [ETQ_TASA[t] for t in TASAS])
ax.set_xlabel("Tasa de aprendizaje")
ax.set_ylabel("AUC-ROC en la validación de desarrollo")
ax.set_ylim(0.975, 1.0015)
ax.yaxis.set_major_formatter(COMA_N(3))
ax.grid(axis="y", color="#dddddd", linewidth=0.6)
ax.legend(loc="lower left", frameon=False, ncol=2)
fig.savefig(SALIDA / "fig05_auc_27_ejecuciones.png")
plt.close(fig)

# ---------------------------------------------------------------- Figura 6: curvas de aprendizaje
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 2.9))
cifras["curvas"] = {}
for arq, run in MEDIANAS.items():
    h = historial(run)
    ep = [int(x["epoca"]) for x in h]
    perd = [float(x["perdida_entrenamiento"]) for x in h]
    auc = [float(x["auc_validacion"]) for x in h]
    mejor = int(np.argmax(auc))
    a1.plot(ep, perd, marker="o", markersize=2.5, linewidth=1.2, color=COLORES[arq], label=NOMBRE[arq])
    a2.plot(ep, auc, marker="o", markersize=2.5, linewidth=1.2, color=COLORES[arq], label=NOMBRE[arq])
    a2.scatter([ep[mejor]], [auc[mejor]], s=55, facecolor="none", edgecolor=COLORES[arq], linewidth=1.2, zorder=5)
    cifras["curvas"][run] = {"epocas": len(ep), "mejor_epoca": ep[mejor], "auc_mejor": auc[mejor],
                             "perdida_inicial": perd[0], "perdida_final": perd[-1]}
a1.set_xlabel("Época"); a1.set_ylabel("Pérdida de entrenamiento"); a1.set_yscale("log")
a1.yaxis.set_major_formatter(COMA); a1.set_title("a) Pérdida (escala logarítmica)")
minimo = min(float(x["auc_validacion"]) for run in MEDIANAS.values() for x in historial(run))
a2.set_xlabel("Época"); a2.set_ylabel("AUC-ROC de validación"); a2.set_ylim(np.floor(minimo * 200) / 200, 1.001)
a2.yaxis.set_major_locator(MultipleLocator(0.005)); a2.yaxis.set_major_formatter(COMA_N(3)); a2.set_title("b) AUC-ROC de validación")
for a in (a1, a2):
    a.grid(color="#e5e5e5", linewidth=0.6)
a2.legend(frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig(SALIDA / "fig06_curvas_aprendizaje.png")
plt.close(fig)

# ---------------------------------------------------------------- Figura 7: curva ROC
y, s, ids = leer_pred(SEL)
fpr, tpr, _ = roc_curve(y, s)
def punto(u):
    p = (s >= u)
    return ((~p) & (y == 0)).sum() / (y == 0).sum(), p[y == 1].mean()   # (especificidad, sensibilidad)
esp_t, sen_t = punto(TAU)
esp_y, sen_y = punto(TAU_Y)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.6, 3.0))
for a, lim in ((a1, (0, 1)), (a2, (0, 0.03))):
    a.plot(fpr, tpr, color="#1f3b6f", linewidth=1.5, label="Modelo seleccionado (AUC = 0,99986)")
    if lim[1] == 1:
        a.plot([0, 1], [0, 1], linestyle="--", color="#999999", linewidth=0.8, label="Azar")
    a.scatter([1 - esp_t], [sen_t], marker="s", s=38, color="#C44E52", zorder=5, label=f"τ = {TAU:.4f}".replace(".", ","))
    a.scatter([1 - esp_y], [sen_y], marker="^", s=42, color="#8172B2", zorder=5, label=f"τ′ = {TAU_Y:.4f}".replace(".", ","))
    a.set_xlim(lim[0] - (0.001 if lim[1] < 1 else 0.01), lim[1]); a.set_ylim(0.8 if lim[1] < 1 else 0, 1.01)
    a.set_xlabel("1 − especificidad"); a.set_ylabel("Sensibilidad")
    a.xaxis.set_major_formatter(COMA); a.yaxis.set_major_formatter(COMA)
    a.grid(color="#e5e5e5", linewidth=0.6)
a1.set_title("a) Curva completa"); a2.set_title("b) Ampliación (1 − especificidad ≤ 0,03)")
a1.legend(frameon=False, loc="lower right", fontsize=7.5)
fig.tight_layout()
fig.savefig(SALIDA / "fig07_curva_roc.png")
plt.close(fig)
cifras["roc"] = {"tau": [float(sen_t), float(esp_t)], "tau_y": [float(sen_y), float(esp_y)]}

# ---------------------------------------------------------------- Figura 8: distribución de puntuaciones
fig, ax = plt.subplots(figsize=(6.3, 3.1))
bins = np.linspace(0, 1, 41)
ax.hist(s[y == 0], bins=bins, color="#4C72B0", alpha=0.75, label=f"Negativas (n = {(y == 0).sum():,})".replace(",", " "))
ax.hist(s[y == 1], bins=bins, color="#C44E52", alpha=0.8, label=f"Positivas: TB activa (n = {(y == 1).sum()})")
ax.set_yscale("log")
ax.axvline(TAU, color="black", linewidth=1.2, linestyle="-")
ax.axvline(TAU_Y, color="#555555", linewidth=1.0, linestyle="--")
ax.text(TAU - 0.01, ax.get_ylim()[1] * 0.55, "τ", ha="right", fontsize=11)
ax.text(TAU_Y + 0.01, ax.get_ylim()[1] * 0.55, "τ′", ha="left", fontsize=11)
ax.set_xlabel("Puntuación del modelo"); ax.set_ylabel("Número de radiografías (escala log.)")
ax.xaxis.set_major_formatter(COMA); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
ax.legend(frameon=False, loc="upper center")
fig.savefig(SALIDA / "fig08_distribucion_puntuaciones.png")
plt.close(fig)
cifras["distribucion"] = {"max_negativo": float(s[y == 0].max()), "positivos_bajo_tau": int((s[y == 1] < TAU).sum()),
                          "negativos_sobre_tau_y": int((s[y == 0] >= TAU_Y).sum()),
                          "negativos_menor_0_01": int((s[y == 0] < 0.01).sum()), "positivos_mayor_0_99": int((s[y == 1] > 0.99).sum())}

# ---------------------------------------------------------------- Figura 9: matrices de confusión
fig, axs = plt.subplots(1, 2, figsize=(6.0, 2.7))
cifras["confusion"] = {}
for a, (nombre, u) in zip(axs, (("τ", TAU), ("τ′", TAU_Y))):
    p = s >= u
    m = np.array([[int((p & (y == 1)).sum()), int((~p & (y == 1)).sum())],
                  [int((p & (y == 0)).sum()), int((~p & (y == 0)).sum())]])
    cifras["confusion"][nombre] = m.tolist()
    frac = m / m.sum(axis=1, keepdims=True)
    a.imshow(frac, cmap="Blues", vmin=0, vmax=1)
    for i in range(2):
        for j in range(2):
            a.text(j, i, f"{m[i, j]:,}".replace(",", " "), ha="center", va="center",
                   color="white" if frac[i, j] > 0.6 else "black", fontsize=11, fontweight="bold")
    a.set_xticks([0, 1], ["Positiva", "Negativa"]); a.set_yticks([0, 1], ["TB activa", "Sin TB activa"])
    a.set_xlabel("Clasificación del modelo"); a.set_title(f"Umbral {nombre} = {u:.4f}".replace(".", ","))
    for sp in a.spines.values():
        sp.set_visible(False)
axs[0].set_ylabel("Clase de referencia")
fig.tight_layout()
fig.savefig(SALIDA / "fig09_matrices_confusion.png")
plt.close(fig)

# ---------------------------------------------------------------- Figura 10: Grad-CAM ilustrativo
from src.prototipo.app import Prototipo  # noqa: E402

proto = Prototipo()
orden = np.argsort(s)
pos = [i for i in orden if y[i] == 1]
neg = [i for i in orden if y[i] == 0]
casos = [("VP", pos[-1]), ("VP", pos[len(pos) // 2]), ("FN con τ", pos[4]), ("FP con τ′", neg[-1])]
raiz = ruta("data/raw/TBX11K/imgs")
def ruta_img(i):
    i_ = ids[i]
    carpeta = "tb" if i_.startswith("tb") else ("health" if i_.startswith("h") else "sick")
    return raiz / carpeta / f"{i_}.png"
fig, axs = plt.subplots(2, 4, figsize=(6.8, 3.75))
cifras["gradcam"] = []
for k, (tipo, i) in enumerate(casos):
    r = proto.inferir(ruta_img(i))
    axs[0, k].imshow(r["original"], cmap="gray"); axs[1, k].imshow(r["gradcam"])
    axs[0, k].set_title(f"{tipo}\npuntuación {r['puntuacion']:.4f}".replace(".", ","), fontsize=9)
    cifras["gradcam"].append({"tipo": tipo, "id": ids[i], "puntuacion": r["puntuacion"]})
    for a in axs[:, k]:
        a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_visible(False)
axs[0, 0].set_ylabel("Radiografía", fontsize=9); axs[1, 0].set_ylabel("Grad-CAM", fontsize=9)
fig.tight_layout(h_pad=0.4, w_pad=0.3)
fig.savefig(SALIDA / "fig10_gradcam_ilustrativo.png")
plt.close(fig)

(SALIDA / "figuras_desarrollo.json").write_text(json.dumps(cifras, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
print(json.dumps(cifras, ensure_ascii=False, indent=1, default=float))
