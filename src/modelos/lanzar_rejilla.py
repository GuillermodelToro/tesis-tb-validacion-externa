"""Paso 2.3: lanzador reanudable de las 27 ejecuciones (3 arquitecturas × 3 tasas × 3 semillas).

  python -m src.modelos.lanzar_rejilla            # corre las que falten, en orden fijo
  python -m src.modelos.lanzar_rejilla --estado   # informa n/27 COMPLETO; código 0 solo si 27/27

- Cada ejecución corre en su **propio proceso** (libera la memoria de la GPU entre ejecuciones).
- Si una carpeta ya tiene `mejor.pt` y la marca `COMPLETO`, se salta. Una carpeta incompleta
  (corte de luz, reinicio) se borra y la ejecución empieza de nuevo desde la época 1.
- Al terminar (o con --ficha) escribe `registros/ficha_entrenamiento.csv` (Anexo F, Tabla 24).
  La columna `seleccionada` se completa en el paso 3.1.

Las 27 ejecuciones deben correr en un único entorno (Tabla 9).
"""
from __future__ import annotations

import argparse
import csv
import io
import itertools
import json
import shutil
import subprocess
import sys
from datetime import datetime

from src.comun import RAIZ, cargar_config, ruta
from src.modelos.entrenar import nombre_ejecucion

CAMPOS_FICHA = ["id_ejecucion", "arquitectura", "tasa_aprendizaje", "semilla", "epoca_mejor",
                "epocas_totales", "auc_validacion", "sens_con_esp70", "parametros",
                "tiempo_entrenamiento", "sha256_pesos", "commit", "seleccionada"]


def combinaciones(cfg: dict):
    return list(itertools.product(cfg["arquitecturas"], cfg["tasas_aprendizaje"], cfg["semillas"]))


def completa(d) -> bool:
    return (d / "COMPLETO").exists() and (d / "mejor.pt").exists() and (d / "meta.json").exists()


def commit_actual() -> str:
    r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=RAIZ, capture_output=True, text=True)
    sucio = subprocess.run(["git", "status", "--porcelain", "--", "src", "configs"], cwd=RAIZ,
                           capture_output=True, text=True).stdout.strip()
    return r.stdout.strip() + ("-sucio" if sucio else "")


def escribir_ficha(cfg: dict) -> int:
    filas = []
    for arq, lr, sem in combinaciones(cfg):
        d = ruta(cfg["dir_runs"]) / nombre_ejecucion(arq, lr, sem)
        if not completa(d):
            continue
        m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        filas.append({"id_ejecucion": m["id_ejecucion"], "arquitectura": arq, "tasa_aprendizaje": lr,
                      "semilla": sem, "epoca_mejor": m["epoca_mejor"], "epocas_totales": m["epocas_totales"],
                      "auc_validacion": f"{m['auc_validacion']:.6f}", "sens_con_esp70": f"{m['sens_con_esp70']:.6f}",
                      "parametros": m["parametros"], "tiempo_entrenamiento": m["tiempo_entrenamiento_seg"],
                      "sha256_pesos": m["sha256_pesos"], "commit": m.get("commit", ""), "seleccionada": ""})
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=CAMPOS_FICHA, lineterminator="\n")
    w.writeheader()
    w.writerows(filas)
    ruta("registros/ficha_entrenamiento.csv").write_bytes(buf.getvalue().encode("utf-8"))
    return len(filas)


def estado(cfg: dict) -> int:
    comb = combinaciones(cfg)
    hechas = [c for c in comb if completa(ruta(cfg["dir_runs"]) / nombre_ejecucion(*c))]
    for c in comb:
        print(("COMPLETO  " if c in hechas else "pendiente ") + nombre_ejecucion(*c))
    print(f"{len(hechas)}/{len(comb)} COMPLETO")
    return 0 if len(hechas) == len(comb) else 1


def main(argv=None) -> int:
    cfg = cargar_config("entrenamiento")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--estado", action="store_true")
    ap.add_argument("--ficha", action="store_true", help="solo reescribe la ficha F")
    a = ap.parse_args(argv)
    if a.estado:
        return estado(cfg)
    if a.ficha:
        print(f"Ficha F: {escribir_ficha(cfg)} filas")
        return 0
    commit = commit_actual()
    if commit.endswith("-sucio"):
        print("DETENIDO: hay cambios sin commit en src/ o configs/. Las 27 ejecuciones deben "
              "salir de un único commit.")
        return 2
    bitacora = ruta("registros/bitacora_rejilla.log")
    for arq, lr, sem in combinaciones(cfg):
        d = ruta(cfg["dir_runs"]) / nombre_ejecucion(arq, lr, sem)
        if completa(d):
            continue
        if d.exists():
            shutil.rmtree(d)                  # incompleta: se repite desde cero
        inicio = datetime.now().astimezone().isoformat(timespec="seconds")
        r = subprocess.run([sys.executable, "-m", "src.modelos.entrenar", "--arq", arq,
                            "--lr", str(lr), "--semilla", str(sem)], cwd=RAIZ)
        with open(bitacora, "ab") as f:
            f.write(f"{inicio}\t{nombre_ejecucion(arq, lr, sem)}\tcodigo={r.returncode}\tcommit={commit}\n".encode())
        if r.returncode != 0:
            print(f"DETENIDO: {nombre_ejecucion(arq, lr, sem)} terminó con código {r.returncode}.")
            return r.returncode
        meta_p = d / "meta.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        meta["commit"] = commit
        meta_p.write_bytes((json.dumps(meta, ensure_ascii=False, indent=2) + "\n").encode())
        escribir_ficha(cfg)
    n = escribir_ficha(cfg)
    print(f"Ficha F: {n} filas")
    return estado(cfg)


if __name__ == "__main__":
    sys.exit(main())
