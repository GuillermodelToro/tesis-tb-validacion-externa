"""Pasos 1.2 y 1.3: mapeo de clases y auditoría de TBX11K (Anexo E, Tabla 23).

- `python -m src.datos.auditoria`
  Paso 1.2. Crea `registros/ficha_auditoria_tbx11k.csv` con la categoría publicada, la clase
  del estudio (Tabla 3) y el SHA-256 de cada imagen elegible de las particiones oficiales de
  entrenamiento y validación. Los campos de los pasos siguientes quedan vacíos.
- `python -m src.datos.auditoria --check`
  Paso 1.3. Compara los recuentos con la Tabla 3, verifica que cada imagen decodifique y mida
  512 × 512, completa `ancho, alto, canales` y escribe `registros/auditoria_recuentos.json`.
  Devuelve 0 solo si no hay diferencias, salvo las aprobadas en `configs/datos.yaml`.

Sobre la prueba interna (validación oficial) solo se hace lectura de integridad (regla 2, v1.3):
etiquetas, dimensiones, decodificación y hash. No se calcula ningún estadístico de píxeles.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from src.comun import cargar_config, ruta, sha256_archivo

CAMPOS = ["id_imagen", "particion_oficial", "categoria_publicada", "clase_estudio",
          "particion_estudio", "edad", "sexo", "ancho", "alto", "canales", "sha256",
          "phash", "grupo_duplicado", "decision", "incluida"]


class EstructuraInesperada(RuntimeError):
    """La estructura del conjunto no permite aplicar la regla de categorías: Hermes se detiene."""


# ---------------------------------------------------------------- lectura de categorías
def etiquetas_de_cajas(xml_path: Path) -> set[str]:
    texto = xml_path.read_text(encoding="utf-8")
    return set(re.findall(r"<name>\s*(.*?)\s*</name>", texto))


def categoria_tb(id_img: str, raiz: Path, cfg: dict) -> str:
    xml = raiz / "annotations" / "xml" / f"{id_img}.xml"
    if not xml.is_file():
        raise EstructuraInesperada(f"La imagen tb {id_img} no tiene {xml.relative_to(raiz)}")
    etiquetas = etiquetas_de_cajas(xml)
    act, lat = cfg["etiqueta_caja_activa"], cfg["etiqueta_caja_latente"]
    desconocidas = etiquetas - {act, lat}
    if desconocidas:
        raise EstructuraInesperada(f"{id_img}: etiquetas de caja desconocidas {sorted(desconocidas)}")
    if act in etiquetas and lat in etiquetas:
        return "activa_y_latente"
    if act in etiquetas:
        return "activa"
    if lat in etiquetas:
        return "latente"
    if id_img in cfg["tb_sin_anotacion_aprobadas"]:
        return "tb_sin_anotacion"
    raise EstructuraInesperada(f"La imagen tb {id_img} no tiene cajas y no está aprobada (D-H5)")


def leer_lista(raiz: Path, rel: str) -> list[str]:
    return [l.strip() for l in (raiz / rel).read_text(encoding="utf-8").splitlines() if l.strip()]


def construir_filas(raiz: Path, cfg: dict) -> list[dict]:
    filas = []
    for particion, rel in cfg["particiones_oficiales"].items():
        for entrada in leer_lista(raiz, rel):
            carpeta, archivo = entrada.split("/")
            id_img = Path(archivo).stem
            if carpeta == "tb":
                cat = categoria_tb(id_img, raiz, cfg)
            elif carpeta in cfg["carpeta_a_categoria"]:
                cat = cfg["carpeta_a_categoria"][carpeta]
            else:
                raise EstructuraInesperada(f"Carpeta desconocida en {rel}: {entrada}")
            clase = cfg["mapeo_clase"][cat]
            filas.append({
                "id_imagen": id_img, "particion_oficial": particion, "categoria_publicada": cat,
                "clase_estudio": clase, "particion_estudio": "", "edad": "", "sexo": "",
                "ancho": "", "alto": "", "canales": "", "sha256": "", "phash": "",
                "grupo_duplicado": "", "decision": "", "incluida": str(clase != "excluida").lower(),
                "_ruta": f"imgs/{entrada}",
            })
    ids = Counter(f["id_imagen"] for f in filas)
    repetidos = [k for k, v in ids.items() if v > 1]
    if repetidos:
        raise EstructuraInesperada(f"id_imagen repetidos entre particiones: {repetidos[:5]}")
    return filas


# ---------------------------------------------------------------- E/S de la ficha
def escribir_ficha(path: Path, filas: list[dict]) -> None:
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=CAMPOS, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(filas)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(buf.getvalue().encode("utf-8"))


def leer_ficha(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def ruta_imagen(fila: dict, cfg: dict) -> str:
    inv = {v: k for k, v in cfg["carpeta_a_categoria"].items()}
    carpeta = inv.get(fila["categoria_publicada"], "tb")
    return f"imgs/{carpeta}/{fila['id_imagen']}.png"


# ---------------------------------------------------------------- recuentos
def recuentos(filas: list[dict]) -> dict:
    obs: dict = {}
    for f in filas:
        p = f["particion_oficial"]
        obs.setdefault(p, Counter())[f["categoria_publicada"]] += 1
    return {p: dict(c) for p, c in obs.items()}


def elegibles(filas: list[dict]) -> dict:
    out: dict = {}
    for f in filas:
        if str(f["clase_estudio"]) == "excluida":
            continue
        d = out.setdefault(f["particion_oficial"], {"total": 0, "positivas": 0})
        d["total"] += 1
        d["positivas"] += int(str(f["clase_estudio"]) == "1")
    return out


def comparar(filas: list[dict], cfg: dict) -> tuple[list[dict], list[dict]]:
    """Devuelve (diferencias_no_aprobadas, diferencias_aprobadas)."""
    obs, eleg = recuentos(filas), elegibles(filas)
    aprobadas = {(d["particion"], d["categoria"], d["esperado"], d["observado"]): d["decision"]
                 for d in cfg.get("diferencias_aprobadas", [])}
    no_ap, ap = [], []
    for part, esperados in cfg["recuentos_esperados"].items():
        for cat, esp in esperados.items():
            o = obs.get(part, {}).get(cat, 0)
            if o != esp:
                d = {"particion": part, "categoria": cat, "esperado": esp, "observado": o}
                clave = (part, cat, esp, o)
                (ap if clave in aprobadas else no_ap).append({**d, "decision": aprobadas.get(clave)})
        extra = set(obs.get(part, {})) - set(esperados)
        for cat in extra:
            no_ap.append({"particion": part, "categoria": cat, "esperado": 0,
                          "observado": obs[part][cat], "decision": None})
    for part, esp in cfg["elegibles_esperados"].items():
        o = eleg.get(part, {"total": 0, "positivas": 0})
        if o != esp:
            no_ap.append({"particion": part, "categoria": "ELEGIBLES", "esperado": esp,
                          "observado": o, "decision": None})
    return no_ap, ap


# ---------------------------------------------------------------- integridad de imagen
def integridad(path: Path) -> dict:
    from PIL import Image
    try:
        with Image.open(path) as im:
            im.load()                      # decodifica todo el archivo
            ancho, alto = im.size
            canales = len(im.getbands())
            modo = im.mode
        return {"ancho": ancho, "alto": alto, "canales": canales, "modo": modo, "error": ""}
    except Exception as exc:  # noqa: BLE001
        return {"ancho": "", "alto": "", "canales": "", "modo": "", "error": repr(exc)}


# ---------------------------------------------------------------- pasos
def paso_1_2(raiz: Path, cfg_a: dict) -> int:
    filas = construir_filas(raiz, cfg_a)
    with ThreadPoolExecutor(max_workers=8) as ex:
        hashes = list(ex.map(lambda f: sha256_archivo(raiz / f["_ruta"]), filas))
    for f, h in zip(filas, hashes):
        f["sha256"] = h
    escribir_ficha(ruta(cfg_a["ficha"]), filas)
    notas = ruta(cfg_a["notas"])
    notas.write_text(
        "# Notas de la ficha de auditoría de TBX11K (Anexo E)\n\n"
        f"Generada por `python -m src.datos.auditoria` el {datetime.now().astimezone():%d/%m/%Y %H:%M}.\n\n"
        "- **edad, sexo:** vacíos. TBX11K no publica metadatos demográficos (README del conjunto; "
        "Liu et al., 2024).\n"
        "- **categoria_publicada:** `sana` y `enferma_sin_tb` salen de la carpeta (`health`, `sick`). "
        "En `tb` salen de las cajas de `annotations/xml`: solo `ActiveTuberculosis` → `activa`; solo "
        "`ObsoletePulmonaryTuberculosis` → `latente`; ambas → `activa_y_latente`.\n"
        "- **tb_sin_anotacion (D-H5):** `tb1199` (entrenamiento oficial) está en `tb` sin cajas, "
        "ni en el XML ni en el JSON. Se registra como excluida. Por eso hay 103 latentes "
        "observadas frente a 104 esperadas en la Tabla 3. No cambia los elegibles (6 496 / 496).\n"
        "- **Latente de la validación oficial:** se conserva como subconjunto `latente_interna` "
        "para el análisis descriptivo del OE2 (paso 4.2).\n"
        "- **ancho, alto, canales:** se completan en el paso 1.3. **phash, grupo_duplicado, decision:** "
        "en el paso 1.4. **particion_estudio:** en el paso 1.5. **incluida** es provisional "
        "(clase ≠ excluida) hasta el paso 1.4.\n",
        encoding="utf-8", newline="\n")
    rc = recuentos(filas)
    print(f"Ficha creada: {len(filas)} filas → {cfg_a['ficha']}")
    for part, c in rc.items():
        print(f"  {part}: {dict(sorted(c.items()))}")
    print("  elegibles:", elegibles(filas))
    return 0


def paso_1_3(raiz: Path, cfg_a: dict) -> int:
    p_ficha = ruta(cfg_a["ficha"])
    if not p_ficha.exists():
        print("DETENIDO: no existe la ficha. Ejecuten antes el paso 1.2.")
        return 2
    filas = leer_ficha(p_ficha)
    # 1) recuentos frente a la Tabla 3
    no_ap, ap = comparar(filas, cfg_a)
    # 2) integridad de cada imagen
    rutas = [raiz / ruta_imagen(f, cfg_a) for f in filas]
    with ThreadPoolExecutor(max_workers=8) as ex:
        info = list(ex.map(integridad, rutas))
    ancho_e, alto_e = cfg_a["dimensiones_esperadas"]
    corruptas, fuera_tamano, modos = [], [], Counter()
    for f, i in zip(filas, info):
        f["ancho"], f["alto"], f["canales"] = i["ancho"], i["alto"], i["canales"]
        modos[i["modo"]] += 1
        if i["error"]:
            corruptas.append({"id_imagen": f["id_imagen"], "error": i["error"]})
        elif (i["ancho"], i["alto"]) != (ancho_e, alto_e):
            fuera_tamano.append({"id_imagen": f["id_imagen"], "ancho": i["ancho"], "alto": i["alto"]})
    escribir_ficha(p_ficha, filas)

    ok = not (no_ap or corruptas or fuera_tamano)
    resumen = {
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
        "n_filas": len(filas),
        "recuentos_observados": recuentos(filas),
        "recuentos_esperados_tabla3": cfg_a["recuentos_esperados"],
        "elegibles_observados": elegibles(filas),
        "elegibles_esperados_tabla3": cfg_a["elegibles_esperados"],
        "diferencias_aprobadas": ap,
        "diferencias_no_aprobadas": no_ap,
        "imagenes_corruptas": corruptas,
        "imagenes_fuera_de_512x512": fuera_tamano,
        "modos_de_imagen": dict(modos),
        "resultado": "OK" if ok else "DIFERENCIAS: Hermes se detiene (regla 6)",
    }
    p_rec = ruta(cfg_a["recuentos"])
    p_rec.write_bytes((json.dumps(resumen, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(json.dumps({k: resumen[k] for k in ("recuentos_observados", "elegibles_observados",
                                              "diferencias_aprobadas", "diferencias_no_aprobadas",
                                              "modos_de_imagen", "resultado")},
                     ensure_ascii=False, indent=1))
    print(f"Imágenes corruptas: {len(corruptas)} | fuera de {ancho_e}×{alto_e}: {len(fuera_tamano)}")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="paso 1.3: auditar recuentos e integridad")
    args = ap.parse_args(argv)
    cfg = cargar_config("datos")
    raiz, cfg_a = ruta(cfg["rutas"]["raiz_tbx11k"]), cfg["auditoria"]
    try:
        return paso_1_3(raiz, cfg_a) if args.check else paso_1_2(raiz, cfg_a)
    except EstructuraInesperada as exc:
        print(f"DETENIDO (estructura inesperada): {exc}")
        return 3


if __name__ == "__main__":
    sys.exit(main())
