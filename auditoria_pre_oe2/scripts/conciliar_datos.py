"""Auditoría pre-OE2, Fase 1: conciliación de TBX11K, partición y duplicados (solo lectura de registros;
no abre imágenes ni predicciones de la prueba interna).
Salidas:
  auditoria_pre_oe2/evidencias/datos_conciliacion.json
  auditoria_pre_oe2/manifiestos/duplicados_manifiesto_por_par.csv
  auditoria_pre_oe2/manifiestos/duplicados_grupos.csv
"""
from __future__ import annotations

import csv
import io
import json
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
AUD = RAIZ / "auditoria_pre_oe2"


def leer(p):
    return list(csv.DictReader(open(RAIZ / p, encoding="utf-8", newline="")))


def escribir(p, filas):
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=list(filas[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(filas)
    (AUD / p).write_bytes(buf.getvalue().encode())


ficha = leer("registros/ficha_auditoria_tbx11k.csv")
part = leer("registros/particion.csv")
cand = leer("registros/duplicados_candidatos.csv")
dup_res = json.loads((RAIZ / "registros/duplicados_resumen.json").read_text(encoding="utf-8"))
part_res = json.loads((RAIZ / "registros/particion_resumen.json").read_text(encoding="utf-8"))
F = {f["id_imagen"]: f for f in ficha}
P = {r["id"]: r["conjunto"] for r in part}
r: dict = {}

# 1. universo y exclusiones
r["n_ficha"] = len(ficha)
r["ids_unicos"] = len(F) == len(ficha)
r["por_particion_oficial_y_categoria"] = {po: dict(Counter(f["categoria_publicada"] for f in ficha if f["particion_oficial"] == po))
                                          for po in sorted({f["particion_oficial"] for f in ficha})}
r["mapeo_clase"] = {c: dict(Counter(f["clase_estudio"] for f in ficha if f["categoria_publicada"] == c))
                    for c in sorted({f["categoria_publicada"] for f in ficha})}
elegibles = [f for f in ficha if f["clase_estudio"] != "excluida"]
r["elegibles_antes_de_duplicados"] = {"n": len(elegibles), "positivas": sum(f["clase_estudio"] == "1" for f in elegibles)}
excl_dup = [f for f in elegibles if f["incluida"] != "true"]
r["excluidas_por_duplicado"] = {"n": len(excl_dup),
                                "por_categoria": dict(Counter(f["categoria_publicada"] for f in excl_dup)),
                                "por_particion_oficial": dict(Counter(f["particion_oficial"] for f in excl_dup)),
                                "coincide_con_resumen": sorted(f["id_imagen"] for f in excl_dup) == sorted(dup_res["imagenes_eliminadas"])}
incl = [f for f in ficha if f["incluida"] == "true"]
r["incluidas"] = {"n": len(incl), "positivas": sum(f["clase_estudio"] == "1" for f in incl)}

# 2. partición
r["particion"] = {
    "filas": len(part), "ids_unicos": len(P) == len(part),
    "todas_las_incluidas_asignadas": all(f["id_imagen"] in P for f in incl),
    "latentes_val_oficial_en_latente_interna": sorted(i for i, c in P.items() if c == "latente_interna") ==
    sorted(f["id_imagen"] for f in ficha if f["categoria_publicada"] == "latente" and f["particion_oficial"] == "validacion"),
    "ninguna_excluida_asignada_salvo_latente_interna": all(F[i]["incluida"] == "true" or c == "latente_interna" for i, c in P.items()),
    "prueba_interna_solo_de_validacion_oficial": all(F[i]["particion_oficial"] == "validacion" for i, c in P.items() if c == "prueba_interna"),
    "desarrollo_solo_de_entrenamiento_oficial": all(F[i]["particion_oficial"] == "entrenamiento" for i, c in P.items()
                                                   if c in ("entrenamiento", "validacion_desarrollo")),
    "ficha_particion_estudio_coincide": all(F[i]["particion_estudio"] == c for i, c in P.items()),
}
tabla = {}
for c in ("entrenamiento", "validacion_desarrollo", "prueba_interna", "latente_interna"):
    ids = [i for i, cc in P.items() if cc == c]
    pos = sum(F[i]["clase_estudio"] == "1" for i in ids)
    tabla[c] = {"n": len(ids), "positivas": pos, "negativas": len(ids) - pos if c != "latente_interna" else 0,
                "proporcion_pos": round(pos / len(ids), 4), "por_categoria": dict(Counter(F[i]["categoria_publicada"] for i in ids))}
r["particion"]["tabla"] = tabla
esperado = {"entrenamiento": (396, 4660, 5056), "validacion_desarrollo": (100, 1165, 1265), "prueba_interna": (164, 1585, 1749)}
r["particion"]["coincide_con_tabla_del_prompt"] = all(
    (tabla[c]["positivas"], tabla[c]["negativas"], tabla[c]["n"]) == v for c, v in esperado.items())
tot = sum(tabla[c]["n"] for c in esperado)
r["particion"]["total_principal"] = {"n": tot, "positivas": sum(tabla[c]["positivas"] for c in esperado)}
r["particion"]["coincide_con_particion_resumen"] = all(part_res["conjuntos"][c]["n"] == tabla[c]["n"] and
                                                       part_res["conjuntos"][c]["positivas"] == tabla[c]["positivas"] for c in tabla)
# estratificación entre entrenamiento y validación de desarrollo
pe, pv = tabla["entrenamiento"]["proporcion_pos"], tabla["validacion_desarrollo"]["proporcion_pos"]
r["particion"]["estratificacion"] = {"prop_entrenamiento": pe, "prop_validacion_desarrollo": pv, "diferencia": round(abs(pe - pv), 4),
                                     "tolerancia": 0.01, "ok": abs(pe - pv) <= 0.01}
r["conciliacion_8400"] = {
    "8400_con_etiqueta": len(ficha),
    "menos_latente_entrenamiento": sum(f["categoria_publicada"] == "latente" and f["particion_oficial"] == "entrenamiento" for f in ficha),
    "menos_latente_validacion(reservadas)": sum(f["categoria_publicada"] == "latente" and f["particion_oficial"] == "validacion" for f in ficha),
    "menos_tb_sin_anotacion": sum(f["categoria_publicada"] == "tb_sin_anotacion" for f in ficha),
    "elegibles": len(elegibles), "menos_duplicados": len(excl_dup), "analisis_principal": len(incl),
}

# 3. duplicados: manifiesto por par con el formato del prompt
filas = []
for c in cand:
    if c["origen_decision"] == "auto_sha256":
        metodo, estado = "SHA-256 idéntico (automático)", "confirmado automáticamente"
    elif c["origen_decision"] == "auto_ssim":
        metodo, estado = "SSIM alineada ≥ 0,99 (automático)", "confirmado automáticamente"
    elif c["origen_decision"] == "tesista_D-H10":
        metodo = "pre-revisión visual asistida + regla de los tesistas D-H10 («dudoso» → «sí»)"
        estado = "confirmado por regla (sin revisión humana individual documentada)"
    elif c["origen_decision"] == "hermes_no":
        metodo, estado = "pre-revisión visual asistida («no»)", "descartado sin validación humana individual documentada"
    else:
        metodo, estado = "regla v1.4: fuera de los 100 pares revisados (SSIM menor)", "descartado por regla, sin revisión visual"
    sa = P.get(c["id_a"], "excluida") if F[c["id_a"]]["incluida"] == "true" else "eliminada/excluida"
    sb = P.get(c["id_b"], "excluida") if F[c["id_b"]]["incluida"] == "true" else "eliminada/excluida"
    filas.append({"id_par": c["id_par"], "id_imagen_a": c["id_a"], "id_imagen_b": c["id_b"],
                  "particion_a": c["particion_a"], "particion_b": c["particion_b"],
                  "particion_estudio_a": sa, "particion_estudio_b": sb,
                  "clase_a": F[c["id_a"]]["clase_estudio"], "clase_b": F[c["id_b"]]["clase_estudio"],
                  "categoria_a": c["categoria_a"], "categoria_b": c["categoria_b"],
                  "distancia_hamming": c["hamming"], "ssim": c["ssim_alineada"], "rango_ssim": c["rango_ssim"],
                  "metodo_confirmacion": metodo, "estado_revision": estado,
                  "decision": "duplicado" if c["confirmado"] == "si" else "no duplicado",
                  "eliminada": c["eliminar_si_confirmado"] if c["confirmado"] == "si" else "",
                  "justificacion": (c["nota_hermes"] or c["origen_decision"])})
escribir("manifiestos/duplicados_manifiesto_por_par.csv", filas)
r["duplicados"] = {
    "pares": len(filas), "por_estado": dict(Counter(f["estado_revision"] for f in filas)),
    "confirmados": sum(f["decision"] == "duplicado" for f in filas),
    "coincide_resumen": sum(f["decision"] == "duplicado" for f in filas) == dup_res["pares_confirmados"],
    "confirmados_por_clase": dict(Counter(f["clase_a"] + "-" + f["clase_b"] for f in filas if f["decision"] == "duplicado")),
    "candidatos_con_al_menos_una_positiva": sum("1" in (f["clase_a"], f["clase_b"]) for f in filas),
    "confirmados_con_positiva": sum("1" in (f["clase_a"], f["clase_b"]) for f in filas if f["decision"] == "duplicado"),
}
# riesgo residual: candidatos NO confirmados cuyas dos imágenes siguen en particiones de estudio distintas
cruzados = [f for f in filas if f["decision"] == "no duplicado" and f["particion_estudio_a"] != f["particion_estudio_b"]
            and "eliminada/excluida" not in (f["particion_estudio_a"], f["particion_estudio_b"])]
r["duplicados"]["riesgo_residual"] = {
    "candidatos_no_confirmados_entre_particiones_de_estudio": len(cruzados),
    "por_par_de_particiones": dict(Counter(tuple(sorted((f["particion_estudio_a"], f["particion_estudio_b"]))).__str__() for f in cruzados)),
    "que_involucran_prueba_interna": sum("prueba_interna" in (f["particion_estudio_a"], f["particion_estudio_b"]) for f in cruzados),
    "por_estado": dict(Counter(f["estado_revision"] for f in cruzados)),
    "hamming_0_a_2": sum(int(f["distancia_hamming"]) <= 2 for f in cruzados),
    "con_positiva": sum("1" in (f["clase_a"], f["clase_b"]) for f in cruzados),
}
# grupos: ninguna imagen incluida comparte grupo con otra incluida en otro conjunto
grupos = defaultdict(list)
for f in ficha:
    if f["grupo_duplicado"]:
        grupos[f["grupo_duplicado"]].append(f)
gfil = []
for g, fs in sorted(grupos.items()):
    inc = [x for x in fs if x["incluida"] == "true"]
    gfil.append({"grupo": g, "n": len(fs), "incluidas": len(inc), "ids": " ".join(x["id_imagen"] for x in fs),
                 "conjuntos_incluidas": " ".join(sorted({P.get(x["id_imagen"], "") for x in inc})),
                 "categorias": " ".join(sorted({x["categoria_publicada"] for x in fs}))})
escribir("manifiestos/duplicados_grupos.csv", gfil)
r["duplicados"]["grupos"] = {"n": len(gfil), "con_mas_de_una_incluida": sum(g["incluidas"] > 1 for g in gfil),
                             "coincide_resumen": len(gfil) == dup_res["grupos_confirmados"]}
(AUD / "evidencias/datos_conciliacion.json").write_bytes((json.dumps(r, ensure_ascii=False, indent=1) + "\n").encode())
print(json.dumps(r, ensure_ascii=False, indent=1))
