"""Muestra fija de imágenes para demostrar el prototipo (paso 5.2). No es una evaluación.

  python -m src.prototipo.muestras            # crea data/demo/ y data/demo/manifiesto.csv

Por cada fuente toma `n_por_clase` imágenes con TB y otras tantas sin TB, al azar con semilla fija:
- TBX11K: solo de la **validación de desarrollo** (nunca de la prueba interna antes del paso 4.2);
- Shenzhen, Montgomery y DA/DB: de `imgs/extra/` del paquete TBX11K. El modelo no las vio nunca
  (el entrenamiento usa solo las listas oficiales TBX11K_train/val).

Las imágenes se copian a data/demo/ (fuera de Git). Los nombres llevan la fuente y la etiqueta.
Las predicciones sobre esta muestra son ilustrativas: no se informan como rendimiento.
"""
from __future__ import annotations

import csv
import io
import random
import shutil
import sys
from pathlib import Path

from src.comun import cargar_config, ruta
from src.datos.preprocesamiento import cargar_muestras

FUENTES_EXTRA = {
    # nombre: (subcarpeta, patrón TB, patrón sin TB, cita)
    "shenzhen": ("mc+shenzhen/val", "CHNCXR_*_1.*", "CHNCXR_*_0.*", "Jaeger et al. (2014)"),
    "montgomery": ("mc+shenzhen/val", "MCUCXR_*_1.*", "MCUCXR_*_0.*", "Jaeger et al. (2014)"),
    "da_db": ("da+db/val", "p*", "n*", "Chauhan et al. (2014)"),
}


def crear_muestra(n_por_clase: int = 2, semilla: int = 2026) -> list[dict]:
    rng = random.Random(semilla)
    raiz = ruta(cargar_config("datos")["rutas"]["raiz_tbx11k"]) / "imgs"
    destino = ruta("data/demo")
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    filas = []

    va = cargar_muestras("validacion_desarrollo")
    for y, etiqueta in ((1, "TB"), (0, "sinTB")):
        for m in rng.sample(sorted([x for x in va if x.y == y], key=lambda x: x.id), n_por_clase):
            filas.append({"fuente": "tbx11k_validacion_desarrollo", "etiqueta": etiqueta, "origen": m.ruta,
                          "visto_por_el_modelo": "sí (selección; no entrenamiento)", "cita": "Liu et al. (2024)"})
    for fuente, (sub, pat_tb, pat_no, cita) in FUENTES_EXTRA.items():
        for patron, etiqueta in ((pat_tb, "TB"), (pat_no, "sinTB")):
            cands = sorted((raiz / "extra" / sub).glob(patron))
            if len(cands) < n_por_clase:
                raise RuntimeError(f"{fuente}: solo {len(cands)} imágenes «{etiqueta}»")
            for p in rng.sample(cands, n_por_clase):
                filas.append({"fuente": fuente, "etiqueta": etiqueta, "origen": p, "visto_por_el_modelo": "no",
                              "cita": cita})
    for k, f in enumerate(filas, start=1):
        nombre = f"{k:02d}_{f['fuente'].split('_')[0]}_{f['etiqueta']}_{Path(f['origen']).stem}{Path(f['origen']).suffix}"
        shutil.copy2(f["origen"], destino / nombre)
        f["archivo"] = nombre
        f["origen"] = Path(f["origen"]).relative_to(raiz.parent).as_posix()
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=["archivo", "fuente", "etiqueta", "visto_por_el_modelo", "origen", "cita"],
                       lineterminator="\n")
    w.writeheader()
    w.writerows(filas)
    (destino / "manifiesto.csv").write_bytes(buf.getvalue().encode("utf-8"))
    return filas


def archivos_demo() -> list[Path]:
    d = ruta("data/demo")
    return sorted(p for p in d.glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg")) if d.exists() else []


if __name__ == "__main__":
    for f in crear_muestra():
        print(f"{f['archivo']:<45} {f['fuente']:<30} {f['etiqueta']}")
    sys.exit(0)
