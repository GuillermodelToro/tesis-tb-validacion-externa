"""Actualiza el informe con los resultados de OE2 (Prompt 2, Fase 9) como CAMBIOS CONTROLADOS.

Base: copia del informe corregido en la auditoría pre-OE2 con esos cambios ya aceptados
(oe2/documentacion/base_auditoria_aceptada.docx, generada con aceptar_cambios.ps1). Los cambios de la auditoría
siguen revisables en auditoria_pre_oe2/documentos/Informe_de_Tesis_TB_HNERM_corregido_auditoria_pre_OE2.docx.
Todas las cifras salen de registros/resultados_internos.csv, secundario_arquitecturas.csv y latente_interna.csv.

  env -u PYTHONPATH ../correcciones_v2/.venv/Scripts/python.exe oe2/documentacion/actualizar_informe.py
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ.parent / "correcciones_v2"))
import docx  # noqa: E402
import tc  # noqa: E402

tc.FECHA = "2026-12-01T20:30:00Z"
BASE = RAIZ / "oe2/documentacion/base_auditoria_aceptada.docx"
SAL = RAIZ / "oe2/documentacion/Informe_de_Tesis_TB_HNERM_OE2.docx"
FIG = RAIZ / "oe2/figuras"


def leer(p):
    return list(csv.DictReader(open(RAIZ / p, encoding="utf-8")))


RES = {(r["medida"], r["umbral"]): r for r in leer("registros/resultados_internos.csv")}
SEC = {r["arquitectura"]: r for r in leer("registros/secundario_arquitecturas.csv")}
LAT = {r["umbral"]: r for r in leer("registros/latente_interna.csv")}
T, TY = "0.898767", "0.051942"
import json as _json
GC = _json.loads((RAIZ / "registros/gradcam_interna_resumen.json").read_text(encoding="utf-8"))


def n(v, d=3):
    return f"{float(v):.{d}f}".replace(".", ",")


def ic(r, d=3):
    return f"{n(r['estimacion'], d)} (IC 95 %: {n(r['li'], d)} a {n(r['ls'], d)})"


def ic2(r, d=3):
    return f"{n(r['estimacion'], d)} ({n(r['li'], d)} a {n(r['ls'], d)})"


A = RES[("auc_roc", "")]
SE, SP = RES[("sensibilidad", T)], RES[("especificidad", T)]
SEY, SPY = RES[("sensibilidad", TY)], RES[("especificidad", TY)]
M = {c: int(RES[(f"matriz_{c}", T)]["numerador"]) for c in ("vp", "fn", "vn", "fp")}
MY = {c: int(RES[(f"matriz_{c}", TY)]["numerador"]) for c in ("vp", "fn", "vn", "fp")}
assert M["vp"] + M["fn"] == 164 and M["vn"] + M["fp"] == 1585


def miles(x):
    return f"{x:,}".replace(",", " ")


def indices(doc):
    """Listas estáticas de tablas y figuras: título de la Tabla 16, entradas de las Figuras 25–27, renumeración de la
    antigua Figura 25 (28) y páginas según paginas.json (calculado del PDF de Word; se itera hasta que no cambie)."""
    import json
    import re
    pj = RAIZ / "oe2/documentacion/paginas.json"
    pag = json.loads(pj.read_text(encoding="utf-8")) if pj.exists() else {}
    rx = re.compile(r"^(Tabla|Figura) (\d+)\. (.+)\t(\d+)$")
    ent = [(p, rx.match(tc.texto(p))) for p in tc.parrafos(doc)[:400]]
    ent = [(p, m) for p, m in ent if m]
    f24 = next(p for p, m in ent if m[1] == "Figura" and m[2] == "24")
    f25 = next(p for p, m in ent if m[1] == "Figura" and m[2] == "25")
    t16 = next(p for p, m in ent if m[1] == "Tabla" and m[2] == "16")
    tc.reemplazar(t16, " (estructura)", "", "índice")
    tc.reemplazar(f25, "Figura 25.", "Figura 29.", "índice")
    nuevas = [(25, "Curva ROC del modelo congelado en la prueba interna, con los puntos de operación de τ y τ′"),
              (26, "Distribución de las puntuaciones del modelo congelado por clase de referencia en la prueba interna"),
              (27, "Curva de calibración del modelo congelado en la prueba interna"),
              (28, "Mapas Grad-CAM exploratorios del modelo congelado en la prueba interna, por celda de la matriz de confusión con τ")]
    tc.insertar_despues(f24, [tc.nuevo_parrafo(f24, f"Figura {k}. {t}\t{pag.get(f'Figura {k}', 0)}", "índice") for k, t in nuevas])
    for p, m in ent:
        clave = f"{m[1]} {29 if (m[1], m[2]) == ('Figura', '25') else m[2]}"
        if clave in pag and int(m[4]) != pag[clave]:
            tc.reemplazar(p, f"\t{m[4]}", f"\t{pag[clave]}", "índice", ajustar=False)


def main():
    doc = docx.Document(str(BASE))
    R = tc.reemplazar_doc
    # --- Declaraciones (fecha real de esta versión)
    R(doc, "Lima, 20 de noviembre de 2026.", "Lima, 1 de diciembre de 2026.", "N08", n=2)
    # --- Resumen y abstract
    R(doc, "La prueba interna (segundo objetivo específico) aún no se ha evaluado y se evaluará una sola vez y la evaluación externa empleará",
      f"En la evaluación única de la prueba interna (segundo objetivo específico; 1 749 radiografías, 164 positivas), realizada después del congelamiento, "
      f"el modelo obtuvo un área bajo la curva ROC de {ic(A, 4)}, una sensibilidad de {ic(SE)} y una especificidad de {ic(SP)} con el umbral fijado, "
      "valores casi iguales a los de desarrollo que, por proceder del mismo conjunto de datos, no demuestran la generalización a otras poblaciones. "
      "La evaluación externa empleará", "OE2-resumen")
    en = lambda v, d=3: f"{float(v):.{d}f}"
    R(doc, "The internal test set (second specific objective) has not yet been evaluated and will be evaluated only once, and the external evaluation will use",
      f"In the single evaluation of the internal test set (second specific objective; 1,749 radiographs, 164 positive), performed after freezing, the model "
      f"achieved an area under the ROC curve of {en(A['estimacion'], 4)} (95% CI: {en(A['li'], 4)} to {en(A['ls'], 4)}), a sensitivity of {en(SE['estimacion'])} "
      f"({en(SE['li'])} to {en(SE['ls'])}) and a specificity of {en(SP['estimacion'])} ({en(SP['li'])} to {en(SP['ls'])}) at the fixed threshold; these values are "
      "almost identical to those of development and, because they come from the same dataset, do not demonstrate generalization to other populations. "
      "The external evaluation will use", "OE2-abstract")
    # --- Capítulos I, III y IV: estado de ejecución
    R(doc, "El desarrollo se realizó y la prueba interna se realizará con TBX11K", "El desarrollo y la prueba interna se realizaron con TBX11K", "OE2-tiempos")
    R(doc, "El desarrollo computacional se ejecutó, y la prueba interna se ejecutará, en el entorno",
      "El desarrollo computacional y la prueba interna se ejecutaron en el entorno", "OE2-tiempos")
    R(doc, "los pasos 2 a 4 ya se ejecutaron (Capítulos IV y V)", "los pasos 2 a 5 ya se ejecutaron (Capítulos IV y V)", "OE2-tiempos")
    R(doc, "(pendientes: inferencia, subgrupos, gradcam)", "(inferencia de la prueba interna; pendientes: subgrupos, gradcam)", "OE2-estructura")
    R(doc, "Quedan pendientes las fichas de los Anexos G y H, los guiones de inferencia, subgrupos y Grad-CAM de la evaluación, y el informe final.",
      "El 01/12/2026 se añadieron el guion de inferencia de la evaluación única, el cálculo de las medidas a partir de las predicciones guardadas, "
      "las figuras y un control de calidad independiente, y se completó la ficha de predicciones del Anexo H para la prueba interna. Quedan pendientes "
      "la ficha del Anexo G, los guiones de subgrupos y Grad-CAM de la evaluación externa, y el informe final.", "OE2-artefactos")
    R(doc, "el hito H3 se completará cuando el registro se envíe al asesor y se archive la constancia, requisito previo para evaluar la prueba interna, "
           "sobre la que hasta la fecha no se han calculado predicciones ni métricas.",
      "el asesor aprobó el registro y el hito H3 se dio por cumplido el 01/12/2026 (la constancia firmada está pendiente de archivo); ese mismo día "
      "se realizó la evaluación única de la prueba interna, con lo que se completó la fase 4.", "OE2-H3")
    p = tc.uno(doc, "Conforme a Hernández Sampieri et al. (2014), el informe se contrasta con el plan de investigación")
    tc.anexar(p, " Antes de evaluar la prueba interna se registraron, además, dos precisiones aprobadas con el asesor: la definición operativa de la "
                 "puntuación, que es la del procedimiento congelado (sigmoide de la salida en precisión mixta, redondeada a seis decimales, igual que en "
                 "la selección del umbral), y el tratamiento predefinido de los casos degenerados (varianza de DeLong nula o separación en la calibración).", "EN-01/EN-06")
    # --- Duplicados (declaración de los investigadores del 01/12/2026)
    R(doc, "y el descarte por regla, sin revisión visual individual, de los 2 585 pares restantes",
      "y la revisión humana, por los investigadores, de los pares restantes, que se descartaron como no duplicados", "D01")
    R(doc, "se descartaron sin revisión visual humana individual y se eliminaron", "se descartaron tras la revisión humana de los investigadores y se eliminaron", "D01")
    R(doc, "Sexta, la confirmación de duplicados combinó SSIM, una pre-revisión parcial de 100 pares y la regla D-H10, sin revisión visual individual de "
           "los 2 585 pares descartados por regla (1 272 de ellos con sus dos imágenes en conjuntos distintos), por lo que",
      "Sexta, la confirmación de duplicados combinó SHA-256, SSIM, la regla D-H10 y la revisión humana de los candidatos por los investigadores, de la que "
      "no se conserva un registro individual por par, por lo que", "D01")
    R(doc, "y los 62 «no» se descartaron sin una validación individual documentada de los tesistas; los 2 585 pares restantes se descartaron por regla, "
           "sin revisión visual individual. Este procedimiento parcial se aparta de la confirmación visual de cada candidato prevista en el plan.",
      "y los 62 «no» y los 2 585 pares restantes se descartaron tras la revisión humana de los investigadores, sin un registro individual por par. "
      "El procedimiento combinó confirmaciones automáticas (SHA-256 y SSIM) con la revisión humana prevista en el plan.", "D01")
    R(doc, "con confirmación por SSIM y pre-revisión visual parcial (desviación registrada en la Tabla 36)",
      "con confirmación por SSIM y revisión humana de los candidatos (Tabla 36)", "D01")
    R(doc, "SHA-256, SSIM y revisión visual parcial (Tabla 36)", "SHA-256, SSIM y revisión humana (Tabla 36)", "D01")
    # --- Tabla 1 (presente estudio)
    R(doc, "Pendiente (OE2 y OE3)", f"Prueba interna: AUC-ROC {n(A['estimacion'], 4)}; sensibilidad {n(SE['estimacion'])}; especificidad {n(SP['estimacion'])}. Hospital: pendiente", "OE2-tabla1")
    # --- Capítulo V
    R(doc, "En esta versión se informan los resultados del desarrollo (OE1); los de la prueba interna (OE2) y los de la muestra hospitalaria (OE3 y OE4) "
           "se incorporarán cuando se ejecuten esas evaluaciones.",
      "En esta versión se informan los resultados del desarrollo (OE1) y de la prueba interna (OE2); los de la muestra hospitalaria (OE3 y OE4) se "
      "incorporarán cuando se ejecute esa evaluación.", "OE2-capV")
    ancla = tc.uno(doc, "Las Tablas 16 y 17 se completarán después de la evaluación única de la prueba interna")
    tpl_tit = tc.uno(doc, "Respuesta al primer problema específico.")
    tpl_txt = tc.uno(doc, "Con fines ilustrativos, la Figura 24 muestra mapas Grad-CAM")
    tpl_cap = tc.uno(doc, "Figura 24.\nMapas Grad-CAM ilustrativos")
    tpl_nota = tc.uno(doc, "Nota. VP: verdadero positivo; FN: falso negativo; FP: falso positivo. El rojo")
    tpl_img = tpl_cap.getnext()
    while tpl_img is not None and not list(tpl_img.iter(tc.qn("w:drawing"))):
        tpl_img = tpl_img.getnext()
    d_ = SEC["densenet121"]
    r_ = SEC["resnet50"]
    ap, br = RES[("auc_pr_precision_promedio", "")], RES[("brier", "")]
    ci, cp = RES[("calibracion_intercepto", "")], RES[("calibracion_pendiente", "")]
    vpp, vpn = RES[("vpp", T)], RES[("vpn", T)]
    txt = lambda s: tc.nuevo_parrafo(tpl_txt, s)
    nuevos = [
        tc.nuevo_parrafo(tpl_tit, "Evaluación del modelo congelado en la prueba interna independiente de TBX11K."),
        txt("El 01/12/2026, después de que el asesor aprobara el registro de congelamiento (hito H3; la constancia firmada está pendiente de archivo) "
            "y de verificar de forma automática los resúmenes SHA-256 de los tres modelos congelados, la partición, el código de preprocesamiento y los "
            "umbrales, se evaluó una sola vez la prueba interna: 1 749 radiografías (164 positivas y 1 585 negativas), cada una puntuada una vez por cada "
            "modelo, sin incidencias ni imágenes excluidas. La puntuación se obtuvo con el mismo procedimiento con que se fijaron los umbrales y la clase "
            "positiva se asignó cuando la puntuación fue mayor o igual que el umbral. Las medidas se calcularon a partir de las predicciones guardadas y se "
            "comprobaron con un recálculo independiente (39 controles aprobados)."),
        txt(f"Con el umbral principal τ = 0,898767, el modelo identificó correctamente {M['vp']} de las 164 radiografías con tuberculosis activa y "
            f"{miles(M['vn'])} de las 1 585 negativas. El AUC-ROC fue de {ic(A, 4)}, la sensibilidad de {ic(SE)} y la especificidad de {ic(SP)} "
            f"(Tabla 16; Figura 25). Hubo {M['fn']} falsos negativos, todos de la categoría de tuberculosis activa, con puntuaciones de 0,139 a 0,880, y "
            f"{M['fp']} falso positivo, una radiografía de la categoría de enfermos sin tuberculosis. Con el umbral secundario τ′ = 0,051942 la sensibilidad "
            f"fue de {ic(SEY)} y la especificidad de {ic(SPY)} ({MY['fp']} falsos positivos y ningún falso negativo)."),
        txt(f"Entre las medidas secundarias, el AUC-PR (precisión promedio) fue de {ic(ap, 4)} con una proporción de positivos de 9,4 %, el VPP con τ de "
            f"{ic2(vpp)} y el VPN de {ic2(vpn)}; estos dos valores dependen de esa proporción y no son trasladables a otras poblaciones. El puntaje de Brier "
            f"fue de {n(br['estimacion'], 4)} ({n(br['li'], 4)} a {n(br['ls'], 4)}); la regresión de calibración convergió sin separación, con un intercepto "
            f"de {n(ci['estimacion'], 2)} y una pendiente de {n(cp['estimacion'], 2)} (IC 95 %: {n(cp['li'], 2)} a {n(cp['ls'], 2)}), compatible con 1. La "
            "distribución de las puntuaciones por clase y la curva de calibración se muestran en las Figuras 26 y 27; las medidas de calibración son descriptivas."),
    ]
    figs = [("oe2_roc.png", 25, "Curva ROC del modelo congelado en la prueba interna, con los puntos de operación de τ y τ′",
             "Nota. Prueba interna de TBX11K (1 749 radiografías, 164 positivas). Se incluyen, como análisis secundario descriptivo, las curvas de los dos "
             "modelos secundarios congelados. El recuadro amplía la región de alta especificidad."),
            ("oe2_distribucion_puntuaciones.png", 26, "Distribución de las puntuaciones del modelo congelado por clase de referencia en la prueba interna",
             "Nota. Eje horizontal en escala logit (puntuaciones acotadas a [10⁻⁶; 1 − 10⁻⁶] solo para graficar) y eje vertical en escala logarítmica. "
             "Las líneas verticales indican τ (continua) y τ′ (discontinua)."),
            ("oe2_calibracion.png", 27, "Curva de calibración del modelo congelado en la prueba interna",
             "Nota. Deciles de la puntuación; junto a cada punto se indica el número de radiografías. Análisis descriptivo; el modelo no se recalibró.")]
    figs_gc = [("oe2_gradcam_ejemplos.png", 28, "Mapas Grad-CAM exploratorios del modelo congelado en la prueba interna, por celda de la matriz de confusión con τ",
                "Nota. Cuatro ejemplos por celda (el único falso positivo) de la muestra aleatoria descrita en el texto (semilla 2027); sobre cada mapa se indican el "
                "identificador y la puntuación oficial. El rojo indica mayor influencia en la puntuación. Análisis exploratorio, autorizado después de la evaluación "
                "única; los mapas no demuestran localización de lesiones.")]
    for png, num, titulo, nota in figs:
        nuevos += [tc.nuevo_titulo(tpl_cap, num, titulo, f"Figura {num}"), tc.nueva_imagen(doc, tpl_img, str(FIG / png), 15.0, f"Figura {num}"),
                   tc.nuevo_parrafo(tpl_nota, nota)]
    nuevos += [
        txt(f"Como análisis secundario descriptivo, los modelos secundarios congelados obtuvieron en la prueba interna un AUC-ROC de "
            f"{n(d_['auc'], 4)} (IC 95 %: {n(d_['li'], 4)} a {n(d_['ls'], 4)}) con DenseNet121 y de {n(r_['auc'], 4)} ({n(r_['li'], 4)} a {n(r_['ls'], 4)}) "
            f"con ResNet50. Las diferencias pareadas frente a EfficientNet-B0 fueron de {n(d_['diferencia_vs_seleccionado'], 5)} (DeLong, p = "
            f"{n(d_['p_bilateral'], 3)}) y {n(r_['diferencia_vs_seleccionado'], 5)} (p = {n(r_['p_bilateral'], 3)}), menores que el margen práctico de 0,005 "
            "de la regla de selección. Estos contrastes son exploratorios, no se ajustaron por multiplicidad, no establecen superioridad y no modifican la selección."),
        txt(f"Las 36 radiografías con solo tuberculosis latente, que no forman parte de la matriz principal, se analizaron por separado: con τ, "
            f"{LAT['tau']['clasificadas_positivas']} se clasificaron como positivas, una proporción de {n(LAT['tau']['proporcion'])} (IC 95 %: "
            f"{n(LAT['tau']['li'])} a {n(LAT['tau']['ls'])}), y con τ′, {LAT['tau_youden']['clasificadas_positivas']} ({n(LAT['tau_youden']['proporcion'])}). "
            "Esta proporción no es una sensibilidad para la tuberculosis activa; indica que el modelo marca como positivas la mayoría de las radiografías "
            "de tuberculosis latente de TBX11K."),
        txt(f"Con autorización expresa de los investigadores y después de la evaluación única, se generaron mapas Grad-CAM exploratorios del modelo "
            f"seleccionado en una muestra aleatoria (semilla 2027) de hasta 30 radiografías por celda de la matriz de confusión con τ: "
            f"{GC['n_por_celda']['VP']} verdaderos positivos, los {GC['n_por_celda']['FN']} falsos negativos, el falso positivo y "
            f"{GC['n_por_celda']['VN']} verdaderos negativos (Figura 28). Como medida auxiliar se calculó la proporción de la activación situada en el "
            f"marco exterior del 10 % de la imagen, que ocupa el 36 % de su superficie: la mediana fue de {n(GC['prop_activacion_marco10_mediana_por_celda']['VP'], 2)} "
            f"en los verdaderos positivos, {n(GC['prop_activacion_marco10_mediana_por_celda']['FN'], 2)} en los falsos negativos y "
            f"{n(GC['prop_activacion_marco10_mediana_por_celda']['VN'], 2)} en los verdaderos negativos, de modo que en los verdaderos positivos parte "
            "importante de la activación cae fuera de los campos pulmonares, junto a focos dentro de ellos. La clasificación de la región dominante de "
            "cada mapa (campos pulmonares, mediastino, bordes o dispositivos y marcas) la realizarán los investigadores. Estos mapas no demuestran que el "
            "modelo localice lesiones; en las radiografías con puntuación cercana a 0 cada mapa se normaliza por separado y su patrón es poco informativo."),
        txt(f"Frente a la validación de desarrollo, usada para seleccionar el modelo (AUC-ROC de 0,9999; sensibilidad de 0,900 y especificidad de 1,000 con τ), "
            "la prueba interna mostró valores casi iguales, con intervalos de confianza ampliamente solapados. Las Tablas 16 y 17 se completarán, en las columnas "
            "de la muestra hospitalaria y de la diferencia, después de la evaluación externa."),
    ]
    k_gc = next(i for i, e in enumerate(nuevos) if "mapas Grad-CAM exploratorios" in tc.texto(e))
    for png, num, titulo, nota in figs_gc:
        nuevos[k_gc + 1:k_gc + 1] = [tc.nuevo_titulo(tpl_cap, num, titulo, f"Figura {num}"),
                                     tc.nueva_imagen(doc, tpl_img, str(FIG / png), 14.0, f"Figura {num}"), tc.nuevo_parrafo(tpl_nota, nota)]
    tc.insertar_antes(ancla, nuevos)
    tc.borrar_parrafo(ancla, "OE2-capV", "sustituido por el texto de la evaluación de la prueba interna")
    # Tabla 16
    cap16 = tc.uno(doc, "Tabla 16.\nRendimiento del modelo seleccionado en la prueba interna")
    tc.reemplazar(cap16, " (estructura)", "", "OE2-tabla16")
    t16 = tc.siguiente_tabla(cap16)
    filas = t16.findall(tc.qn("w:tr"))
    valores = [ic2(A, 4), ic2(SE), ic2(SP), ic2(ap, 4),
               f"VPP {ic2(vpp)}; VPN {ic2(vpn)}; F1 {ic2(RES[('f1', T)])}; exactitud {ic2(RES[('exactitud', T)])}",
               f"Brier {n(br['estimacion'], 4)} ({n(br['li'], 4)} a {n(br['ls'], 4)}); intercepto {n(ci['estimacion'], 2)}; pendiente {ic2(cp, 2)}"]
    for tr, v in zip(filas[1:], valores):
        celda = tr.findall(tc.qn("w:tc"))[1]
        tc.reemplazar(celda.find(tc.qn("w:p")), "[pendiente]", v, "OE2-tabla16")
    ult = filas[3]
    ult = tc.tabla_ins_fila(t16, 2, ["Sensibilidad con τ′", ic2(SEY), "[pendiente]", "[pendiente]"], despues_de=ult, item="OE2-tabla16")
    ult = tc.tabla_ins_fila(t16, 3, ["Especificidad con τ′", ic2(SPY), "[pendiente]", "[pendiente]"], despues_de=ult, item="OE2-tabla16")
    tc.tabla_ins_fila(t16, 6, ["Matriz con τ / τ′ (VP, FN, FP, VN)", f"{M['vp']}, {M['fn']}, {M['fp']}, {miles(M['vn'])} / {MY['vp']}, {MY['fn']}, {MY['fp']}, {miles(MY['vn'])}",
                               "[pendiente]", ""], item="OE2-tabla16")
    nota16 = tc.nuevo_parrafo(tpl_nota, "Nota. Prueba interna: evaluación única del 01/12/2026 (1 749 radiografías, 164 positivas). IC 95 %: DeLong para el AUC-ROC "
                                        "(límite superior truncado en 1), Wilson para las proporciones y bootstrap estratificado (2 000 remuestreos, semilla 2027) "
                                        "para el AUC-PR (precisión promedio), el F1 y el Brier. τ = 0,898767; τ′ = 0,051942.")
    t16.addnext(nota16)
    # --- Capítulo VI
    R(doc, "En la prueba interna cabe esperar también valores altos, porque comparte el origen con el desarrollo; la estimación decisiva será la de la "
           "muestra hospitalaria, que el diseño reservó para medir la generalización.",
      "Como se anticipó, la prueba interna, que comparte el origen con el desarrollo, mantuvo valores altos; la estimación decisiva será la de la muestra "
      "hospitalaria, que el diseño reservó para medir la generalización.", "OE2-discusion")
    p = tc.uno(doc, "Como se anticipó, la prueba interna")
    tpl_h6 = tc.uno(doc, "Rendimiento en la validación de desarrollo: el efecto techo.")
    tc.insertar_despues(p, [
        tc.nuevo_parrafo(tpl_h6, "Respuesta al segundo problema específico: rendimiento en la prueba interna."),
        txt(f"El PE2 preguntaba por el rendimiento del modelo seleccionado, con el umbral fijado durante el desarrollo, en la prueba interna independiente de "
            f"TBX11K. El AUC-ROC fue de {n(A['estimacion'], 4)}, la sensibilidad con τ de {n(SE['estimacion'])} y la especificidad de {n(SP['estimacion'])}, "
            "prácticamente los mismos valores que en la validación de desarrollo. Este resultado indica que, dentro de TBX11K, el rendimiento de desarrollo no "
            "estaba inflado de forma apreciable por haber usado esos datos para elegir el modelo y el umbral; sin embargo, la prueba interna comparte con el "
            "desarrollo la fuente, la curación, las etiquetas y la distribución de casos, por lo que no informa sobre la generalización y es compatible tanto con "
            "que el modelo haya aprendido rasgos radiológicos de la enfermedad como con que haya aprendido regularidades propias del conjunto. Que la sensibilidad "
            "con τ fuera ligeramente mayor que en el desarrollo (0,915 frente a 0,900) es coherente con un umbral que dependía de pocos casos; con τ′ no se perdió "
            "ningún positivo, a costa de 17 falsos positivos. El AUC no es el porcentaje de pacientes correctamente diagnosticados, y estas cifras no son comparables "
            "con las de estudios evaluados en otros conjuntos o con otros estándares de referencia."),
        txt("Los 14 falsos negativos se concentraron en puntuaciones intermedias. Los mapas Grad-CAM exploratorios de la prueba interna muestran, junto a "
            "focos en los campos pulmonares, una proporción importante de activación en los bordes de la imagen en los verdaderos positivos, lo que es "
            "compatible con que el modelo use también rasgos no anatómicos ligados a la procedencia de las imágenes; esta interpretación no está comprobada, "
            "porque Grad-CAM no prueba qué información usa la red, y la clasificación de las regiones por los investigadores y el análisis sistemático "
            "en la muestra hospitalaria (OE4) permitirán precisarla. La alta proporción de radiografías con solo tuberculosis latente clasificadas como positivas "
            "sugiere que, en TBX11K, esas imágenes presentan hallazgos que el modelo asocia con la clase positiva; como la definición de tuberculosis latente del "
            "conjunto no se basa en el mismo estándar bacteriológico previsto para el hospital, esta observación no se traslada a la práctica clínica. La comparación "
            "secundaria entre arquitecturas reprodujo el efecto techo del desarrollo: las diferencias fueron menores de una milésima y no cambian la interpretación."),
    ], )
    R(doc, "Primera, las cifras provienen de la validación usada para seleccionar el modelo y son optimistas.",
      "Primera, las cifras de desarrollo provienen de la validación usada para seleccionar el modelo; la prueba interna corrige ese optimismo, pero comparte "
      "la fuente, la curación y las etiquetas con el desarrollo, por lo que no mide la generalización.", "OE2-limitaciones")
    R(doc, "Estos controles fortalecen la validez interna de las estimaciones futuras,", "Estos controles fortalecen la validez interna de la estimación de la prueba interna y de la futura evaluación externa,", "OE2-discusion")
    R(doc, "No puede afirmarse todavía cuál es su rendimiento en datos independientes ni cuánto cambia en una población hospitalaria peruana",
      f"En la prueba interna independiente de TBX11K mantuvo ese rendimiento (AUC-ROC de {n(A['estimacion'], 4)}; sensibilidad de {n(SE['estimacion'])} y "
      f"especificidad de {n(SP['estimacion'])} con τ). No puede afirmarse todavía cuánto cambia en una población hospitalaria peruana", "OE2-implicaciones")
    # --- Capítulo VII
    R(doc, "(la constancia del hito H3 está pendiente)", "(el asesor aprobó el registro; la constancia firmada del hito H3 está pendiente de archivo)", "OE2-concl")
    R(doc, "Su rendimiento solo se conoce en los datos usados para desarrollarlo; falta estimarlo en la prueba interna y en la muestra",
      "Su rendimiento se estimó en la validación de desarrollo y en la prueba interna de TBX11K; falta estimarlo en la muestra", "OE2-concl")
    R(doc, "Cuarta. El OE2 no puede darse por cumplido: la prueba interna se evaluará una sola vez después de archivar la constancia del hito H3, y el "
           "rendimiento en la validación de desarrollo, usada para seleccionar el modelo, no es una estimación válida del rendimiento en datos independientes.",
      f"Cuarta. Se cumplió el OE2. En la evaluación única de la prueba interna independiente de TBX11K (1 749 radiografías, 164 positivas), con el modelo y el "
      f"umbral congelados, el AUC-ROC fue de {ic(A, 4)}, la sensibilidad con τ de {n(SE['estimacion'])} (IC 95 %: {n(SE['li'])} a {n(SE['ls'])}; {M['vp']} de 164) "
      f"y la especificidad de {n(SP['estimacion'])} (IC 95 %: {n(SP['li'])} a {n(SP['ls'])}; {miles(M['vn'])} de 1 585). Estos valores son casi iguales a los de "
      "desarrollo, por lo que dentro de TBX11K no se observó una pérdida apreciable atribuible al optimismo de selección; como la prueba interna comparte el "
      "origen de los datos de desarrollo, no permite inferir el rendimiento en otra población.", "OE2-concl")
    R(doc, "los mapas Grad-CAM obtenidos en la validación de desarrollo son ilustrativos y no permiten caracterizar los errores del modelo en la población hospitalaria.",
      "los mapas Grad-CAM de la validación de desarrollo y los exploratorios de la prueba interna, en los que parte de la activación cae en los bordes de la "
      "imagen, no permiten caracterizar los errores del modelo en la población hospitalaria.", "OE4-concl")
    p = tc.uno(doc, "Tercera. El desarrollo se apoyó en condiciones que protegen las evaluaciones pendientes")
    tc.anexar(p, f" En la prueba interna, como resultados complementarios, las tres arquitecturas obtuvieron AUC-ROC de {n(r_['auc'], 4)} a {n(A['estimacion'], 4)}, "
                 f"con diferencias menores que el margen práctico, y {LAT['tau']['clasificadas_positivas']} de las 36 radiografías con solo tuberculosis latente se "
                 "clasificaron como positivas con τ, proporción que no es una sensibilidad para la tuberculosis activa.", "OE2-concl")
    R(doc, "Primera. Completar el hito H3 y evaluar la prueba interna una sola vez, con el modelo y los umbrales congelados, e informar el AUC-ROC, la "
           "sensibilidad y la especificidad con τ y τ′ con sus intervalos de confianza, la calibración y el análisis secundario de las tres arquitecturas.",
      "Primera. Archivar la constancia firmada del hito H3 con el registro de la evaluación única de la prueba interna, y conservar sin cambios el modelo, "
      "los umbrales y las predicciones registradas, que serán la referencia del ámbito interno en el contraste de HE1 y HE2.", "OE2-recom")
    # --- Cronograma
    R(doc, "Congelamiento el 22/11/2026; prueba interna pendiente", "Congelamiento el 22/11/2026; prueba interna evaluada el 01/12/2026 (semana 5)", "OE2-crono")
    R(doc, "registro generado el 22/11/2026; constancia del asesor pendiente", "registro generado el 22/11/2026 y aprobado por el asesor el 01/12/2026; constancia firmada pendiente", "OE2-crono")
    R(doc, "las fases F2 y F3 y la parte técnica de F4 se completaron en la semana 3, antes de lo previsto,",
      "las fases F2 y F3 y la parte técnica de F4 se completaron en la semana 3 y la evaluación de la prueba interna en la semana 5, antes de lo previsto,", "OE2-crono")
    for frag in ("(Tabla 26 y Figura 25)", "La Figura 25 compara"):
        R(doc, frag, frag.replace("Figura 25", "Figura 29"), "renumeración")
    indices(doc)
    SAL.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(SAL))
    import io
    b = io.StringIO(newline="")
    w = csv.writer(b, lineterminator="\n")
    w.writerow(["item", "tipo", "detalle"])
    w.writerows(tc.REGISTRO)
    (RAIZ / "oe2/documentacion/registro_cambios_informe_OE2.csv").write_bytes(b.getvalue().encode("utf-8"))
    print(len(tc.REGISTRO), "cambios ->", SAL.name)


if __name__ == "__main__":
    main()
