"""Paso 1.4: detectar duplicados exactos (SHA-256) y casi duplicados (pHash, Hamming ≤ 5).

Flujo (D-H4):
1. `python -m src.datos.duplicados`
   Calcula el pHash de cada imagen de la ficha E y busca pares dentro de cada partición y entre
   particiones, en todo el conjunto elegible. Escribe `registros/duplicados_candidatos.csv`
   (columna `confirmado` vacía para los casi duplicados; `si` para los exactos) y un mosaico PNG
   por par en `registros/duplicados_mosaicos/`. Se **detiene** (código 4) si hay celdas vacías.
2. Un tesista revisa los mosaicos y completa `confirmado` con `si` o `no`.
3. `python -m src.datos.duplicados --aplicar`
   Verifica que no queden celdas vacías, forma los grupos de duplicados confirmados, aplica la
   regla de resolución y actualiza `phash, grupo_duplicado, decision, incluida` en la ficha E.

Regla de resolución:
- par entrenamiento oficial ↔ validación oficial: se elimina la copia del **entrenamiento**;
- par dentro de una misma partición: se conserva la imagen de menor `id_imagen`.
D-H8 (03/11/2026): la regla «misma partición» también se aplica dentro de la validación oficial,
así que la prueba interna puede quedar con menos de 1 764 imágenes. La diferencia se documenta en la
ficha E. Si `resolver_dentro_de_prueba_interna` es false, un grupo con más de una imagen de la
validación oficial detiene el paso.

Ayuda para la revisión: la columna `correlacion` (Pearson de los píxeles en 128 × 128, escala de
grises) ordena los pares de más a menos parecidos. No decide nada por sí sola.

Sobre la validación oficial solo se hace lectura de integridad (regla 2, v1.3): hash y pHash.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import numpy as np

from src.comun import cargar_config, ruta
from src.datos.auditoria import escribir_ficha, leer_ficha, ruta_imagen

CAMPOS_CAND = ["id_par", "tipo", "hamming", "correlacion", "id_a", "particion_a", "categoria_a",
               "id_b", "particion_b", "categoria_b", "cruza_particiones",
               "eliminar_si_confirmado", "mosaico", "confirmado"]


# ---------------------------------------------------------------- hashes
def phash_imagen(path: Path, hash_size: int = 8) -> str:
    import imagehash
    from PIL import Image
    with Image.open(path) as im:
        return str(imagehash.phash(im.convert("L"), hash_size=hash_size))


def hex_a_uint64(hexes: list[str]) -> np.ndarray:
    return np.array([int(h, 16) for h in hexes], dtype=np.uint64)


def pares_cercanos(h: np.ndarray, hamming_max: int) -> list[tuple[int, int, int]]:
    """Todos los pares (i < j) con distancia de Hamming ≤ hamming_max entre hashes de 64 bits."""
    pares = []
    for i in range(len(h) - 1):
        d = np.bitwise_count(np.bitwise_xor(h[i + 1:], h[i]))
        for k in np.flatnonzero(d <= hamming_max):
            pares.append((i, i + 1 + int(k), int(d[k])))
    return pares


# ---------------------------------------------------------------- regla de resolución
def a_eliminar(a: dict, b: dict) -> str:
    """id_imagen que se elimina si el par (a, b) se confirma."""
    if a["particion_oficial"] != b["particion_oficial"]:
        return a["id_imagen"] if a["particion_oficial"] == "entrenamiento" else b["id_imagen"]
    return max(a["id_imagen"], b["id_imagen"])


def grupos(pares: list[tuple[str, str]]) -> list[set[str]]:
    padre: dict[str, str] = {}

    def raiz(x):
        padre.setdefault(x, x)
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x

    for a, b in pares:
        padre[raiz(a)] = raiz(b)
    comp = defaultdict(set)
    for x in padre:
        comp[raiz(x)].add(x)
    return sorted(comp.values(), key=lambda g: min(g))


def resolver_grupo(miembros: list[dict], dentro_prueba: bool = True) -> tuple[str | None, list[str]]:
    """Devuelve (id que se conserva, ids eliminados).

    Si el grupo tiene imágenes de la validación oficial se conserva la de menor id entre ellas
    (las del entrenamiento se eliminan); si no, la de menor id del grupo.
    """
    val = sorted(m["id_imagen"] for m in miembros if m["particion_oficial"] == "validacion")
    if len(val) > 1 and not dentro_prueba:
        raise RuntimeError(f"Grupo con {len(val)} imágenes de la validación oficial {val}: "
                           "resolverlo alteraría la prueba interna. Hermes se detiene.")
    if val:
        conserva = val[0]
    else:
        conserva = min(m["id_imagen"] for m in miembros)
    return conserva, sorted(m["id_imagen"] for m in miembros if m["id_imagen"] != conserva)


def vector_normalizado(path: Path, lado: int = 128) -> np.ndarray:
    from PIL import Image
    with Image.open(path) as im:
        a = np.asarray(im.convert("L").resize((lado, lado)), dtype=np.float32).ravel()
    return (a - a.mean()) / (a.std() + 1e-6)


# ---------------------------------------------------------------- mosaicos
def mosaico(path_a: Path, path_b: Path, rotulo_a: str, rotulo_b: str, destino: Path) -> None:
    from PIL import Image, ImageChops, ImageDraw
    with Image.open(path_a) as ia, Image.open(path_b) as ib:
        a, b = ia.convert("L").resize((512, 512)), ib.convert("L").resize((512, 512))
    dif = ImageChops.difference(a, b)
    lienzo = Image.new("L", (512 * 3, 540), 255)
    for k, im in enumerate((a, b, dif)):
        lienzo.paste(im, (512 * k, 28))
    d = ImageDraw.Draw(lienzo)
    for k, t in enumerate((rotulo_a, rotulo_b, "|A - B|")):
        d.text((512 * k + 6, 6), t, fill=0)
    destino.parent.mkdir(parents=True, exist_ok=True)
    lienzo.save(destino)


# ---------------------------------------------------------------- E/S
def escribir_csv(path: Path, campos: list[str], filas: list[dict]) -> None:
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=campos, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(filas)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(buf.getvalue().encode("utf-8"))


def leer_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- detección
def detectar(filas: list[dict], raiz: Path, cfg_a: dict, cfg_d: dict) -> list[dict]:
    """Calcula pHash (para todas las filas) y devuelve los pares candidatos del conjunto elegible."""
    tam = cfg_d["hash_tamano"]
    rutas = [raiz / ruta_imagen(f, cfg_a) for f in filas]
    with ThreadPoolExecutor(max_workers=8) as ex:
        ph = list(ex.map(lambda p: phash_imagen(p, tam), rutas))
    for f, h in zip(filas, ph):
        f["phash"] = h

    eleg = [f for f in filas if f["clase_estudio"] != "excluida"]
    por_id = {f["id_imagen"]: f for f in eleg}
    pares: dict[tuple[str, str], dict] = {}

    # exactos por SHA-256
    por_sha = defaultdict(list)
    for f in eleg:
        por_sha[f["sha256"]].append(f["id_imagen"])
    for ids in por_sha.values():
        ids = sorted(ids)
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                pares[(ids[i], ids[j])] = {"tipo": "exacto_sha256", "hamming": 0}

    # casi duplicados por pHash
    h = hex_a_uint64([f["phash"] for f in eleg])
    for i, j, d in pares_cercanos(h, cfg_d["hamming_max"]):
        a, b = sorted((eleg[i]["id_imagen"], eleg[j]["id_imagen"]))
        pares.setdefault((a, b), {"tipo": "casi_phash", "hamming": d})

    ids_par = sorted({i for par in pares for i in par})
    with ThreadPoolExecutor(max_workers=8) as ex:
        vec = dict(zip(ids_par, ex.map(lambda i: vector_normalizado(raiz / ruta_imagen(por_id[i], cfg_a)),
                                         ids_par)))
    candidatos = []
    for n, ((ia, ib), info) in enumerate(sorted(pares.items()), start=1):
        a, b = por_id[ia], por_id[ib]
        r = float(np.dot(vec[ia], vec[ib]) / vec[ia].size)
        candidatos.append({
            "id_par": f"P{n:04d}", "tipo": info["tipo"], "hamming": info["hamming"],
            "correlacion": f"{r:.5f}",
            "id_a": ia, "particion_a": a["particion_oficial"], "categoria_a": a["categoria_publicada"],
            "id_b": ib, "particion_b": b["particion_oficial"], "categoria_b": b["categoria_publicada"],
            "cruza_particiones": str(a["particion_oficial"] != b["particion_oficial"]).lower(),
            "eliminar_si_confirmado": a_eliminar(a, b),
            "mosaico": f"{cfg_d['mosaicos']}/P{n:04d}_{ia}_{ib}.png",
            "confirmado": "si" if info["tipo"] == "exacto_sha256" else "",
        })
    return sorted(candidatos, key=lambda c: (-float(c["correlacion"]), c["id_par"]))


def paso_detectar(raiz: Path, cfg_a: dict, cfg_d: dict) -> int:
    p_ficha, p_cand = ruta(cfg_a["ficha"]), ruta(cfg_d["candidatos"])
    if p_cand.exists():
        previos = leer_csv(p_cand)
        if any(c["confirmado"] for c in previos if c["tipo"] != "exacto_sha256"):
            print(f"DETENIDO: {cfg_d['candidatos']} ya tiene confirmaciones de los tesistas; "
                  "no se sobrescribe. Usen --aplicar.")
            return 2
    filas = leer_ficha(p_ficha)
    cand = detectar(filas, raiz, cfg_a, cfg_d)
    escribir_ficha(p_ficha, filas)           # guarda el pHash de cada imagen
    escribir_csv(p_cand, CAMPOS_CAND, cand)
    por_id = {f["id_imagen"]: f for f in filas}
    for c in cand:
        mosaico(raiz / ruta_imagen(por_id[c["id_a"]], cfg_a), raiz / ruta_imagen(por_id[c["id_b"]], cfg_a),
                f"A {c['id_a']} ({c['particion_a']}, {c['categoria_a']})",
                f"B {c['id_b']} ({c['particion_b']}, {c['categoria_b']})  Hamming={c['hamming']}",
                ruta(c["mosaico"]))
    resumen = {
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
        "n_imagenes_elegibles": sum(f["clase_estudio"] != "excluida" for f in filas),
        "hamming_max": cfg_d["hamming_max"],
        "pares_total": len(cand),
        "pares_exactos": sum(c["tipo"] == "exacto_sha256" for c in cand),
        "pares_casi": sum(c["tipo"] == "casi_phash" for c in cand),
        "pares_entre_particiones": sum(c["cruza_particiones"] == "true" for c in cand),
        "pendientes_de_confirmar": sum(not c["confirmado"] for c in cand),
        "estado": "esperando confirmación de los tesistas (D-H4)",
    }
    ruta(cfg_d["resumen"]).write_bytes((json.dumps(resumen, ensure_ascii=False, indent=2) + "\n").encode())
    print(json.dumps(resumen, ensure_ascii=False, indent=1))
    if resumen["pendientes_de_confirmar"]:
        print(f"DETENIDO (D-H4): revisen los mosaicos en {cfg_d['mosaicos']}/ y completen la columna "
              f"`confirmado` (si/no) de {cfg_d['candidatos']}. Luego: python -m src.datos.duplicados --aplicar")
        return 4
    return 0


def paso_aplicar(cfg_a: dict, cfg_d: dict) -> int:
    p_ficha, p_cand = ruta(cfg_a["ficha"]), ruta(cfg_d["candidatos"])
    cand = leer_csv(p_cand)
    vacios = [c["id_par"] for c in cand if c["confirmado"].strip().lower() not in ("si", "no")]
    if vacios:
        print(f"DETENIDO (D-H4): {len(vacios)} pares sin `si`/`no` en `confirmado` (p. ej. {vacios[:5]}).")
        return 4
    filas = leer_ficha(p_ficha)
    por_id = {f["id_imagen"]: f for f in filas}
    confirmados = [(c["id_a"], c["id_b"]) for c in cand if c["confirmado"].strip().lower() == "si"]
    eliminados_total = []
    for f in filas:
        f["grupo_duplicado"], f["decision"] = "", ""
        f["incluida"] = str(f["clase_estudio"] != "excluida").lower()
    for k, g in enumerate(grupos(confirmados), start=1):
        conserva, eliminados = resolver_grupo([por_id[i] for i in g],
                                              cfg_d.get("resolver_dentro_de_prueba_interna", False))
        for i in g:
            por_id[i]["grupo_duplicado"] = f"G{k:04d}"
        por_id[conserva]["decision"] = "conservada"
        for i in eliminados:
            por_id[i]["decision"] = f"eliminada_duplicado_de_{conserva}"
            por_id[i]["incluida"] = "false"
        eliminados_total += eliminados
    escribir_ficha(p_ficha, filas)
    resumen = json.loads(ruta(cfg_d["resumen"]).read_text(encoding="utf-8"))
    resumen.update({
        "fecha_aplicacion": datetime.now().astimezone().isoformat(timespec="seconds"),
        "pares_confirmados": len(confirmados),
        "pares_descartados": len(cand) - len(confirmados),
        "grupos_confirmados": len(grupos(confirmados)),
        "imagenes_eliminadas": sorted(eliminados_total),
        "eliminadas_por_particion": {
            p: sum(por_id[i]["particion_oficial"] == p for i in eliminados_total)
            for p in ("entrenamiento", "validacion")},
        "estado": "aplicado",
    })
    ruta(cfg_d["resumen"]).write_bytes((json.dumps(resumen, ensure_ascii=False, indent=2) + "\n").encode())
    print(json.dumps({k: resumen[k] for k in ("pares_confirmados", "pares_descartados",
                                              "grupos_confirmados", "eliminadas_por_particion")},
                     ensure_ascii=False, indent=1))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aplicar", action="store_true", help="aplicar los pares confirmados a la ficha E")
    args = ap.parse_args(argv)
    cfg = cargar_config("datos")
    raiz, cfg_a, cfg_d = ruta(cfg["rutas"]["raiz_tbx11k"]), cfg["auditoria"], cfg["duplicados"]
    try:
        return paso_aplicar(cfg_a, cfg_d) if args.aplicar else paso_detectar(raiz, cfg_a, cfg_d)
    except RuntimeError as exc:
        print(f"DETENIDO: {exc}")
        return 3


if __name__ == "__main__":
    sys.exit(main())
