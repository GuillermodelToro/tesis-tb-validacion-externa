"""Paso 4.2 (OE2): evaluación ÚNICA de la prueba interna con el modelo congelado.

  # preparación (solo validación de desarrollo; no toca datos reservados):
  env -u PYTHONPATH .venv/Scripts/python.exe -m src.evaluacion.inferencia --preparacion
  # control de preejecución sin inferencia (escribe oe2/02_Control_preejecucion_OE2.json):
  env -u PYTHONPATH .venv/Scripts/python.exe -m src.evaluacion.inferencia --control
  # evaluación oficial (una sola vez; exige todos los controles):
  env -u PYTHONPATH .venv/Scripts/python.exe -m src.evaluacion.inferencia --permitir-prueba-interna
  # verificación posterior:
  env -u PYTHONPATH .venv/Scripts/python.exe -m src.evaluacion.inferencia --verificar-unica

Modo evaluación, sin gradientes, sin aumento ni balanceo, con el preprocesamiento y la función de predicción
congelados (src/datos/preprocesamiento.py, src/modelos/entrenar.py::predecir). Puntuación oficial = EN-01.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import torch

from src.comun import cargar_config, ruta, sha256_archivo
from src.datos.preprocesamiento import cargador, cargar_muestras
from src.evaluacion import resultados_oe2 as R
from src.modelos.entrenar import construir_modelo

CODIGO_CONGELADO = ["src/datos/preprocesamiento.py", "src/modelos/entrenar.py", "configs/entrenamiento.yaml",
                    "configs/datos.yaml", "registros/particion.csv"]


def ahora() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def git(*a: str) -> str:
    return subprocess.run(["git", *a], cwd=ruta("."), capture_output=True, text=True).stdout.strip()


def puntuacion_oficial(s: float) -> float:
    """EN-01: idéntico a src/modelos/entrenar.py (f"{s:.6f}")."""
    return float(f"{s:.6f}") if math.isfinite(s) else math.nan


@torch.no_grad()
def predecir_con_logit(modelo, dl, dispositivo, amp: bool):
    """Mismo cálculo que entrenar.predecir (autocast FP16, sigmoide en float32), conservando el logit."""
    modelo.eval()
    ys, ls, ss, idx = [], [], [], []
    for x, y, i in dl:
        with torch.autocast(device_type=dispositivo.type, dtype=torch.float16, enabled=amp):
            logit = modelo(x.to(dispositivo, non_blocking=True)).squeeze(1)
        lf = logit.float()
        ls.append(lf.cpu().numpy())
        ss.append(torch.sigmoid(lf).cpu().numpy())
        ys.append(y.numpy())
        idx += i.tolist()
    return np.concatenate(ys), np.concatenate(ls), np.concatenate(ss), idx


def _modelos(reg: dict) -> list[dict]:
    return [reg["modelo"]] + reg["modelos_secundarios"]


def _cargar(m: dict, disp):
    p = ruta(m["archivo"])
    sha = sha256_archivo(p)
    if sha != m["sha256_pesos"]:
        raise RuntimeError(f"SHA-256 de {p.name} no coincide con el registro de congelamiento")
    red = construir_modelo(m["arquitectura"], None)
    red.load_state_dict(torch.load(p, map_location="cpu", weights_only=True))
    return red.to(disp), sha


def _categorias() -> dict[str, str]:
    cfg = cargar_config("datos")
    with open(ruta(cfg["auditoria"]["ficha"]), encoding="utf-8", newline="") as f:
        return {r["id_imagen"]: r["categoria_publicada"] for r in csv.DictReader(f)}


def _recuentos_particion() -> dict:
    cfg = cargar_config("datos")
    with open(ruta(cfg["particion"]["salida"]), encoding="utf-8", newline="") as f:
        asign = {r["id"]: r["conjunto"] for r in csv.DictReader(f)}
    with open(ruta(cfg["auditoria"]["ficha"]), encoding="utf-8", newline="") as f:
        ficha = {r["id_imagen"]: r for r in csv.DictReader(f)}
    out = {}
    for c in ("prueba_interna", "latente_interna"):
        ids = [i for i, k in asign.items() if k == c]
        out[c] = {"n": len(ids), "positivas": sum(ficha[i]["clase_estudio"] == "1" and ficha[i]["categoria_publicada"] != "latente" for i in ids),
                  "ids_unicos": len(set(ids)) == len(ids)}
    return out


def controles_preejecucion(cfg: dict, reg: dict) -> list[dict]:
    """Prompt 2, Fase 1. Cada control: requisito, evidencia, estado (cumple/falla), critico."""
    c = []

    def add(req, ok, ev, critico=True):
        c.append({"requisito": req, "estado": "cumple" if ok else "falla", "critico": critico, "evidencia": ev})

    p = ruta(cfg["constancia_h3"])
    prov = ruta(cfg["declaracion_h3_provisional"])
    hay_pdf = p.is_file() and p.stat().st_size > 0
    c.append({"requisito": "H3: constancia del envío del registro de congelamiento al asesor (plan v1.4, paso 3.3)",
              "estado": "cumple" if hay_pdf else ("cumple_con_salvedad" if prov.is_file() else "falla"), "critico": True,
              "evidencia": {"archivo": cfg["constancia_h3"], "sha256": sha256_archivo(p) if hay_pdf else None,
                            "modificado": datetime.fromtimestamp(p.stat().st_mtime).astimezone().isoformat(timespec="seconds") if hay_pdf else None,
                            "declaracion_provisional": cfg["declaracion_h3_provisional"] if prov.is_file() else None,
                            "sha256_declaracion": sha256_archivo(prov) if prov.is_file() else None,
                            "salvedad": None if hay_pdf else "Constancia firmada pendiente; se evalúa con la declaración provisional de los tesistas (DEV-09 si la constancia resultara posterior)"}})
    d = ruta(cfg["decisiones"])
    dec = json.loads(d.read_text(encoding="utf-8")) if d.is_file() else {}
    for k, txt in (("h3_aprobado", "H3 aprobado por el asesor"), ("en01_aprobada", "EN-01 aprobada (definición de la puntuación)"),
                   ("en06_aprobada", "EN-06 aprobada (casos degenerados)"), ("duplicados_resueltos", "Duplicados entre conjuntos resueltos"),
                   ("etica_fase_publica", "Requisito ético de la fase pública (exoneración)")):
        add(txt, bool(dec.get(k)), {"archivo": cfg["decisiones"], "valor": dec.get(k)})
    for m in _modelos(reg):
        pm = ruta(m["archivo"])
        sha = sha256_archivo(pm) if pm.is_file() else None
        add(f"SHA-256 de {m['archivo']}", sha == m["sha256_pesos"], {"registrado": m["sha256_pesos"], "calculado": sha})
    for mod in ("src.modelos.congelar", "src.datos.particion"):
        r = subprocess.run([sys.executable, "-m", mod, "--verificar"], cwd=ruta("."), capture_output=True, text=True)
        add(f"{mod} --verificar", r.returncode == 0, {"codigo": r.returncode, "salida": (r.stdout + r.stderr)[-300:]})
    sucio = git("status", "--porcelain")
    add("Árbol Git limpio (código y configuración versionados)", sucio == "", {"git_status": sucio[:500], "commit": git("rev-parse", "HEAD")})
    commit_cong = reg.get("commit_git")
    dif = git("diff", "--name-only", str(commit_cong), "HEAD", "--", *CODIGO_CONGELADO)
    add("Código de preprocesamiento/predicción y partición sin cambios desde el congelamiento", dif == "",
        {"commit_congelamiento": commit_cong, "archivos_con_cambios": dif})
    previas = [s for s in (cfg["salidas"]["ficha_predicciones"], cfg["salidas"]["marca_inicio"]) if ruta(s).exists()]
    add("No existe una evaluación interna previa", not previas, {"archivos_existentes": previas})
    rc = _recuentos_particion()
    esp = cfg["recuentos_esperados"]
    add("Recuentos de la partición (prueba interna y latentes)",
        rc["prueba_interna"]["n"] == esp["prueba_interna"]["n"] and rc["prueba_interna"]["positivas"] == esp["prueba_interna"]["positivas"]
        and rc["latente_interna"]["n"] == esp["latente_interna"]["n"] and all(v["ids_unicos"] for v in rc.values()), rc)
    umb = json.loads(ruta("registros/umbrales.json").read_text(encoding="utf-8"))
    add("Umbrales exactos coinciden (umbrales.json = registro de congelamiento)",
        umb["tau"] == reg["umbrales"]["tau"] and umb["tau_youden"] == reg["umbrales"]["tau_youden"],
        {"tau": reg["umbrales"]["tau"], "tau_youden": reg["umbrales"]["tau_youden"]})
    add("GPU disponible (mismo dispositivo que el congelamiento)", torch.cuda.is_available(),
        {"gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}, critico=True)
    return c


def puntuar(conjunto: str, oficial: bool, reg: dict, cfg_e: dict, id_ejec: str, modelos: list[dict] | None = None):
    disp = torch.device("cuda")
    muestras = cargar_muestras(conjunto, permitir_prueba_interna=oficial)
    cat = _categorias()
    filas = []
    tau, tauy = reg["umbrales"]["tau"], reg["umbrales"]["tau_youden"]
    for m in (modelos or _modelos(reg)):
        red, sha = _cargar(m, disp)
        dl = cargador(muestras, cfg_e, entrenamiento=False, semilla=0)
        y, lg, s, idx = predecir_con_logit(red, dl, disp, amp=bool(cfg_e["amp"]))
        fecha = ahora()
        vistos = set()
        for yi, li, si, i in zip(y, lg, s, idx):
            mu = muestras[i]
            assert int(yi) == mu.y and mu.id not in vistos
            vistos.add(mu.id)
            sb = float(si)
            p = puntuacion_oficial(sb)
            ok = math.isfinite(p)
            ct, cy = (int(p >= tau), int(p >= tauy)) if ok else ("", "")
            res = (lambda c: ("VP" if c and mu.y else "FP" if c else "FN" if mu.y else "VN") if ok else "")
            filas.append({"id_ejecucion": id_ejec, "id": mu.id, "conjunto": conjunto, "categoria_original": cat[mu.id],
                          "clase_referencia": mu.y, "arquitectura": m["arquitectura"], "id_ejecucion_modelo": m["id_ejecucion"],
                          "sha256_modelo": sha, "logit": repr(float(li)), "puntuacion_bruta": repr(sb),
                          "puntuacion": f"{p:.6f}" if ok else "nan", "tau": tau, "tau_youden": tauy,
                          "clase_predicha_tau": ct, "clase_predicha_tauY": cy, "resultado_tau": res(ct), "resultado_tau_youden": res(cy),
                          "estado": "procesada" if ok else "incidencia", "incidencia": "" if ok else "puntuación no finita",
                          "fecha_inferencia": fecha})
        assert len(vistos) == len(muestras), "no se puntuaron todas las imágenes"
        del red
        torch.cuda.empty_cache()
    return filas


def _ficha_h(filas: list[dict]) -> list[dict]:
    return [{"id": f["id"], "ambito": f["conjunto"], "modelo": f["id_ejecucion_modelo"], "sha256_modelo": f["sha256_modelo"],
             "clase_referencia": f["clase_referencia"], "puntuacion": f["puntuacion"],
             "clase_predicha_tau": f["clase_predicha_tau"], "clase_predicha_tauY": f["clase_predicha_tauY"],
             "ruta_gradcam": "", "fecha_inferencia": f["fecha_inferencia"]} for f in filas]


def calcular_y_escribir(pred_csv: Path, reg: dict, cfg: dict, dir_res: dict[str, Path]) -> dict:
    pred = R.leer_predicciones(pred_csv)
    tau, tauy = reg["umbrales"]["tau"], reg["umbrales"]["tau_youden"]
    p = pred[R.PRINCIPAL]
    filas, extra = R.medidas_principales(p["y"], p["s"], tau, tauy, cfg)
    R.escribir_csv(dir_res["resultados"], filas)
    R.escribir_csv(dir_res["secundario"], R.comparacion_arquitecturas(pred, cfg["nivel_confianza"]))
    m = extra["umbral_tau"]
    comprob = {"vp_mas_fn": m["vp"] + m["fn"], "vn_mas_fp": m["vn"] + m["fp"], "total": len(p["y"]),
               "ids_unicos": len(set(p["ids"])) == len(p["ids"]), "puntuaciones_finitas": bool(np.isfinite(p["s"]).all())}
    return {"comprobaciones": comprob, "delong": extra["delong"], "calibracion": extra["calibracion"],
            "curva_calibracion": extra["curva_calibracion"],
            "umbral_tau": extra["umbral_tau"], "umbral_tau_youden": extra["umbral_tau_youden"]}


def preparacion(reg, cfg, cfg_e) -> int:
    """Canalización completa sobre la validación de desarrollo (permitida) y comparación con el registro."""
    base = ruta("oe2/pruebas/preparacion_desarrollo")
    id_ejec = "prep_" + datetime.now().strftime("%Y%m%dT%H%M%S")
    filas = puntuar("validacion_desarrollo", False, reg, cfg_e, id_ejec)
    R.escribir_csv(base / "predicciones_desarrollo.csv", filas)
    info = calcular_y_escribir(base / "predicciones_desarrollo.csv", reg, cfg,
                               {"resultados": base / "resultados_desarrollo.csv", "secundario": base / "secundario_desarrollo.csv"})
    difs = {}
    for m in _modelos(reg):
        with open(ruta(f"runs/{m['id_ejecucion']}/pred_validacion.csv"), encoding="utf-8") as f:
            regp = {r["id"]: r["score"] for r in csv.DictReader(f)}
        nuevos = {f["id"]: f["puntuacion"] for f in filas if f["arquitectura"] == m["arquitectura"]}
        difs[m["id_ejecucion"]] = {"n": len(nuevos), "puntuaciones_distintas_al_registro": sum(regp[i] != v for i, v in nuevos.items()),
                                   "max_abs": max(abs(float(regp[i]) - float(v)) for i, v in nuevos.items())}
    out = {"id_ejecucion": id_ejec, "fecha": ahora(), "conjunto": "validacion_desarrollo",
           "comparacion_con_registro": difs, "auc": info["delong"]["auc"],
           "sens_tau": info["umbral_tau"]["sensibilidad"], "esp_tau": info["umbral_tau"]["especificidad"],
           "sens_tau_youden": info["umbral_tau_youden"]["sensibilidad"], "esp_tau_youden": info["umbral_tau_youden"]["especificidad"],
           "calibracion": info["calibracion"], "comprobaciones": info["comprobaciones"]}
    (base / "preparacion.json").write_bytes((json.dumps(out, ensure_ascii=False, indent=1, default=str) + "\n").encode())
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    return 0 if all(v["puntuaciones_distintas_al_registro"] == 0 for v in difs.values()) else 1


def oficial(reg, cfg, cfg_e) -> int:
    ctrl = controles_preejecucion(cfg, reg)
    out_ctrl = ruta("oe2/02_Control_preejecucion_OE2.json")
    out_ctrl.parent.mkdir(parents=True, exist_ok=True)
    out_ctrl.write_bytes((json.dumps({"fecha": ahora(), "modo": "oficial", "controles": ctrl}, ensure_ascii=False, indent=1) + "\n").encode())
    fallos = [x["requisito"] for x in ctrl if x["critico"] and x["estado"] not in ("cumple", "cumple_con_salvedad")]
    if fallos:
        print("DETENIDO: no se cumplen los controles de preejecución:\n - " + "\n - ".join(fallos))
        return 3
    S = {k: ruta(v) for k, v in cfg["salidas"].items()}
    id_ejec = "oe2_" + datetime.now().strftime("%Y%m%dT%H%M%S")
    t0 = ahora()
    S["marca_inicio"].write_bytes((json.dumps({"id_ejecucion": id_ejec, "inicio": t0, "commit": git("rev-parse", "HEAD")},
                                              ensure_ascii=False, indent=1) + "\n").encode())
    filas = puntuar(cfg["conjuntos"]["principal"], True, reg, cfg_e, id_ejec)
    lat = puntuar(cfg["conjuntos"]["latente"], True, reg, cfg_e, id_ejec, modelos=[reg["modelo"]])
    R.escribir_csv(S["predicciones_detalle"], filas)
    R.escribir_csv(S["predicciones_latente"], lat)
    R.escribir_csv(S["ficha_predicciones"], _ficha_h(filas + lat))
    info = calcular_y_escribir(S["predicciones_detalle"], reg, cfg, {"resultados": S["resultados"], "secundario": S["secundario"]})
    s_lat = np.array([float(f["puntuacion"]) for f in lat])
    R.escribir_csv(S["latente"], R.latente(s_lat, reg["umbrales"]["tau"], reg["umbrales"]["tau_youden"], cfg["nivel_confianza"]))
    esp = cfg["recuentos_esperados"]["prueba_interna"]
    c = info["comprobaciones"]
    c["coinciden_con_lo_esperado"] = (c["vp_mas_fn"] == esp["positivas"] and c["vn_mas_fp"] == esp["negativas"] and c["total"] == esp["n"])
    hashes_despues = {m["archivo"]: sha256_archivo(ruta(m["archivo"])) == m["sha256_pesos"] for m in _modelos(reg)}
    man = {"id_ejecucion": id_ejec, "inicio": t0, "fin": ahora(), "commit": git("rev-parse", "HEAD"),
           "comando": "python -m src.evaluacion.inferencia --permitir-prueba-interna",
           "hardware": {"gpu": torch.cuda.get_device_name(0), "so": platform.platform()},
           "software": {"python": platform.python_version(), "torch": torch.__version__, "cuda": torch.version.cuda},
           "lock_sha256": sha256_archivo(ruta("entorno/requirements.lock")),
           "modelos": [{k: m[k] for k in ("id_ejecucion", "arquitectura", "archivo", "sha256_pesos")} for m in _modelos(reg)],
           "hashes_modelos_sin_cambios_tras_evaluar": hashes_despues,
           "umbrales": reg["umbrales"], "definicion_puntuacion": "EN-01: predecir(AMP) + f'{s:.6f}'",
           "recuentos": {"prueba_interna_por_modelo": len(filas) // 3, "latente_interna": len(lat),
                         "incidencias": sum(f["estado"] != "procesada" for f in filas + lat)},
           "comprobaciones": c, "calibracion": info["calibracion"], "curva_calibracion": info["curva_calibracion"],
           "control_preejecucion": "oe2/02_Control_preejecucion_OE2.json",
           "salidas": {k: {"ruta": v, "sha256": sha256_archivo(ruta(v))} for k, v in cfg["salidas"].items()
                       if k not in ("manifiesto", "marca_inicio")}}
    S["manifiesto"].write_bytes((json.dumps(man, ensure_ascii=False, indent=1, default=str) + "\n").encode())
    print(json.dumps({"id_ejecucion": id_ejec, "comprobaciones": c, "incidencias": man["recuentos"]["incidencias"]}, ensure_ascii=False, indent=1))
    return 0


def recalcular_metricas(reg, cfg) -> int:
    """Recalcula los archivos de métricas desde las predicciones guardadas, SIN inferencia (p. ej., tras corregir
    el formato numérico). Conserva los originales en oe2/manifiestos/metricas_originales/ y lo anota en el manifiesto."""
    import shutil
    S = {k: ruta(v) for k, v in cfg["salidas"].items()}
    man = json.loads(S["manifiesto"].read_text(encoding="utf-8"))
    dest = ruta("oe2/manifiestos/metricas_originales")
    dest.mkdir(parents=True, exist_ok=True)
    antes = {}
    for k in ("resultados", "secundario", "latente"):
        shutil.copy2(S[k], dest / S[k].name)
        antes[k] = sha256_archivo(S[k])
    calcular_y_escribir(S["predicciones_detalle"], reg, cfg, {"resultados": S["resultados"], "secundario": S["secundario"]})
    with open(S["predicciones_latente"], encoding="utf-8") as f:
        s_lat = np.array([float(r["puntuacion"]) for r in csv.DictReader(f)])
    R.escribir_csv(S["latente"], R.latente(s_lat, reg["umbrales"]["tau"], reg["umbrales"]["tau_youden"], cfg["nivel_confianza"]))
    reg_rec = {"fecha": ahora(), "motivo": "recálculo desde predicciones guardadas (sin inferencia)",
               "sha256_antes": antes, "sha256_despues": {k: sha256_archivo(S[k]) for k in antes},
               "predicciones_sin_cambios": sha256_archivo(S["predicciones_detalle"]) == man["salidas"]["predicciones_detalle"]["sha256"]}
    man.setdefault("recalculos_metricas", []).append(reg_rec)
    for k in antes:
        man["salidas"][k]["sha256"] = reg_rec["sha256_despues"][k]
    S["manifiesto"].write_bytes((json.dumps(man, ensure_ascii=False, indent=1, default=str) + "\n").encode())
    print(json.dumps(reg_rec, ensure_ascii=False, indent=1))
    return 0 if reg_rec["predicciones_sin_cambios"] else 1


def verificar_unica(reg, cfg) -> int:
    S = {k: ruta(v) for k, v in cfg["salidas"].items()}
    if not S["ficha_predicciones"].exists():
        print("No existe evaluación interna.")
        return 1
    man = json.loads(S["manifiesto"].read_text(encoding="utf-8"))
    ok = True
    for k, v in man["salidas"].items():
        if sha256_archivo(ruta(v["ruta"])) != v["sha256"]:
            print(f"Cambió {v['ruta']}")
            ok = False
    shas = {m["sha256_pesos"] for m in _modelos(reg)}
    with open(S["ficha_predicciones"], encoding="utf-8") as f:
        usados = {r["sha256_modelo"] for r in csv.DictReader(f)}
    if not usados <= shas:
        print("La evaluación usó un modelo distinto del congelado")
        ok = False
    print("OK: evaluación única verificada" if ok else "FALLA")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--preparacion", action="store_true")
    g.add_argument("--control", action="store_true")
    g.add_argument("--permitir-prueba-interna", action="store_true")
    g.add_argument("--verificar-unica", action="store_true")
    g.add_argument("--recalcular-metricas", action="store_true")
    a = ap.parse_args(argv)
    cfg, cfg_e = cargar_config("evaluacion"), cargar_config("entrenamiento")
    reg = json.loads(ruta("registros/registro_congelamiento.json").read_text(encoding="utf-8"))
    if a.preparacion:
        return preparacion(reg, cfg, cfg_e)
    if a.control:
        ctrl = controles_preejecucion(cfg, reg)
        p = ruta("oe2/02_Control_preejecucion_OE2.json")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes((json.dumps({"fecha": ahora(), "modo": "control (sin inferencia)", "controles": ctrl}, ensure_ascii=False, indent=1) + "\n").encode())
        for x in ctrl:
            print(f"[{x['estado']:6}] {x['requisito']}")
        return 0 if all(x["estado"] in ("cumple", "cumple_con_salvedad") for x in ctrl if x["critico"]) else 3
    if a.verificar_unica:
        return verificar_unica(reg, cfg)
    if a.recalcular_metricas:
        return recalcular_metricas(reg, cfg)
    return oficial(reg, cfg, cfg_e)


if __name__ == "__main__":
    raise SystemExit(main())
