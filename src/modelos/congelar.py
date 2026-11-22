"""Paso 3.3: congelamiento del modelo (Anexo F, Tabla 25; hito H3).

  python -m src.modelos.congelar             # crea el registro y copia los pesos (solo lectura)
  python -m src.modelos.congelar --verificar # recalcula todos los SHA-256 y compara

Requisitos: seleccion.json (3.1), umbrales.json (3.2), conversión DICOM terminada (5.1) y árbol
Git limpio. Escribe:
- entorno/requirements.lock (`uv pip freeze` del entorno) y su SHA-256;
- modelo_congelado/{principal,secundario_*}.pt en modo de solo lectura (fuera de Git);
- registros/registro_congelamiento.json con la fecha y la hora, los responsables, el modelo, τ y τ′,
  el preprocesamiento, la conversión DICOM con su commit y parámetros, los modelos secundarios,
  el commit de Git y el SHA-256 de requirements.lock.

Después: los tesistas envían el registro al asesor y guardan registros/constancia_H3.pdf.
Hasta que exista ese archivo, la evaluación de la prueba interna (4.2) se niega a correr.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from src.comun import RAIZ, cargar_config, ruta, sha256_archivo


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.strip()


def congelar_lock() -> Path:
    lock = ruta("entorno/requirements.lock")
    salida = subprocess.run([sys.executable, "-m", "pip", "freeze", "--all"], capture_output=True, text=True)
    if salida.returncode != 0 or not salida.stdout.strip():
        uv = shutil.which("uv")
        cmd = [uv, "pip", "freeze", "--python", sys.executable] if uv else [
            "python", "-m", "uv", "pip", "freeze", "--python", sys.executable]
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        salida = subprocess.run(cmd, capture_output=True, text=True, env=env, check=True)
    lineas = sorted(l for l in salida.stdout.splitlines() if l.strip())
    lock.write_bytes(("\n".join(lineas) + "\n").encode("utf-8"))
    return lock


def copiar_solo_lectura(origen: Path, destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        os.chmod(destino, stat.S_IWRITE | stat.S_IREAD)
    shutil.copy2(origen, destino)
    os.chmod(destino, stat.S_IREAD)


def crear(cfg_s: dict) -> int:
    if git("status", "--porcelain", "--", "src", "configs", "entorno"):
        print("DETENIDO: hay cambios sin commit en src/, configs/ o entorno/.")
        return 2
    if not ruta("src/datos/conversion_dicom.py").exists():
        print("DETENIDO: la conversión DICOM (paso 5.1) no está terminada.")
        return 2
    sel = json.loads(ruta(cfg_s["salida_seleccion"]).read_text(encoding="utf-8"))
    umb = json.loads(ruta(cfg_s["salida_umbrales"]).read_text(encoding="utf-8"))
    cfg_e, cfg_d = cargar_config("entrenamiento"), cargar_config("datos")
    runs, dir_c = ruta(cfg_e["dir_runs"]), ruta(cfg_s["dir_congelado"])

    modelos = []
    for rol, m in [("principal", sel["principal"])] + [(f"secundario_{s['id_ejecucion'].split('_')[0]}", s)
                                                       for s in sel["secundarios"]]:
        origen = runs / m["id_ejecucion"] / "mejor.pt"
        sha = sha256_archivo(origen)
        if sha != m["sha256_pesos"]:
            print(f"DETENIDO: el SHA de {origen} no coincide con la ficha F.")
            return 1
        destino = dir_c / f"{rol}.pt"
        copiar_solo_lectura(origen, destino)
        modelos.append({"rol": rol, "id_ejecucion": m["id_ejecucion"], "arquitectura": m["id_ejecucion"].rsplit("_", 2)[0],
                        "tasa_aprendizaje": m["tasa_aprendizaje"], "semilla": m["semilla"],
                        "sha256_pesos": sha, "archivo": destino.relative_to(RAIZ).as_posix()})

    lock = congelar_lock()
    ahora = datetime.now().astimezone()
    registro = {
        "fecha": ahora.strftime("%d/%m/%Y"), "hora": ahora.strftime("%H:%M:%S %z"),
        "responsables": cfg_s["responsables"],
        "modelo": modelos[0],
        "umbrales": {"tau": umb["tau"], "tau_youden": umb["tau_youden"],
                     "validacion": {k: v for k, v in umb.items() if k.startswith(("tau_", "n_"))}},
        "modelos_secundarios": modelos[1:],
        "preprocesamiento": {k: cfg_e[k] for k in ("entrada", "normalizacion")} | {
            "escala_de_grises_3_canales": True, "aumento_en_inferencia": False},
        "conversion_dicom": {"parametros": cfg_d["dicom"],
                             "commit": git("log", "-1", "--format=%H", "--", "src/datos/conversion_dicom.py"),
                             "sha256_codigo": sha256_archivo(ruta("src/datos/conversion_dicom.py"))},
        "particion": {"sha256": sha256_archivo(ruta(cfg_d["particion"]["salida"]))},
        "commit_git": git("rev-parse", "HEAD"),
        "requirements_lock": {"archivo": "entorno/requirements.lock", "sha256": sha256_archivo(lock)},
        "seleccion": cfg_s["salida_seleccion"], "registro_umbrales": cfg_s["salida_umbrales"],
        "observaciones": cfg_s.get("observaciones_congelamiento", []),
    }
    ruta(cfg_s["registro_congelamiento"]).write_bytes(
        (json.dumps(registro, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(json.dumps(registro, ensure_ascii=False, indent=1))
    print("\nSiguiente (paso humano H3): enviar registros/registro_congelamiento.json al asesor y guardar "
          "registros/constancia_H3.pdf.")
    return 0


def verificar(cfg_s: dict) -> int:
    reg = json.loads(ruta(cfg_s["registro_congelamiento"]).read_text(encoding="utf-8"))
    errores = []
    for m in [reg["modelo"], *reg["modelos_secundarios"]]:
        p = ruta(m["archivo"])
        if not p.exists() or sha256_archivo(p) != m["sha256_pesos"]:
            errores.append(f"pesos {m['archivo']}")
        elif os.access(p, os.W_OK):
            errores.append(f"{m['archivo']} no está en solo lectura")
    if sha256_archivo(ruta(reg["requirements_lock"]["archivo"])) != reg["requirements_lock"]["sha256"]:
        errores.append("requirements.lock")
    if sha256_archivo(ruta("src/datos/conversion_dicom.py")) != reg["conversion_dicom"]["sha256_codigo"]:
        errores.append("conversion_dicom.py cambió después del congelamiento")
    if sha256_archivo(ruta(cargar_config("datos")["particion"]["salida"])) != reg["particion"]["sha256"]:
        errores.append("particion.csv")
    print("VERIFICACIÓN OK" if not errores else "DIFERENCIAS: " + "; ".join(errores))
    return 0 if not errores else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verificar", action="store_true")
    a = ap.parse_args(argv)
    cfg_s = cargar_config("seleccion")
    return verificar(cfg_s) if a.verificar else crear(cfg_s)


if __name__ == "__main__":
    sys.exit(main())
