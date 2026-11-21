"""Paso 1.4 (v1.4): pre-revisión de los casi duplicados antes de la validación de los tesistas.

D-H4 v1.4 + D-H9 (03/11/2026):
1. Para cada par `casi_phash`, alinea B con A (correlación de fase), iguala el brillo y el
   contraste y calcula la SSIM (`ssim_alineada`) en 256 × 256.
2. `ssim_alineada >= ssim_auto_si`: es la misma imagen recodificada → `confirmado = si`
   automático (`origen_decision = auto_ssim`).
3. Los `n_revision` pares siguientes, en orden de SSIM, los revisa Hermes a ojo
   (`registros/sugerencias_hermes.csv`: si/dudoso/no). Los «si» y «dudoso» quedan con
   `confirmado` vacío para que **un tesista los valide**; los «no» quedan en `no`.
4. El resto queda en `no` por regla escrita (`origen_decision = regla_v1.4`).

D-H9: el mismo paciente en dos radiografías distintas también cuenta como duplicado. Su
detección es de mejor esfuerzo, porque TBX11K no publica identificadores de paciente. Ese
límite se documenta en la ficha E.

Uso:  python -m src.datos.revision_duplicados
Después, cuando los tesistas completen `confirmado`:  python -m src.datos.duplicados --aplicar
"""
from __future__ import annotations

import csv
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.ndimage import shift as nd_shift
from scipy.ndimage import uniform_filter

from src.comun import cargar_config, ruta
from src.datos.auditoria import leer_ficha, ruta_imagen
from src.datos.duplicados import CAMPOS_CAND, escribir_csv, leer_csv

CAMPOS_EXTRA = ["ssim_alineada", "rango_ssim", "sugerencia_hermes", "nota_hermes", "origen_decision"]
LADO = 256


def cargar(path) -> np.ndarray:
    from PIL import Image
    with Image.open(path) as im:
        return np.asarray(im.convert("L").resize((LADO, LADO)), dtype=np.float64)


def _norm(a):
    return (a - a.mean()) / (a.std() + 1e-9)


def desplazamiento(a: np.ndarray, b: np.ndarray) -> tuple[int, int]:
    """Desplazamiento entero que alinea b con a (correlación de fase)."""
    f = np.fft.fft2(_norm(a)) * np.conj(np.fft.fft2(_norm(b)))
    r = np.fft.ifft2(f / (np.abs(f) + 1e-9)).real
    dy, dx = np.unravel_index(np.argmax(r), r.shape)
    n = a.shape[0]
    return (int(dy) - n if dy > n // 2 else int(dy)), (int(dx) - n if dx > n // 2 else int(dx))


def ssim(a: np.ndarray, b: np.ndarray, ventana: int = 7, margen: int = 16) -> float:
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    ma, mb = uniform_filter(a, ventana), uniform_filter(b, ventana)
    va = uniform_filter(a * a, ventana) - ma ** 2
    vb = uniform_filter(b * b, ventana) - mb ** 2
    cov = uniform_filter(a * b, ventana) - ma * mb
    s = ((2 * ma * mb + c1) * (2 * cov + c2)) / ((ma ** 2 + mb ** 2 + c1) * (va + vb + c2))
    return float(s[margen:-margen, margen:-margen].mean())


def ssim_alineada(a: np.ndarray, b: np.ndarray) -> float:
    dy, dx = desplazamiento(a, b)
    b2 = nd_shift(b, (dy, dx), order=1, mode="nearest")
    b2 = (b2 - b2.mean()) / (b2.std() + 1e-9) * a.std() + a.mean()
    return ssim(a, b2)


def main() -> int:
    cfg = cargar_config("datos")
    raiz, cfg_a, cfg_d = ruta(cfg["rutas"]["raiz_tbx11k"]), cfg["auditoria"], cfg["duplicados"]
    cfg_r = cfg_d["revision_v1_4"]
    p_cand = ruta(cfg_d["candidatos"])
    cand = leer_csv(p_cand)
    if any(c.get("origen_decision") == "pendiente_tesista" and c.get("confirmado") for c in cand):
        print("DETENIDO: ya hay validaciones de los tesistas; no se sobrescribe.")
        return 2
    por_id = {f["id_imagen"]: f for f in leer_ficha(ruta(cfg_a["ficha"]))}
    sug = {s["id_par"]: s for s in leer_csv(ruta(cfg_r["sugerencias"]))}

    casi = [c for c in cand if c["tipo"] == "casi_phash"]

    def calc(c):
        a = cargar(raiz / ruta_imagen(por_id[c["id_a"]], cfg_a))
        b = cargar(raiz / ruta_imagen(por_id[c["id_b"]], cfg_a))
        return ssim_alineada(a, b)

    with ThreadPoolExecutor(max_workers=8) as ex:
        valores = list(ex.map(calc, casi))
    for c, v in zip(casi, valores):
        c["ssim_alineada"] = f"{v:.5f}"
    casi.sort(key=lambda c: (-float(c["ssim_alineada"]), c["id_par"]))

    n_auto = n_rev = 0
    for k, c in enumerate(casi, start=1):
        c["rango_ssim"] = k
        s = sug.get(c["id_par"])
        if float(c["ssim_alineada"]) >= cfg_r["ssim_auto_si"]:
            c.update(confirmado="si", origen_decision="auto_ssim", sugerencia_hermes="", nota_hermes="")
            n_auto += 1
        elif n_rev < cfg_r["n_revision"]:
            n_rev += 1
            if s is None:
                print(f"DETENIDO: {c['id_par']} (rango {k}) está en la franja de revisión "
                      "pero no tiene sugerencia de Hermes.")
                return 3
            c["sugerencia_hermes"], c["nota_hermes"] = s["sugerencia_hermes"], s["nota"]
            if s["sugerencia_hermes"] == "no":
                c.update(confirmado="no", origen_decision="hermes_no")
            else:
                c.update(confirmado="", origen_decision="pendiente_tesista")
        else:
            c.update(confirmado="no", origen_decision="regla_v1.4", sugerencia_hermes="", nota_hermes="")
    sobrantes = set(sug) - {c["id_par"] for c in casi if c.get("sugerencia_hermes")}
    if sobrantes:
        print(f"DETENIDO: sugerencias fuera de la franja de revisión: {sorted(sobrantes)[:5]}")
        return 3

    exactos = [c for c in cand if c["tipo"] == "exacto_sha256"]
    for c in exactos:
        c.update(ssim_alineada="1.00000", rango_ssim="", sugerencia_hermes="", nota_hermes="",
                 confirmado="si", origen_decision="auto_sha256")
    pendientes = [c for c in casi if c["origen_decision"] == "pendiente_tesista"]
    orden = exactos + casi
    escribir_csv(p_cand, CAMPOS_CAND + CAMPOS_EXTRA, orden)
    print(f"Exactos SHA-256: {len(exactos)} (si) | auto SSIM >= {cfg_r['ssim_auto_si']}: {n_auto} (si)")
    print(f"Revisados por Hermes: {n_rev} → pendientes de validación (si/dudoso): {len(pendientes)}")
    print(f"Resto en «no» por regla v1.4: {len(casi) - n_auto - n_rev}")
    if pendientes:
        print("DETENIDO (D-H4 v1.4): un tesista debe completar `confirmado` (si/no) en las filas con "
              "origen_decision = pendiente_tesista. Luego: python -m src.datos.duplicados --aplicar")
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
