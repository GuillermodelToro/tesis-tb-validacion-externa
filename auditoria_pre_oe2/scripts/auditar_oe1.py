"""Auditoría pre-OE2, Fases 2 y 3 (solo datos de DESARROLLO: entrenamiento y validación de desarrollo).

- Reconstruye las 27 ejecuciones desde runs/*/ (meta.json, historial.csv, pred_validacion.csv, mejor.pt)
  y las contrasta con registros/ficha_entrenamiento.csv.
- Reproduce la regla de selección con dos interpretaciones del criterio 3.
- Recupera τ y τ′ exactos, verifica la regla, estadísticos de orden y matrices de confusión.
- Exploratorio de desarrollo: distribución de puntuaciones, falsos negativos con τ, estadísticas de
  imagen por clase (posibles atajos) y curvas de aprendizaje.

NO abre `prueba_interna` ni `latente_interna` (usa cargar_muestras sin permiso) y no escribe en
registros/, runs/ ni modelo_congelado/. Salidas: auditoria_pre_oe2/{evidencias,manifiestos,figuras}.
Uso: env -u PYTHONPATH .venv/Scripts/python.exe auditoria_pre_oe2/scripts/auditar_oe1.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import statistics
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
from sklearn.metrics import roc_auc_score  # noqa: E402

from src.comun import cargar_config, ruta, sha256_archivo  # noqa: E402
from src.datos.preprocesamiento import cargar_muestras  # noqa: E402
from src.modelos.entrenar import sens_con_esp  # noqa: E402
from src.modelos.seleccionar import seleccionar  # noqa: E402
from src.modelos.umbrales import fijar_umbrales  # noqa: E402

AUD = RAIZ / "auditoria_pre_oe2"
EVI, MAN, FIG = AUD / "evidencias", AUD / "manifiestos", AUD / "figuras"
for d in (EVI, MAN, FIG):
    d.mkdir(parents=True, exist_ok=True)


def escribir_csv(path: Path, filas: list[dict]) -> None:
    import io
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=list(filas[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(filas)
    path.write_bytes(buf.getvalue().encode("utf-8"))


def leer_pred(d: Path):
    filas = list(csv.DictReader(open(d / "pred_validacion.csv", encoding="utf-8", newline="")))
    return [r["id"] for r in filas], np.array([int(r["y"]) for r in filas]), np.array([float(r["score"]) for r in filas])


res: dict = {"advertencia": "Solo datos de desarrollo; la prueba interna y las latentes no se abrieron."}

# ------------------------------------------------------------------ A. 27 ejecuciones
ficha = list(csv.DictReader(open(RAIZ / "registros/ficha_entrenamiento.csv", encoding="utf-8", newline="")))
assert len(ficha) == 27
ids_val = [m.id for m in cargar_muestras("validacion_desarrollo")]
filas_a, incid = [], []
for r in ficha:
    d = RAIZ / "runs" / r["id_ejecucion"]
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    hist = list(csv.DictReader(open(d / "historial.csv", encoding="utf-8", newline="")))
    ids, y, s = leer_pred(d)
    auc = roc_auc_score(y, s)
    sens70 = sens_con_esp(y, s, 0.70)
    aucs_hist = [float(h["auc_validacion"]) for h in hist]
    ep_mejor_hist = int(np.argmax(aucs_hist)) + 1
    sha = sha256_archivo(d / "mejor.pt")
    t_hist = sum(float(h["seg_entrenamiento"]) + float(h["seg_validacion"]) for h in hist)
    f = {
        "id_ejecucion": r["id_ejecucion"], "arquitectura": r["arquitectura"], "tasa": r["tasa_aprendizaje"],
        "semilla": r["semilla"],
        "epoca_mejor_ficha": r["epoca_mejor"], "epoca_mejor_historial": ep_mejor_hist,
        "epocas_totales_ficha": r["epocas_totales"], "epocas_historial": len(hist),
        "auc_ficha": r["auc_validacion"], "auc_meta": meta["auc_validacion"], "auc_recalculado": round(auc, 6),
        "auc_max_historial": round(max(aucs_hist), 6),
        "sens70_ficha": r["sens_con_esp70"], "sens70_recalculada": round(sens70, 6),
        "parametros_ficha": r["parametros"], "parametros_meta": meta["parametros"],
        "tiempo_ficha_s": r["tiempo_entrenamiento"], "tiempo_historial_s": round(t_hist, 1),
        "n_pred": len(y), "n_pos": int(y.sum()), "ids_coinciden_particion": ids == ids_val,
        "sha256_registrado": r["sha256_pesos"], "sha256_calculado": sha, "commit": r["commit"],
        "paciencia_ok": len(hist) - ep_mejor_hist == 5 or len(hist) == 30,
    }
    chk = {
        "epoca": int(f["epoca_mejor_ficha"]) == ep_mejor_hist,
        "epocas": int(f["epocas_totales_ficha"]) == len(hist),
        "auc": abs(float(r["auc_validacion"]) - auc) < 5e-7 and abs(meta["auc_validacion"] - auc) < 1e-9,
        "auc_max": abs(max(aucs_hist) - auc) < 1e-9,
        "sens": abs(float(r["sens_con_esp70"]) - sens70) < 1e-9,
        "param": int(r["parametros"]) == meta["parametros"],
        "sha": sha == r["sha256_pesos"] == meta["sha256_pesos"],
        "ids": ids == ids_val, "n": len(y) == 1265 and int(y.sum()) == 100,
    }
    f["verificacion"] = "OK" if all(chk.values()) else "DIFERENCIA: " + ",".join(k for k, v in chk.items() if not v)
    if not all(chk.values()):
        incid.append(f)
    filas_a.append(f)
escribir_csv(MAN / "oe1_27_ejecuciones_reconciliacion.csv", filas_a)
res["A_27_ejecuciones"] = {
    "n": len(filas_a), "todas_ok": not incid, "incidencias": [x["id_ejecucion"] + " " + x["verificacion"] for x in incid],
    "auc_min": min(float(x["auc_recalculado"]) for x in filas_a), "auc_max": max(float(x["auc_recalculado"]) for x in filas_a),
    "tiempo_total_ficha_h": round(sum(float(x["tiempo_ficha_s"]) for x in filas_a) / 3600, 2),
    "commits": sorted({x["commit"] for x in filas_a}),
}
por_conf = {}
for x in filas_a:
    por_conf.setdefault((x["arquitectura"], x["tasa"]), []).append(x)
res["A_resumen_configuraciones"] = {
    f"{a}_{t}": {"auc_media": round(statistics.fmean(float(v["auc_recalculado"]) for v in vs), 6),
                 "auc_de_muestral": round(statistics.stdev(float(v["auc_recalculado"]) for v in vs), 6),
                 "sens70_media": round(statistics.fmean(float(v["sens70_recalculada"]) for v in vs), 4),
                 "tiempo_total_s": round(sum(float(v["tiempo_ficha_s"]) for v in vs), 1)}
    for (a, t), vs in sorted(por_conf.items())}

# ------------------------------------------------------------------ B. selección (dos interpretaciones)
cfg_s = cargar_config("seleccion")
sel_a = seleccionar(ficha, cfg_s)
reg_sel = json.loads((RAIZ / "registros/seleccion.json").read_text(encoding="utf-8"))
confs = sel_a["traza"]["configuraciones"]
orden = sorted(confs, key=lambda a: confs[a]["auc_medio"], reverse=True)
mejor = confs[orden[0]]["auc_medio"]
empatadas = [a for a in orden if mejor - confs[a]["auc_medio"] < cfg_s["margen_empate_auc"]]
max_sens = max(confs[a]["sens_esp70_media"] for a in empatadas)
emp_sens = [a for a in empatadas if max_sens - confs[a]["sens_esp70_media"] < cfg_s["margen_empate_sensibilidad"]]
gana_b = min(emp_sens, key=lambda a: confs[a]["parametros"])
res["B_seleccion"] = {
    "interpretacion_A_dos_primeras": {"orden": orden, "elegida": sel_a["traza"]["criterio_2_3"]["arquitectura_elegida"],
                                      "principal": sel_a["principal"]["id_ejecucion"],
                                      "coincide_con_registro": sel_a["principal"]["id_ejecucion"] == reg_sel["principal"]["id_ejecucion"]},
    "interpretacion_B_todas_en_margen": {"empatadas_auc": empatadas,
                                         "diferencias_con_primera": {a: round(mejor - confs[a]["auc_medio"], 6) for a in orden},
                                         "empatadas_sens": emp_sens, "elegida": gana_b},
    "cambia_la_seleccion": gana_b != sel_a["traza"]["criterio_2_3"]["arquitectura_elegida"],
    "configuraciones": confs,
    "nota": "La traza usa los AUC de la ficha redondeados a 6 decimales, como el código congelado.",
}

# ------------------------------------------------------------------ C. umbrales
reg_u = json.loads((RAIZ / "registros/umbrales.json").read_text(encoding="utf-8"))
ids, y, s = leer_pred(RAIZ / "runs" / reg_sel["principal"]["id_ejecucion"])
u = fijar_umbrales(y, s, cfg_s["sensibilidad_objetivo_tau"])
pos = np.sort(s[y == 1])
neg = np.sort(s[y == 0])
tau, tau_y = u["tau"], u["tau_youden"]


def matriz(t):
    p = s >= t
    vp, fn = int((p & (y == 1)).sum()), int((~p & (y == 1)).sum())
    fp, vn = int((p & (y == 0)).sum()), int((~p & (y == 0)).sum())
    return {"umbral": t, "VP": vp, "FN": fn, "FP": fp, "VN": vn, "sens": vp / (vp + fn), "esp": vn / (vn + fp)}


rango_mejor = [float(neg.max()), float(pos[pos > neg.max()].min())]
# umbrales intermedios con esp 1,00 y sensibilidad mayor que con τ
mas_sens = [matriz(float(t)) for t in pos if t > neg.max() and t < tau]
res["C_umbrales"] = {
    "tau_registrado": reg_u["tau"], "tau_recalculado": tau, "coincide_tau": tau == reg_u["tau"],
    "tau_youden_registrado": reg_u["tau_youden"], "tau_youden_recalculado": tau_y, "coincide_youden": tau_y == reg_u["tau_youden"],
    "precision_registrada": "6 decimales (pred_validacion.csv guarda la puntuación con 6 decimales)",
    "regla": "positiva si puntuación ≥ umbral; τ = mayor valor observado con sensibilidad ≥ 0,90; Youden con empate → mayor",
    "matriz_tau": matriz(tau), "matriz_tau_youden": matriz(tau_y),
    "orden_estadistico_tau": {"posicion_ascendente_entre_positivos": int(np.searchsorted(pos, tau) + 1),
                              "posicion_descendente_entre_positivos": int((pos >= tau).sum()),
                              "positivos_excluidos": int((pos < tau).sum()),
                              "empates_en_tau": int((s == tau).sum())},
    "max_puntuacion_negativa": float(neg.max()), "segunda_negativa": float(neg[-2]),
    "positivos_por_encima_de_max_negativa": int((pos > neg.max()).sum()),
    "intervalo_esp1_sens_maxima": {"desde_excl": rango_mejor[0], "hasta_incl": rango_mejor[1],
                                   "sens": float((pos >= rango_mejor[1]).mean())},
    "umbrales_observados_entre_max_neg_y_tau": {"n": len(mas_sens),
                                                "sens_min": min(m["sens"] for m in mas_sens) if mas_sens else None,
                                                "sens_max": max(m["sens"] for m in mas_sens) if mas_sens else None},
    "puntuaciones_positivas_mas_bajas": [round(float(v), 6) for v in pos[:12]],
}

# ------------------------------------------------------------------ D. exploratorio de desarrollo
cfg_d = cargar_config("datos")
ficha_e = {f["id_imagen"]: f for f in csv.DictReader(open(RAIZ / "registros/ficha_auditoria_tbx11k.csv", encoding="utf-8", newline=""))}
fn_ids = [i for i, yy, ss in zip(ids, y, s) if yy == 1 and ss < tau]
res["D_falsos_negativos_tau"] = {
    "n": len(fn_ids),
    "casos": [{"id": i, "categoria": ficha_e[i]["categoria_publicada"], "puntuacion": float(s[ids.index(i)]),
               "clasif_tau_youden": "positiva" if s[ids.index(i)] >= tau_y else "negativa"} for i in sorted(fn_ids, key=lambda k: s[ids.index(k)])],
    "categorias_positivos_validacion": {c: sum(1 for i, yy in zip(ids, y) if yy == 1 and ficha_e[i]["categoria_publicada"] == c)
                                        for c in ("activa", "activa_y_latente")},
}
res["D_distribucion_puntuaciones"] = {
    "positivas": {"n": int(len(pos)), "min": float(pos.min()), "p05": float(np.quantile(pos, .05)), "mediana": float(np.median(pos)), "max": float(pos.max())},
    "negativas": {"n": int(len(neg)), "min": float(neg.min()), "mediana": float(np.median(neg)), "p95": float(np.quantile(neg, .95)),
                  "p99": float(np.quantile(neg, .99)), "max": float(neg.max())},
    "negativas_sobre_0_05": int((neg >= 0.05).sum()), "negativas_sobre_0_01": int((neg >= 0.01).sum()),
}

# estadísticas de imagen por clase (entrenamiento + validación de desarrollo)
from PIL import Image  # noqa: E402

estad = []
for conj in ("entrenamiento", "validacion_desarrollo"):
    for m in cargar_muestras(conj):
        with Image.open(m.ruta) as im:
            a = np.asarray(im.convert("L"), dtype=np.float32)
        b = 32
        borde = np.concatenate([a[:b].ravel(), a[-b:].ravel(), a[b:-b, :b].ravel(), a[b:-b, -b:].ravel()])
        centro = a[128:384, 128:384]
        estad.append({"id": m.id, "conjunto": conj, "y": m.y, "categoria": ficha_e[m.id]["categoria_publicada"],
                      "media": float(a.mean()), "desv": float(a.std()), "p01": float(np.percentile(a, 1)), "p99": float(np.percentile(a, 99)),
                      "borde_media": float(borde.mean()), "centro_media": float(centro.mean()),
                      "frac_saturados": float((a >= 250).mean()), "frac_negros": float((a <= 5).mean()),
                      "bytes": (m.ruta.stat().st_size), "formato": m.ruta.suffix.lower()})
escribir_csv(MAN / "desarrollo_estadisticas_imagen.csv", estad)
yy = np.array([e["y"] for e in estad])
auc_univ = {}
for k in ("media", "desv", "p01", "p99", "borde_media", "centro_media", "frac_saturados", "frac_negros", "bytes"):
    v = np.array([e[k] for e in estad], float)
    a_ = roc_auc_score(yy, v)
    auc_univ[k] = round(max(a_, 1 - a_), 4)
res["D_atajos_estadisticas_imagen"] = {
    "n_imagenes": len(estad), "n_pos": int(yy.sum()),
    "auc_univariado_max(AUC,1-AUC)": auc_univ,
    "formatos_por_clase": {str(c): sorted({e["formato"] for e in estad if e["y"] == c}) for c in (0, 1)},
    "medianas_por_categoria": {c: {k: round(float(np.median([e[k] for e in estad if e["categoria"] == c])), 4)
                                   for k in ("media", "desv", "borde_media", "frac_negros", "bytes")}
                               for c in sorted({e["categoria"] for e in estad})},
    "interpretacion": "Un AUC univariado alto de una propiedad global (no anatómica) indicaría un posible atajo; no demuestra su uso por el modelo.",
}

# ------------------------------------------------------------------ figuras de desarrollo
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.family": "Times New Roman", "font.size": 10})
fig, ax = plt.subplots(figsize=(6.3, 3.2), dpi=300)
bins = np.linspace(0, 1, 51)
ax.hist(neg, bins=bins, alpha=.7, label=f"Negativas (n = {len(neg)})", color="#4c72b0", log=True)
ax.hist(pos, bins=bins, alpha=.7, label=f"Positivas (n = {len(pos)})", color="#c44e52", log=True)
ax.axvline(tau, ls="--", c="k", lw=1, label=f"τ = {tau:.4f}")
ax.axvline(tau_y, ls=":", c="k", lw=1, label=f"τ′ = {tau_y:.4f}")
ax.set_xlabel("Puntuación del modelo (validación de desarrollo)")
ax.set_ylabel("Frecuencia (escala log.)")
ax.legend(fontsize=8, frameon=False)
fig.tight_layout()
fig.savefig(FIG / "M09_distribucion_puntuaciones_desarrollo.png")
fig.savefig(FIG / "M09_distribucion_puntuaciones_desarrollo.svg")
plt.close(fig)

fig, axs = plt.subplots(1, 3, figsize=(7.5, 2.6), dpi=300, sharey=True)
for ax, arq in zip(axs, ("resnet50", "densenet121", "efficientnet_b0")):
    for r in ficha:
        if r["arquitectura"] != arq:
            continue
        h = list(csv.DictReader(open(RAIZ / "runs" / r["id_ejecucion"] / "historial.csv", encoding="utf-8", newline="")))
        ax.plot([int(x["epoca"]) for x in h], [float(x["perdida_entrenamiento"]) for x in h], lw=.8,
                color={"0.0001": "#4c72b0", "0.0003": "#55a868", "0.001": "#c44e52"}[r["tasa_aprendizaje"]])
    ax.set_title(arq, fontsize=9)
    ax.set_xlabel("Época")
    ax.set_yscale("log")
axs[0].set_ylabel("Pérdida de entrenamiento")
from matplotlib.lines import Line2D  # noqa: E402
axs[-1].legend([Line2D([], [], color=c) for c in ("#4c72b0", "#55a868", "#c44e52")], ["1e-4", "3e-4", "1e-3"], fontsize=7, frameon=False)
fig.tight_layout()
fig.savefig(FIG / "curvas_perdida_entrenamiento_27.png")
plt.close(fig)

(EVI / "oe1_auditoria.json").write_bytes((json.dumps(res, ensure_ascii=False, indent=1) + "\n").encode())
print(json.dumps({k: v for k, v in res.items() if k not in ("A_resumen_configuraciones",)}, ensure_ascii=False, indent=1)[:9000])
