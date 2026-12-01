"""OE2: figuras a partir de las predicciones guardadas (sin inferencia).

  env -u PYTHONPATH .venv/Scripts/python.exe -m src.evaluacion.figuras_oe2 [--preparacion]

PNG (300 ppp) y SVG en oe2/figuras/ (o oe2/pruebas/preparacion_desarrollo/figuras/ con --preparacion).
"""
from __future__ import annotations

import argparse
import csv
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
from sklearn.metrics import precision_recall_curve, roc_curve  # noqa: E402

from src.comun import cargar_config, ruta  # noqa: E402
from src.evaluacion import resultados_oe2 as R  # noqa: E402
from src.evaluacion.calibracion import curva_calibracion  # noqa: E402
from src.evaluacion.delong import auc_delong  # noqa: E402
from src.evaluacion.metricas import matriz_confusion, medidas_en_umbral  # noqa: E402

plt.rcParams.update({
    "font.family": "Times New Roman", "font.size": 10, "axes.titlesize": 10.5, "axes.labelsize": 10,
    "legend.fontsize": 8.5, "xtick.labelsize": 9, "ytick.labelsize": 9, "axes.spines.top": False,
    "axes.spines.right": False, "savefig.dpi": 300, "savefig.bbox": "tight", "figure.dpi": 110})
COMA = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
COLORES = {"resnet50": "#4C72B0", "densenet121": "#DD8452", "efficientnet_b0": "#55A868"}
NOMBRE = {"resnet50": "ResNet50", "densenet121": "DenseNet121", "efficientnet_b0": "EfficientNet-B0"}


def c(v, n=3):
    return f"{v:.{n}f}".replace(".", ",")


def guardar(fig, d, nombre):
    d.mkdir(parents=True, exist_ok=True)
    fig.savefig(d / f"{nombre}.png")
    fig.savefig(d / f"{nombre}.svg")
    plt.close(fig)


def _ejes(ax):
    ax.xaxis.set_major_formatter(COMA)
    ax.yaxis.set_major_formatter(COMA)


def generar(pred_csv, salida, tau, tauy, etiqueta, lat_csv=None, dev=None) -> list[str]:
    pred = R.leer_predicciones(pred_csv)
    p = pred[R.PRINCIPAL]
    y, s = p["y"], p["s"]
    hechas = []
    # 1. ROC con puntos de operación
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    for arq in ("efficientnet_b0", "densenet121", "resnet50"):
        if arq in pred:
            f, t, _ = roc_curve(pred[arq]["y"], pred[arq]["s"])
            a = auc_delong(pred[arq]["y"], pred[arq]["s"])["auc"]
            ax.plot(f, t, color=COLORES[arq], lw=1.6 if arq == R.PRINCIPAL else 1.0,
                    ls="-" if arq == R.PRINCIPAL else "--", label=f"{NOMBRE[arq]} (AUC = {c(a, 4)})")
    for u, mk, nom in ((tau, "o", "τ"), (tauy, "s", "τ′")):
        m = medidas_en_umbral(y, s, u)
        ax.plot(1 - m["especificidad"], m["sensibilidad"], mk, color="black", ms=6, mfc="white", zorder=5,
                label=f"{nom} = {c(u, 6)}: Se {c(m['sensibilidad'])}, Sp {c(m['especificidad'])}")
    ax.plot([0, 1], [0, 1], color="0.75", lw=0.8)
    ax.set(xlabel="1 − especificidad", ylabel="Sensibilidad", xlim=(-0.01, 1), ylim=(0, 1.01), title=f"Curva ROC ({etiqueta})")
    _ejes(ax)
    ax.legend(loc="lower right", frameon=False)
    # Detalle de la esquina superior izquierda (las curvas están casi en el techo)
    mt, my = medidas_en_umbral(y, s, tau), medidas_en_umbral(y, s, tauy)
    x1 = max(0.04, 1.6 * (1 - min(mt["especificidad"], my["especificidad"])))
    y0 = max(0.0, min(mt["sensibilidad"], my["sensibilidad"]) - 0.06)
    ins = ax.inset_axes([0.36, 0.40, 0.58, 0.36])
    for arq in ("efficientnet_b0", "densenet121", "resnet50"):
        if arq in pred:
            f, t, _ = roc_curve(pred[arq]["y"], pred[arq]["s"])
            ins.plot(f, t, color=COLORES[arq], lw=1.4 if arq == R.PRINCIPAL else 0.9, ls="-" if arq == R.PRINCIPAL else "--")
    for m_, mk in ((mt, "o"), (my, "s")):
        ins.plot(1 - m_["especificidad"], m_["sensibilidad"], mk, color="black", ms=5, mfc="white", zorder=5)
    ins.set(xlim=(0, x1), ylim=(y0, 1.005))
    ins.tick_params(labelsize=7)
    ins.xaxis.set_major_formatter(COMA)
    ins.yaxis.set_major_formatter(COMA)
    ins.set_title("Detalle", fontsize=7.5)
    guardar(fig, salida, "oe2_roc")
    hechas.append("oe2_roc")
    # 2. PR
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    pr, rc, _ = precision_recall_curve(y, s)
    ap = R.auc_pr(y, s)
    ax.step(rc, pr, where="post", color=COLORES[R.PRINCIPAL], label=f"EfficientNet-B0 (precisión promedio = {c(ap, 4)})")
    ax.axhline(y.mean(), color="0.6", lw=0.8, ls=":", label=f"Proporción de positivos = {c(y.mean())}")
    ax.set(xlabel="Sensibilidad (exhaustividad)", ylabel="Valor predictivo positivo (precisión)", xlim=(0, 1.01), ylim=(0, 1.02),
           title=f"Curva precisión–exhaustividad ({etiqueta})")
    _ejes(ax)
    ax.legend(loc="lower left", frameon=False)
    guardar(fig, salida, "oe2_pr")
    hechas.append("oe2_pr")
    # 3. Matrices de confusión
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 3.1), gridspec_kw={"wspace": 0.55})
    for ax, (u, nom) in zip(axs, ((tau, "τ"), (tauy, "τ′"))):
        m = matriz_confusion(y, s, u)
        M = np.array([[m["vp"], m["fn"]], [m["fp"], m["vn"]]])
        ax.imshow([[1, 0], [0, 1]], cmap="Greens", alpha=0.25, vmin=0, vmax=1.5)
        for i in range(2):
            for j in range(2):
                ax.text(j, i, f"{['VP', 'FN', 'FP', 'VN'][2 * i + j]}\n{M[i, j]:,}".replace(",", " "), ha="center", va="center", fontsize=10)
        ax.set_xticks([0, 1], ["Predicha +", "Predicha −"])
        ax.set_yticks([0, 1], ["Referencia +", "Referencia −"])
        ax.set_title(f"{nom} = {c(u, 6)}")
        for sp in ax.spines.values():
            sp.set_visible(False)
    fig.suptitle(f"Matrices de confusión ({etiqueta})", fontsize=10.5, y=1.04)
    guardar(fig, salida, "oe2_matrices_confusion")
    hechas.append("oe2_matrices_confusion")
    # 4. Distribución de puntuaciones por clase (escala logit)
    fig, ax = plt.subplots(figsize=(5.6, 3.2))
    lg = np.log(np.clip(s, 1e-6, 1 - 1e-6) / (1 - np.clip(s, 1e-6, 1 - 1e-6)))
    bins = np.linspace(lg.min(), lg.max(), 50)
    ax.hist(lg[y == 0], bins=bins, color="#4C72B0", alpha=0.6, label=f"Negativas (n = {int((y == 0).sum()):,})".replace(",", " "))
    ax.hist(lg[y == 1], bins=bins, color="#C44E52", alpha=0.7, label=f"Positivas (n = {int(y.sum())})")
    for u, ls_, nom in ((tau, "-", "τ"), (tauy, "--", "τ′")):
        ax.axvline(np.log(u / (1 - u)), color="black", ls=ls_, lw=0.9, label=nom)
    ax.set_yscale("log")
    ax.set(xlabel="logit de la puntuación (acotada a [10⁻⁶; 1 − 10⁻⁶] solo para graficar)", ylabel="Frecuencia (escala log)",
           title=f"Distribución de puntuaciones por clase ({etiqueta})")
    ax.xaxis.set_major_formatter(COMA)
    ax.legend(frameon=False, fontsize=8)
    guardar(fig, salida, "oe2_distribucion_puntuaciones")
    hechas.append("oe2_distribucion_puntuaciones")
    # 5. Calibración
    fig, ax = plt.subplots(figsize=(4.2, 4.0))
    cc = curva_calibracion(y, s, 10)
    ax.plot([0, 1], [0, 1], color="0.75", lw=0.8, label="Calibración perfecta")
    ax.plot([b["media_puntuacion"] for b in cc], [b["frecuencia_observada"] for b in cc], "o-", color=COLORES[R.PRINCIPAL],
            ms=4, label="Deciles de puntuación")
    for b in cc:
        ax.annotate(str(b["n"]), (b["media_puntuacion"], b["frecuencia_observada"]), fontsize=6.5, xytext=(3, -8), textcoords="offset points")
    ax.set(xlabel="Puntuación media del grupo", ylabel="Proporción observada de positivos", xlim=(-0.01, 1.01), ylim=(-0.01, 1.01),
           title=f"Curva de calibración ({etiqueta})")
    _ejes(ax)
    ax.legend(frameon=False, loc="upper left")
    guardar(fig, salida, "oe2_calibracion")
    hechas.append("oe2_calibracion")
    # 6. AUC por arquitectura con IC
    fig, ax = plt.subplots(figsize=(5.0, 2.4))
    arqs = [a for a in ("efficientnet_b0", "densenet121", "resnet50") if a in pred]
    for k, arq in enumerate(arqs):
        d = auc_delong(pred[arq]["y"], pred[arq]["s"])
        ax.errorbar(d["auc"], k, xerr=[[max(0.0, d["auc"] - d["li"])], [max(0.0, d["ls"] - d["auc"])]], fmt="o", color=COLORES[arq], capsize=3)
        ax.text(d["ls"] + 0.0005, k, f"{c(d['auc'], 4)} [{c(d['li'], 4)}; {c(d['ls'], 4)}]", va="center", fontsize=8)
    ax.set_yticks(range(len(arqs)), [NOMBRE[a] for a in arqs])
    ax.invert_yaxis()
    lo = min(auc_delong(pred[a]["y"], pred[a]["s"])["li"] for a in arqs)
    ax.set_xlim(max(0, lo - 0.005), 1.012)
    ax.set(xlabel="AUC-ROC (IC 95 % de DeLong)", title=f"AUC-ROC por arquitectura ({etiqueta})")
    ax.xaxis.set_major_formatter(COMA)
    guardar(fig, salida, "oe2_auc_arquitecturas")
    hechas.append("oe2_auc_arquitecturas")
    # 7. Latentes
    if lat_csv is not None:
        with open(lat_csv, encoding="utf-8") as f:
            sl = np.array([float(r["puntuacion"]) for r in csv.DictReader(f)])
        fig, ax = plt.subplots(figsize=(5.4, 2.2))
        rng = np.random.default_rng(2027)
        ax.scatter(sl, rng.uniform(-0.25, 0.25, sl.size), s=14, color="#8172B2", alpha=0.8)
        for u, ls_, nom in ((tau, "-", "τ"), (tauy, "--", "τ′")):
            ax.axvline(u, color="black", ls=ls_, lw=0.9)
            ax.text(u + 0.012, 0.36, nom, ha="left", fontsize=9, bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5})
        ax.set(xlabel="Puntuación", yticks=[], xlim=(-0.02, 1.02), ylim=(-0.4, 0.45),
               title=f"Radiografías con solo TB latente (n = {sl.size}); no forman parte de la matriz principal")
        ax.xaxis.set_major_formatter(COMA)
        guardar(fig, salida, "oe2_latentes")
        hechas.append("oe2_latentes")
    # 8. Desarrollo frente a prueba
    if dev is not None:
        yd, sd = dev
        filas = []
        for nom, (yy, ss) in (("Validación de desarrollo", (yd, sd)), (etiqueta.capitalize(), (y, s))):
            a = auc_delong(yy, ss)
            m = medidas_en_umbral(yy, ss, tau)
            filas.append((nom, [(a["auc"], a["li"], a["ls"]), (m["sensibilidad"], m["sensibilidad_li"], m["sensibilidad_ls"]),
                                (m["especificidad"], m["especificidad_li"], m["especificidad_ls"])]))
        meds = ["AUC-ROC", "Sensibilidad (τ)", "Especificidad (τ)"]
        fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.8), gridspec_kw={"wspace": 0.55})
        for j, ax in enumerate(axs):
            for k, (nom, vals) in enumerate(filas):
                e, li, ls_ = vals[j]
                ax.errorbar(k, e, yerr=[[max(0.0, e - li)], [max(0.0, ls_ - e)]], fmt="os"[k], color=["0.45", COLORES[R.PRINCIPAL]][k],
                            capsize=3, label=nom)
                ax.annotate(c(e, 4), (k, e), xytext=(6, 0), textcoords="offset points", fontsize=7.5, va="center")
            ax.set_xticks([0, 1], ["Desarrollo", "Prueba\ninterna"])
            ax.set_xlim(-0.5, 1.8)
            ax.set_title(meds[j])
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _, j=j: f"{v:.{(5, 2, 4)[j]}f}".replace(".", ",")))
        axs[0].set_ylabel("Estimación (IC 95 %)")
        fig.suptitle("Validación de desarrollo (usada en la selección) frente a la prueba interna", fontsize=10.5, y=1.05)
        guardar(fig, salida, "oe2_desarrollo_vs_prueba")
        hechas.append("oe2_desarrollo_vs_prueba")
    return hechas


def _dev():
    with open(ruta("runs/efficientnet_b0_1e-04_1/pred_validacion.csv"), encoding="utf-8") as f:
        r = list(csv.DictReader(f))
    return np.array([int(x["y"]) for x in r]), np.array([float(x["score"]) for x in r])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preparacion", action="store_true")
    a = ap.parse_args(argv)
    reg = json.loads(ruta("registros/registro_congelamiento.json").read_text(encoding="utf-8"))
    tau, tauy = reg["umbrales"]["tau"], reg["umbrales"]["tau_youden"]
    if a.preparacion:
        base = ruta("oe2/pruebas/preparacion_desarrollo")
        h = generar(base / "predicciones_desarrollo.csv", base / "figuras", tau, tauy, "validación de desarrollo; prueba de canalización")
    else:
        cfg = cargar_config("evaluacion")["salidas"]
        h = generar(ruta(cfg["predicciones_detalle"]), ruta("oe2/figuras"), tau, tauy, "prueba interna",
                    lat_csv=ruta(cfg["predicciones_latente"]), dev=_dev())
    print("figuras:", ", ".join(h))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
