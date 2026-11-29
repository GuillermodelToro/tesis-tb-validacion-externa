"""Cálculos reproducibles del tamaño de muestra y de la potencia de HE1 (ítems 33 y 34 del checklist).

Uso: python calc_muestra_potencia.py  -> imprime las tablas y guarda calc_muestra_potencia.json
Fórmulas: Buderer (1996) para la precisión; Hanley y McNeil (1982) para la varianza del AUC.
"""
import json
from math import ceil, sqrt
from statistics import NormalDist

Z = NormalDist()
z95b = Z.inv_cdf(0.975)   # 1,96
z95u = Z.inv_cdf(0.95)    # 1,645


def n_buderer(p, d, z=z95b):
    return ceil(z * z * p * (1 - p) / (d * d))


def var_auc(a, n_pos, n_neg):
    q1 = a / (2 - a)
    q2 = 2 * a * a / (1 + a)
    return (a * (1 - a) + (n_pos - 1) * (q1 - a * a) + (n_neg - 1) * (q2 - a * a)) / (n_pos * n_neg)


def potencia(a_int, delta, n_int=(164, 1585), n_ext=(71, 196)):
    a_ext = a_int - delta
    se = sqrt(var_auc(a_int, *n_int) + var_auc(a_ext, *n_ext))
    return Z.cdf(delta / se - z95u)


def delta_minimo(a_int, pot=0.80, **kw):
    lo, hi = 0.001, 0.40
    for _ in range(60):
        m = (lo + hi) / 2
        if potencia(a_int, m, **kw) < pot:
            lo = m
        else:
            hi = m
    return hi


res = {}
npos, nneg = n_buderer(0.90, 0.07), n_buderer(0.50, 0.07)
res["buderer"] = {"positivos": npos, "negativos": nneg}

# Escenarios de reclutamiento con 20 % de excluidos o indeterminados (ítem 33)
esc = []
for prev in (0.10, 0.17, 0.25):
    clasif = max(ceil(npos / prev), ceil(nneg / (1 - prev)))
    esc.append({"prevalencia": prev, "clasificables": clasif, "reclutar_con_20pct_perdidas": ceil(clasif / 0.80)})
res["escenarios_20pct"] = esc

# Potencia de HE1 (ítem 34): prueba interna 164 positivos y 1 585 negativos (1 749 radiografías);
# muestra externa mínima 71 positivos y 196 negativos.
pot = []
for a in (0.90, 0.95, 0.98):
    fila = {"auc_interno_supuesto": a}
    for d in (0.05, 0.08, 0.10):
        fila[f"potencia_delta_{d:.2f}"] = round(potencia(a, d), 3)
    fila["delta_minimo_potencia_080"] = round(delta_minimo(a), 3)
    fila["semiamplitud_ic95_auc_externo"] = round(z95b * sqrt(var_auc(a - 0.08, 71, 196)), 3)
    pot.append(fila)
res["potencia_he1"] = pot
res["supuestos"] = {
    "prueba_interna": "164 positivas y 1 585 negativas (partición congelada)",
    "muestra_externa": "71 positivos y 196 negativos clasificables (mínimo de Buderer)",
    "alfa": "0,05 unilateral (z = 1,645)",
    "varianza": "Hanley y McNeil (1982), muestras independientes, varianzas sumadas",
}
json.dump(res, open("calc_muestra_potencia.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
