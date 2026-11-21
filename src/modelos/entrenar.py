"""Paso 2.2: entrenamiento de una ejecución (Tabla 9) y ejecución piloto.

  python -m src.modelos.entrenar --arq resnet50 --lr 1e-4 --semilla 1
  python -m src.modelos.entrenar --piloto [--arq densenet121]

Protocolo: pesos IMAGENET1K_V1 de torchvision, salida única, BCEWithLogits, AdamW con
decaimiento de pesos 1e-4, lotes de 16, AMP, decaimiento coseno, máximo 30 épocas y parada
temprana con paciencia 5 sobre el AUC de validación (se conserva la mejor época).

Salida: runs/<arq>_<lr>_<semilla>/ con mejor.pt, historial.csv, pred_validacion.csv (id, y, score),
meta.json y la marca COMPLETO.

El piloto usa 200 imágenes de entrenamiento y 200 de validación de desarrollo y corre 1 época
completa del pipeline, lo que comprueba que el AUC se calcula. Después mide el rendimiento en
régimen estable con el cargador real: 5 lotes de calentamiento y 30 lotes medidos, excluido el
arranque de los workers (spawn en Windows). Con eso escribe registros/estimacion_tiempo.md. No cuenta dentro de las 27 y su
carpeta se borra al terminar.

Nunca abre la prueba interna.
"""
from __future__ import annotations

import os

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")   # antes de inicializar CUDA

import argparse
import csv
import io
import json
import random
import shutil
import sys
import time
import warnings
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import roc_auc_score, roc_curve
from torch import nn
from torchvision import models

from src.comun import cargar_config, ruta, sha256_archivo
from src.datos.preprocesamiento import cargador, cargar_muestras

CONSTRUCTORES = {
    "resnet50": (models.resnet50, models.ResNet50_Weights),
    "densenet121": (models.densenet121, models.DenseNet121_Weights),
    "efficientnet_b0": (models.efficientnet_b0, models.EfficientNet_B0_Weights),
}


# ---------------------------------------------------------------- reproducibilidad
def fijar_semillas(semilla: int) -> list[str]:
    random.seed(semilla)
    np.random.seed(semilla)
    torch.manual_seed(semilla)
    torch.cuda.manual_seed_all(semilla)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.use_deterministic_algorithms(True, warn_only=True)
    return []


# ---------------------------------------------------------------- modelo
def construir_modelo(arq: str, pesos: str | None) -> nn.Module:
    """Red de torchvision con la capa final reemplazada por una salida única.
    `pesos=None` solo se usa en las pruebas (sin descargar pesos)."""
    fn, enum_pesos = CONSTRUCTORES[arq]
    m = fn(weights=getattr(enum_pesos, pesos) if pesos else None)
    if arq == "resnet50":
        m.fc = nn.Linear(m.fc.in_features, 1)
    elif arq == "densenet121":
        m.classifier = nn.Linear(m.classifier.in_features, 1)
    else:
        m.classifier[-1] = nn.Linear(m.classifier[-1].in_features, 1)
    return m


def n_parametros(m: nn.Module) -> int:
    return sum(p.numel() for p in m.parameters())


# ---------------------------------------------------------------- métricas de validación
def sens_con_esp(y: np.ndarray, s: np.ndarray, esp_min: float) -> float:
    """Mayor sensibilidad entre los umbrales con especificidad ≥ esp_min."""
    fpr, tpr, _ = roc_curve(y, s)
    ok = (1 - fpr) >= esp_min
    return float(tpr[ok].max()) if ok.any() else 0.0


@torch.no_grad()
def predecir(modelo, dl, dispositivo, amp: bool) -> tuple[np.ndarray, np.ndarray, list[int]]:
    modelo.eval()
    ys, ss, idx = [], [], []
    for x, y, i in dl:
        with torch.autocast(device_type=dispositivo.type, dtype=torch.float16, enabled=amp):
            logit = modelo(x.to(dispositivo, non_blocking=True)).squeeze(1)
        ss.append(torch.sigmoid(logit.float()).cpu().numpy())
        ys.append(y.numpy())
        idx += i.tolist()
    return np.concatenate(ys), np.concatenate(ss), idx


# ---------------------------------------------------------------- entrenamiento
def nombre_ejecucion(arq: str, lr: float, semilla: int) -> str:
    return f"{arq}_{lr:.0e}_{semilla}"


def entrenar(arq: str, lr: float, semilla: int, cfg: dict, dir_salida: Path,
             muestras_tr=None, muestras_va=None, epocas_max: int | None = None) -> dict:
    with warnings.catch_warnings(record=True) as avisos:
        warnings.simplefilter("always")
        fijar_semillas(semilla)
        disp = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        amp = bool(cfg["amp"]) and disp.type == "cuda"
        acum = int(cfg["acumulacion_gradiente"][arq])
        cfg_l = dict(cfg, tam_lote=cfg["tam_lote"] // acum)
        muestras_tr = muestras_tr or cargar_muestras("entrenamiento")
        muestras_va = muestras_va or cargar_muestras("validacion_desarrollo")
        dl_tr = cargador(muestras_tr, cfg_l, entrenamiento=True, semilla=semilla)
        dl_va = cargador(muestras_va, cfg_l, entrenamiento=False, semilla=semilla)

        modelo = construir_modelo(arq, cfg["pesos"]).to(disp)
        opt = torch.optim.AdamW(modelo.parameters(), lr=lr, weight_decay=cfg["decaimiento_pesos"])
        epocas_max = epocas_max or cfg["epocas_max"]
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epocas_max)
        escalador = torch.amp.GradScaler("cuda", enabled=amp)
        perdida_fn = nn.BCEWithLogitsLoss()

        dir_salida.mkdir(parents=True, exist_ok=True)
        historial, mejor_auc, mejor_ep, sin_mejora = [], -1.0, 0, 0
        mejor_pred = None
        t0 = time.perf_counter()
        for ep in range(1, epocas_max + 1):
            modelo.train()
            te, perd_acum, n = time.perf_counter(), 0.0, 0
            opt.zero_grad(set_to_none=True)
            for k, (x, y, _) in enumerate(dl_tr, start=1):
                x, y = x.to(disp, non_blocking=True), y.to(disp, non_blocking=True)
                with torch.autocast(device_type=disp.type, dtype=torch.float16, enabled=amp):
                    perdida = perdida_fn(modelo(x).squeeze(1), y) / acum
                escalador.scale(perdida).backward()
                if k % acum == 0 or k == len(dl_tr):
                    escalador.step(opt)
                    escalador.update()
                    opt.zero_grad(set_to_none=True)
                perd_acum += perdida.item() * acum * len(y)
                n += len(y)
            t_tr = time.perf_counter() - te
            tv = time.perf_counter()
            y_va, s_va, idx = predecir(modelo, dl_va, disp, amp)
            t_va = time.perf_counter() - tv
            auc = float(roc_auc_score(y_va, s_va))
            sens70 = sens_con_esp(y_va, s_va, cfg["especificidad_minima"])
            historial.append({"epoca": ep, "lr": sched.get_last_lr()[0], "perdida_entrenamiento": perd_acum / n,
                              "auc_validacion": auc, "sens_con_esp70": sens70,
                              "seg_entrenamiento": round(t_tr, 2), "seg_validacion": round(t_va, 2)})
            sched.step()
            print(f"[{nombre_ejecucion(arq, lr, semilla)}] época {ep}: pérdida {perd_acum / n:.4f} "
                  f"AUC {auc:.4f} sens@esp70 {sens70:.3f} ({t_tr:.0f}+{t_va:.0f} s)", flush=True)
            if auc > mejor_auc:
                mejor_auc, mejor_ep, sin_mejora = auc, ep, 0
                torch.save(modelo.state_dict(), dir_salida / "mejor.pt")
                mejor_pred = (y_va, s_va, idx, sens70)
            else:
                sin_mejora += 1
                if sin_mejora >= cfg["paciencia"]:
                    break
        t_total = time.perf_counter() - t0

        y_va, s_va, idx, sens70 = mejor_pred
        _escribir_csv(dir_salida / "historial.csv", historial)
        _escribir_csv(dir_salida / "pred_validacion.csv",
                      [{"id": muestras_va[i].id, "y": int(y), "score": f"{s:.6f}"}
                       for i, y, s in zip(idx, y_va, s_va)])
    meta = {
        "id_ejecucion": nombre_ejecucion(arq, lr, semilla), "arquitectura": arq,
        "tasa_aprendizaje": lr, "semilla": semilla, "epoca_mejor": mejor_ep,
        "epocas_totales": len(historial), "auc_validacion": mejor_auc, "sens_con_esp70": sens70,
        "parametros": n_parametros(modelo), "tiempo_entrenamiento_seg": round(t_total, 1),
        "sha256_pesos": sha256_archivo(dir_salida / "mejor.pt"),
        "acumulacion_gradiente": acum, "amp": amp, "dispositivo": torch.cuda.get_device_name(0) if disp.type == "cuda" else "cpu",
        "avisos_no_deterministas": sorted({str(a.message)[:200] for a in avisos if "determinis" in str(a.message)}),
        "fecha_fin": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    (dir_salida / "meta.json").write_bytes((json.dumps(meta, ensure_ascii=False, indent=2) + "\n").encode())
    (dir_salida / "COMPLETO").write_text(meta["fecha_fin"], encoding="utf-8")
    return meta | {"historial": historial}


def _escribir_csv(path: Path, filas: list[dict]) -> None:
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=list(filas[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(filas)
    path.write_bytes(buf.getvalue().encode("utf-8"))


# ---------------------------------------------------------------- piloto
def submuestra_estratificada(muestras, n: int, semilla: int):
    rng = random.Random(semilla)
    pos = [m for m in muestras if m.y == 1]
    neg = [m for m in muestras if m.y == 0]
    n_pos = max(10, round(n * len(pos) / len(muestras)))
    return sorted(rng.sample(pos, n_pos) + rng.sample(neg, n - n_pos), key=lambda m: m.id)


def medir_rendimiento(arq: str, cfg: dict, muestras_tr, muestras_va,
                      calentamiento: int = 5, medidos: int = 30) -> tuple[float, float]:
    """img/s de entrenamiento y de validación en régimen estable (cargador real, AMP, lote de la config)."""
    fijar_semillas(1)
    disp = torch.device("cuda")
    acum = int(cfg["acumulacion_gradiente"][arq])
    cfg_l = dict(cfg, tam_lote=cfg["tam_lote"] // acum)
    m = construir_modelo(arq, cfg["pesos"]).to(disp)
    opt = torch.optim.AdamW(m.parameters(), lr=1e-4, weight_decay=cfg["decaimiento_pesos"])
    esc, f = torch.amp.GradScaler("cuda"), nn.BCEWithLogitsLoss()

    def cronometrar(dl, entrenar_paso: bool) -> float:
        m.train(entrenar_paso)
        n, t0 = 0, None
        with torch.set_grad_enabled(entrenar_paso):
            for k, (x, y, _) in enumerate(dl):
                if k == calentamiento:
                    torch.cuda.synchronize(); t0 = time.perf_counter()
                x, y = x.to(disp, non_blocking=True), y.to(disp, non_blocking=True)
                with torch.autocast("cuda", dtype=torch.float16):
                    out = m(x).squeeze(1)
                if entrenar_paso:
                    esc.scale(f(out, y)).backward(); esc.step(opt); esc.update(); opt.zero_grad()
                if k >= calentamiento:
                    n += len(y)
                if k == calentamiento + medidos - 1:
                    break
        torch.cuda.synchronize()
        return n / (time.perf_counter() - t0)

    tr = cronometrar(cargador(muestras_tr, cfg_l, True, 1), True)
    va = cronometrar(cargador(muestras_va, cfg_l, False, 1), False)
    return tr, va


def piloto(arqs: list[str], cfg: dict) -> int:
    p = cfg["piloto"]
    tr_full, va_full = cargar_muestras("entrenamiento"), cargar_muestras("validacion_desarrollo")
    tr = submuestra_estratificada(tr_full, p["n_entrenamiento"], 0)
    va = submuestra_estratificada(va_full, p["n_validacion"], 0)
    filas = []
    for arq in arqs:
        d = ruta(cfg["dir_runs"]) / f"_piloto_{arq}"
        torch.cuda.empty_cache()
        if torch.cuda.is_available():
            torch.cuda.reset_peak_memory_stats()
        try:
            r = entrenar(arq, cfg["tasas_aprendizaje"][0], 1, cfg, d, tr, va, epocas_max=p["epocas"])
        except torch.OutOfMemoryError:
            print(f"OOM con {arq} y lote {cfg['tam_lote']}: corresponde acumulación 2 × 8 (plan 2.2).")
            filas.append({"arq": arq, "oom": True})
            shutil.rmtree(d, ignore_errors=True)
            continue
        mem = torch.cuda.max_memory_allocated() / 2 ** 30 if torch.cuda.is_available() else 0
        v_tr, v_va = medir_rendimiento(arq, cfg, tr_full, va_full)
        ep_seg = len(tr_full) / v_tr + len(va_full) / v_va
        filas.append({"arq": arq, "oom": False, "auc": r["auc_validacion"], "mem_gb": round(mem, 2),
                      "img_s_tr": round(v_tr, 1), "img_s_va": round(v_va, 1),
                      "min_epoca": round(ep_seg / 60, 1)})
        shutil.rmtree(d, ignore_errors=True)        # el piloto no cuenta y se borra
    _escribir_estimacion(filas, cfg, len(tr_full), len(va_full))
    return 1 if any(f["oom"] for f in filas) else 0


def _escribir_estimacion(filas, cfg, n_tr, n_va):
    n_lr, n_sem = len(cfg["tasas_aprendizaje"]), len(cfg["semillas"])
    lineas = ["# Estimación de tiempo de la rejilla (paso 2.2, piloto)", "",
              f"Fecha: {datetime.now().astimezone():%d/%m/%Y %H:%M}. GPU: "
              f"{torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'cpu'}.",
              f"Piloto: {cfg['piloto']['n_entrenamiento']} imágenes de entrenamiento y "
              f"{cfg['piloto']['n_validacion']} de validación, 1 época (comprueba el pipeline y el AUC). "
              f"Rendimiento medido en régimen estable con el cargador real (lote {cfg['tam_lote']}, AMP, "
              f"{cfg['num_workers']} workers, algoritmos deterministas): 5 lotes de calentamiento + 30 medidos. "
              f"Extrapolado a una época completa ({n_tr} + {n_va} imágenes).", "",
              "No incluye el arranque de los workers (unos segundos por ejecución, porque son persistentes).", "",
              "| Arquitectura | OOM con lote 16 | Memoria pico (GB) | img/s entrenamiento | img/s validación | min/época | 9 ejecuciones × 30 épocas (h, máximo) |",
              "|---|---|---|---|---|---|---|"]
    total_max = 0.0
    for f in filas:
        if f["oom"]:
            lineas.append(f"| {f['arq']} | **sí** | — | — | — | — | — |")
            continue
        h = f["min_epoca"] * cfg["epocas_max"] * n_lr * n_sem / 60
        total_max += h
        lineas.append(f"| {f['arq']} | no | {f['mem_gb']} | {f['img_s_tr']} | {f['img_s_va']} | "
                      f"{f['min_epoca']} | {h:.1f} |")
    lineas += ["", f"**Total máximo (27 ejecuciones × 30 épocas): {total_max:.1f} h.** Con parada temprana "
               "(paciencia 5) el tiempo real será menor; una suposición razonable es del 40 al 70 % del máximo, "
               f"es decir unas {0.4 * total_max:.0f} a {0.7 * total_max:.0f} h.",
               "", "El AUC del piloto (200 imágenes, 1 época) solo comprueba que el cálculo funciona; no es un resultado.", ""]
    p = ruta("registros/estimacion_tiempo.md")
    p.write_bytes("\n".join(lineas).encode("utf-8"))
    print("\n".join(lineas))


def main(argv: list[str] | None = None) -> int:
    cfg = cargar_config("entrenamiento")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arq", choices=cfg["arquitecturas"])
    ap.add_argument("--lr", type=float)
    ap.add_argument("--semilla", type=int)
    ap.add_argument("--piloto", action="store_true")
    a = ap.parse_args(argv)
    if a.piloto:
        return piloto([a.arq] if a.arq else cfg["arquitecturas"], cfg)
    if a.arq is None or a.lr is None or a.semilla is None:
        ap.error("--arq, --lr y --semilla son obligatorios fuera del piloto")
    if not any(np.isclose(a.lr, x) for x in cfg["tasas_aprendizaje"]) or a.semilla not in cfg["semillas"]:
        ap.error("lr o semilla fuera del espacio de búsqueda de la Tabla 9")
    d = ruta(cfg["dir_runs"]) / nombre_ejecucion(a.arq, a.lr, a.semilla)
    if (d / "COMPLETO").exists():
        print(f"Ya completa: {d}")
        return 0
    r = entrenar(a.arq, a.lr, a.semilla, cfg, d)
    print(json.dumps({k: v for k, v in r.items() if k != "historial"}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
