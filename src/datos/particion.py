"""Paso 1.5: partición de desarrollo y congelamiento (hito H2).

- El entrenamiento oficial elegible y sin duplicados (ficha E, `incluida = true`) se divide
  80/20, estratificado por `categoria_publicada`, con la semilla 2026: `entrenamiento` y
  `validacion_desarrollo`.
- La validación oficial elegible queda como `prueba_interna`.
- La TB latente de la validación oficial queda como `latente_interna`, para el análisis
  descriptivo del OE2 (paso 4.2).
- Escribe `registros/particion.csv` (`id, conjunto`), su SHA-256 en `registros/hashes.txt`
  y completa `particion_estudio` en la ficha E.

Uso:  python -m src.datos.particion            (crea la partición)
      python -m src.datos.particion --verificar (recalcula y compara el SHA registrado)
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections import Counter
from datetime import datetime

from sklearn.model_selection import train_test_split

from src.comun import cargar_config, ruta, sha256_bytes
from src.datos.auditoria import escribir_ficha, leer_ficha


def particionar(filas: list[dict], cfg_p: dict) -> dict[str, str]:
    """Devuelve {id_imagen: conjunto}. Determinista para la misma ficha y semilla."""
    n = cfg_p["conjuntos"]
    tr = sorted((f for f in filas if f["particion_oficial"] == "entrenamiento"
                 and f["incluida"] == "true"), key=lambda f: f["id_imagen"])
    ids = [f["id_imagen"] for f in tr]
    estratos = [f[cfg_p["estratificar_por"]] for f in tr]
    ids_tr, ids_aj = train_test_split(ids, test_size=cfg_p["fraccion_validacion_desarrollo"],
                                      stratify=estratos, random_state=cfg_p["semilla"])
    asign = {i: n["entrenamiento"] for i in ids_tr}
    asign.update({i: n["ajuste"] for i in ids_aj})
    for f in filas:
        if f["particion_oficial"] != "validacion":
            continue
        if f["incluida"] == "true":
            asign[f["id_imagen"]] = n["prueba"]
        elif f["categoria_publicada"] == "latente":
            asign[f["id_imagen"]] = n["latente"]
    return asign


def a_bytes(asign: dict[str, str]) -> bytes:
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["id", "conjunto"])
    for i in sorted(asign):
        w.writerow([i, asign[i]])
    return buf.getvalue().encode("utf-8")


def resumen(filas: list[dict], asign: dict[str, str]) -> dict:
    por = {f["id_imagen"]: f for f in filas}
    out = {}
    for conj in sorted(set(asign.values())):
        ids = [i for i, c in asign.items() if c == conj]
        pos = sum(por[i]["clase_estudio"] == "1" for i in ids)
        out[conj] = {"n": len(ids), "positivas": pos,
                     "proporcion_positivas": round(pos / len(ids), 4),
                     "por_categoria": dict(sorted(Counter(por[i]["categoria_publicada"] for i in ids).items()))}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verificar", action="store_true")
    args = ap.parse_args(argv)
    cfg = cargar_config("datos")
    cfg_a, cfg_p = cfg["auditoria"], cfg["particion"]
    p_ficha, p_sal, p_hash = ruta(cfg_a["ficha"]), ruta(cfg_p["salida"]), ruta(cfg_p["hashes"])
    filas = leer_ficha(p_ficha)
    if any(f["incluida"] == "true" and f["decision"] == "" and f["grupo_duplicado"] for f in filas):
        print("DETENIDO: la ficha tiene grupos de duplicados sin resolver (paso 1.4).")
        return 2
    asign = particionar(filas, cfg_p)
    contenido = a_bytes(asign)
    sha = sha256_bytes(contenido)

    if args.verificar:
        registrado = dict(l.split("  ")[::-1] for l in p_hash.read_text(encoding="utf-8").split("\n") if l)
        guardado = sha256_bytes(p_sal.read_bytes())
        ok = sha == guardado == registrado.get(cfg_p["salida"].split("/")[-1])
        print(f"SHA recalculado: {sha}\nSHA del archivo: {guardado}\nSHA registrado:  "
              f"{registrado.get(cfg_p['salida'].split('/')[-1])}")
        print("VERIFICACIÓN OK" if ok else "DIFERENCIAS: la partición no coincide con la congelada")
        return 0 if ok else 1

    p_sal.write_bytes(contenido)
    p_hash.write_bytes(f"{sha}  {p_sal.name}\n".encode("utf-8"))
    for f in filas:
        f["particion_estudio"] = asign.get(f["id_imagen"], "")
    escribir_ficha(p_ficha, filas)
    res = {"fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
           "semilla": cfg_p["semilla"], "sha256_particion": sha, "conjuntos": resumen(filas, asign)}
    ruta(cfg_p["resumen"]).write_bytes((json.dumps(res, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
