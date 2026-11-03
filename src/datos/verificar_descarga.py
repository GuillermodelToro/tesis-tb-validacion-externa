"""Paso 1.1: verificar la descarga de TBX11K y fijar su integridad.

D-H7 (plan v1.3): como no se conserva el .zip oficial, la integridad se fija con un
manifiesto (ruta relativa, bytes, SHA-256) de **todos** los archivos extraídos y un
SHA-256 global del manifiesto.

- La primera corrida crea `registros/manifiesto_tbx11k.csv` y `registros/descarga_tbx11k.json`.
- Las siguientes recalculan los hashes y fallan (código 1) si algo cambió.

Este paso solo lee bytes y listas: no decodifica imágenes ni calcula nada sobre los píxeles.

Uso:  python -m src.datos.verificar_descarga [--regenerar]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from src.comun import cargar_config, ruta, sha256_archivo, sha256_bytes

CAMPOS = ["ruta", "bytes", "sha256"]


def construir_manifiesto(raiz: Path) -> list[dict]:
    archivos = sorted(p for p in raiz.rglob("*") if p.is_file())
    with ThreadPoolExecutor(max_workers=8) as ex:
        hashes = list(ex.map(sha256_archivo, archivos))
    return [
        {"ruta": p.relative_to(raiz).as_posix(), "bytes": p.stat().st_size, "sha256": h}
        for p, h in zip(archivos, hashes)
    ]


def manifiesto_a_bytes(filas: list[dict]) -> bytes:
    """Serialización canónica (LF, UTF-8, orden por ruta) para que el SHA global sea estable."""
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=CAMPOS, lineterminator="\n")
    w.writeheader()
    for f in sorted(filas, key=lambda r: r["ruta"]):
        w.writerow(f)
    return buf.getvalue().encode("utf-8")


def verificar_estructura(raiz: Path, cfg: dict) -> list[str]:
    errores = [f"falta {rel}" for rel in cfg["estructura_requerida"] if not (raiz / rel).exists()]
    for nombre, rel in cfg["listas_oficiales"].items():
        lista = raiz / rel
        if not lista.exists():
            continue
        lineas = [l.strip() for l in lista.read_text(encoding="utf-8").splitlines() if l.strip()]
        esperado = cfg["lineas_esperadas"][nombre]
        if len(lineas) != esperado:
            errores.append(f"{rel}: {len(lineas)} líneas (esperadas {esperado})")
        faltan = [l for l in lineas if not (raiz / "imgs" / l).is_file()]
        if faltan:
            errores.append(f"{rel}: {len(faltan)} imágenes listadas no existen (p. ej. {faltan[:3]})")
    return errores


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--regenerar", action="store_true",
                    help="reescribe el manifiesto (solo si los tesistas lo autorizan)")
    args = ap.parse_args(argv)

    cfg = cargar_config("datos")
    raiz = ruta(cfg["rutas"]["raiz_tbx11k"])
    cfg_d = cfg["descarga"]
    p_man, p_reg = ruta(cfg_d["manifiesto"]), ruta(cfg_d["registro"])

    if not raiz.is_dir():
        print(f"DETENIDO: no existe {raiz}. Copien el conjunto a data/raw/TBX11K (D-H1).")
        return 2

    errores = verificar_estructura(raiz, cfg_d)
    if errores:
        print("DETENIDO: la estructura no coincide con la esperada:")
        for e in errores:
            print("  -", e)
        return 1

    print(f"Calculando SHA-256 de los archivos en {raiz} ...")
    filas = construir_manifiesto(raiz)
    contenido = manifiesto_a_bytes(filas)
    sha_global = sha256_bytes(contenido)
    total_bytes = sum(f["bytes"] for f in filas)

    if p_man.exists() and p_reg.exists() and not args.regenerar:
        reg = json.loads(p_reg.read_text(encoding="utf-8"))
        guardado = {r["ruta"]: r for r in csv.DictReader(open(p_man, encoding="utf-8", newline=""))}
        actual = {r["ruta"]: r for r in filas}
        cambiados = [k for k in actual if k in guardado and guardado[k]["sha256"] != actual[k]["sha256"]]
        nuevos = sorted(set(actual) - set(guardado))
        faltantes = sorted(set(guardado) - set(actual))
        ok = sha_global == reg["sha256_manifiesto"] and not (cambiados or nuevos or faltantes)
        print(f"Archivos: {len(filas)} | SHA-256 del manifiesto: {sha_global}")
        print(f"Registrado:                                {reg['sha256_manifiesto']}")
        if not ok:
            print(f"DIFERENCIAS: cambiados={len(cambiados)} nuevos={len(nuevos)} faltantes={len(faltantes)}")
            for etiqueta, lista in (("cambiado", cambiados), ("nuevo", nuevos), ("faltante", faltantes)):
                for k in lista[:10]:
                    print(f"  {etiqueta}: {k}")
            return 1
        print("VERIFICACIÓN OK: el conjunto coincide con el manifiesto registrado.")
        return 0

    p_man.parent.mkdir(parents=True, exist_ok=True)
    p_man.write_bytes(contenido)
    origen = Path(cfg_d["origen_extraccion"])
    mtime_origen = (datetime.fromtimestamp(origen.stat().st_mtime).astimezone().isoformat()
                    if origen.exists() else None)
    registro = {
        "conjunto": "TBX11K",
        "url_oficial": cfg_d["url_oficial"],
        "zip_conservado": False,
        "sha256_zip": None,
        "nota_integridad": "D-H7: el .zip no se conservó; la integridad se fija con el manifiesto "
                           "SHA-256 por archivo y el SHA-256 global del manifiesto serializado "
                           "(CSV UTF-8, LF, orden por ruta).",
        "descargado_por": "tesistas (D-H1)",
        "fecha_descarga_extraccion": mtime_origen,
        "fuente_fecha": "fecha de modificación de la carpeta extraída original (sistema de archivos)",
        "origen_copia": str(origen),
        "copiado_a": cfg["rutas"]["raiz_tbx11k"],
        "fecha_registro": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "n_archivos": len(filas),
        "bytes_totales": total_bytes,
        "manifiesto": cfg_d["manifiesto"],
        "sha256_manifiesto": sha_global,
    }
    p_reg.write_text(json.dumps(registro, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Manifiesto creado: {len(filas)} archivos, {total_bytes} bytes")
    print(f"SHA-256 del manifiesto: {sha_global}")
    print(f"Registro: {p_reg}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
