"""Auditoría pre-OE2, Fase 8: genera las COPIAS corregidas del plan y del informe con control de cambios
(w:ins/w:del, autor «Hermes (asistente IA)»). Los originales de los tesistas no se modifican.

Fuentes de las correcciones: evidencias/hallazgos_{informe_A,informe_B,informe_C,plan}.json (auditoría
documental), revisadas por el auditor principal. Solo se aplican las entradas con `texto_corregido` y
`requiere_aprobacion = false`, salvo las exclusiones y ajustes de AJUSTES/OMITIR. Además se restituyen,
como inserciones, las notas «Nota. …» de tablas y figuras que los tesistas eliminaron (NUEVO-02/NUEVO-08),
tomadas de la versión v2 del informe; en el plan solo las notas de atribución de fuente sin contenido
de ejecución.

Uso: env -u PYTHONPATH ../correcciones_v2/.venv/Scripts/python.exe auditoria_pre_oe2/scripts/aplicar_correcciones.py
Salidas: auditoria_pre_oe2/documentos/{Plan,Informe}_..._corregido_auditoria_pre_OE2.docx y
         auditoria_pre_oe2/evidencias/registro_cambios_docx.csv
"""
from __future__ import annotations

import copy
import csv
import io
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ.parent / "correcciones_v2"))
import docx  # noqa: E402
import tc  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402

tc.FECHA = "2026-12-01T12:00:00Z"
AUD = RAIZ / "auditoria_pre_oe2"
EVI = AUD / "evidencias"
ORIG = {"informe": AUD / "00_respaldos/INFORME DE TRABAJO HNERMSSS.docx",
        "plan": AUD / "00_respaldos/PLAN DE TRABAJO HNERMSSS.docx"}
SALIDA = {"informe": AUD / "documentos/Informe_de_Tesis_TB_HNERM_corregido_auditoria_pre_OE2.docx",
          "plan": AUD / "documentos/Plan_de_Trabajo_TB_HNERM_corregido_auditoria_pre_OE2.docx"}

# (archivo, índice) -> texto corregido sustituto (revisión del auditor principal)
AJUSTES = {
    ("hallazgos_informe_A.json", 19): ("El desarrollo con TBX11K, que no involucra información de personas identificables, "
                                       "avanzó antes de iniciar el trámite de las autorizaciones, como lo permitía el plan; "
                                       "la fase hospitalaria se ejecutará únicamente después de obtener"),
    ("hallazgos_informe_B.json", 16): ("Sexta, la confirmación de duplicados combinó SSIM, una pre-revisión parcial de 100 pares "
                                       "y la regla D-H10, sin revisión visual individual de los 2 585 pares descartados por regla "
                                       "(1 272 de ellos con sus dos imágenes en conjuntos distintos), por lo que el hito H2 acredita "
                                       "la ausencia de duplicados confirmados bajo ese procedimiento, no su ausencia absoluta. "
                                       "A ellas se suman las limitaciones de la fase hospitalaria"),
}
OMITIR = {("hallazgos_informe_B.json", 68), ("hallazgos_informe_A.json", 61)}   # A#61 duplica C#33
# Entradas marcadas «requiere aprobación» por los auditores documentales que el auditor principal aplica
# como SUGERENCIA en el informe porque corrigen el registro de la ejecución real (no cambian el protocolo):
APLICAR_PESE_A_APROBACION = {("hallazgos_informe_B.json", k) for k in (11, 12, 28, 29, 30, 31, 39, 66)} | \
                            {("hallazgos_informe_C.json", k) for k in (24, 26, 32, 33, 54, 55)}
AJUSTES[("hallazgos_informe_B.json", 31)] = (
    "difieren de las registradas en la validación, calculadas con precisión mixta (FP16), hasta en 0,031 "
    "en la validación de desarrollo (0,3480 frente a 0,3397 en la negativa de mayor puntuación), por el distinto "
    "modo de cálculo numérico, lo que excede el criterio del plan (< 10⁻⁴) para la coherencia entre el prototipo y el "
    "módulo de evaluación; el prototipo no se usa para obtener resultados")
AJUSTES[("hallazgos_informe_C.json", 33)] = (
    "excluyendo las 16 radiografías de Shenzhen y Montgomery que se usaron como ejemplos de los prototipos "
    "demostrativos (12 en la versión web y 4 adicionales en el prototipo local; identificadores registrados en el repositorio)")   # M10: la caracterización ya se hizo en la auditoría; no se declara pendiente

REG = []


def T(e):
    return "".join(t.text or "" for t in e.iter(qn("w:t")))


def localizar(doc, ubic, viejo):
    body = list(doc.element.body)
    m = re.match(r"(?:informe|plan)#(\d+)", ubic or "")
    cand = []
    if m and int(m.group(1)) < len(body):
        e = body[int(m.group(1))]
        ps = [e] if e.tag == qn("w:p") else list(e.iter(qn("w:p")))
        cand = [p for p in ps if viejo in tc.texto(p)]
    if len(cand) != 1:
        cand = [p for p in tc.parrafos(doc) if viejo in tc.texto(p)]
    return cand[0] if len(cand) == 1 else None


def aplicar_hallazgos(doc, tipo):
    archivos = ["hallazgos_plan.json"] if tipo == "plan" else ["hallazgos_informe_A.json", "hallazgos_informe_B.json", "hallazgos_informe_C.json"]
    for f in archivos:
        for k, h in enumerate(json.loads((EVI / f).read_text(encoding="utf-8"))):
            if not h.get("texto_corregido") or (f, k) in OMITIR or (h.get("requiere_aprobacion") and (f, k) not in APLICAR_PESE_A_APROBACION):
                continue
            nuevo = AJUSTES.get((f, k), h["texto_corregido"])
            p = localizar(doc, h["ubicacion"], h["texto_actual"])
            if p is None:
                REG.append({"doc": tipo, "id": h["id"], "fuente": f"{f}#{k}", "ubicacion": h["ubicacion"], "accion": "NO APLICADO (no localizado de forma única)",
                            "antes": h["texto_actual"][:200], "despues": nuevo[:200]})
                continue
            try:
                tc.reemplazar(p, h["texto_actual"], nuevo, h["id"])
                estado = "aplicado (control de cambios)"
            except AssertionError as ex:
                estado = f"NO APLICADO ({ex})"[:200]
            REG.append({"doc": tipo, "id": h["id"], "fuente": f"{f}#{k}", "ubicacion": h["ubicacion"], "accion": estado,
                        "antes": h["texto_actual"][:200], "despues": nuevo[:200]})


# ------------------------------------------------------------------ notas de tablas y figuras
RX = re.compile(r"^(Tabla|Figura)\s*\d+\s*\.?\s*(.+)$")


def notas_fuente(path):
    d = docx.Document(path)
    b = list(d.element.body)
    out = {}
    for i, e in enumerate(b):
        if e.tag != qn("w:p"):
            continue
        m = RX.match(T(e).strip())
        if not m:
            continue
        for j in range(i + 1, min(i + 5, len(b))):
            t = T(b[j]).strip()
            if t.startswith("Nota."):
                out.setdefault((m.group(1), m.group(2).strip()), b[j])
                break
            if RX.match(t):
                break
    return out


def restituir_notas(doc, tipo):
    fuentes = [RAIZ.parent / "correcciones_v2/render/aceptado.docx"]
    if tipo == "plan":
        fuentes.insert(0, RAIZ.parent / "plan_act03/Plan_TB_HNERM_base.docx")
    mapa = {}
    for f in fuentes:
        for k, v in notas_fuente(f).items():
            mapa.setdefault(k, v)
    body = list(doc.element.body)
    textos = [T(x).strip() for x in body]
    i_lf = textos.index("LISTA DE FIGURAS")
    inicio = next(k for k in range(i_lf, len(body)) if textos[k] in ("INTRODUCCIÓN", "PLAN DE TRABAJO DE INVESTIGACIÓN"))
    modelo_rpr = next(r for x in body[inicio:] if x.tag == qn("w:p") and len(T(x)) > 300
                      for r in tc._runs_vivos(x) if len(tc._texto_run(r)) > 50)
    for i, e in enumerate(body):
        if e.tag != qn("w:p") or i < inicio:          # las listas de tablas y figuras no cuentan
            continue
        m = RX.match(T(e).strip())
        if not m:
            continue
        clave = (m.group(1), m.group(2).strip())
        if clave not in mapa:
            continue
        nota_src = mapa[clave]
        texto_nota = T(nota_src).strip()
        if tipo == "plan" and (not re.match(r"Nota\. (Elaboración propia|Tomad[oa] de|Adaptad[oa] de)", texto_nota)
                               or re.search(r"ejecut|27 ejecuc|commit|se usó|no se usó|registrad|registros|29/11|22/11", texto_nota)):
            REG.append({"doc": tipo, "id": "NUEVO-02", "fuente": "nota", "ubicacion": f"{tipo}#{i}", "accion": "no restituida (contenido de ejecución o no es atribución de fuente; ver 10_Cambios_documentales.md)",
                        "antes": "", "despues": texto_nota[:200]})
            continue
        # objeto: la tabla o el párrafo con imagen siguiente al título
        j, obj = i, None
        while j < len(body) and j <= i + 3:
            x = body[j]
            if x.tag == qn("w:tbl") or (x.tag == qn("w:p") and x.find(".//" + qn("w:drawing")) is not None):
                obj = x
                break
            if j > i and x.tag == qn("w:p") and T(x).strip():
                break
            j += 1
        if obj is None:
            continue
        sig = obj.getnext()
        if sig is not None and T(sig).strip().startswith("Nota."):
            continue                       # ya tiene nota
        # párrafo de nota: formato del primer párrafo de texto normal posterior (cuerpo) y cursiva en «Nota.»
        # formato: pPr del título (alineado a la izquierda, sin sangría) y rPr del cuerpo sin negrita
        plantilla = copy.deepcopy(e)
        cuerpo = texto_nota[len("Nota."):].strip()
        nuevo = tc.nuevo_parrafo(plantilla, f"*Nota.* {cuerpo}", item="NUEVO-02", rpr_run=modelo_rpr, b=False, i=False)
        ppr = nuevo.find(qn("w:pPr"))
        if ppr is not None:
            for x in ppr.findall(qn("w:ind")) + ppr.findall(qn("w:numPr")) + ppr.findall(qn("w:keepNext")) + ppr.findall(qn("w:outlineLvl")):
                ppr.remove(x)
            jc = ppr.find(qn("w:jc"))
            if jc is not None:
                jc.set(qn("w:val"), "both")
        obj.addnext(nuevo)
        # si el párrafo de la figura cierra una sección (salto de sección), la nota debe quedar dentro de
        # esa sección: el sectPr pasa al párrafo de la nota (cambio de maquetación, no de contenido)
        sp = obj.find(qn("w:pPr") + "/" + qn("w:sectPr")) if obj.tag == qn("w:p") else None
        if sp is not None and ppr is not None:
            for x in ppr.findall(qn("w:sectPr")):
                ppr.remove(x)
            obj.find(qn("w:pPr")).remove(sp)
            ppr.append(sp)
        REG.append({"doc": tipo, "id": "NUEVO-02", "fuente": "nota restituida desde v2", "ubicacion": f"{tipo}#{i}",
                    "accion": "insertado (control de cambios)", "antes": "", "despues": texto_nota[:200]})


for tipo in ("informe", "plan"):
    tc.REGISTRO.clear()
    d = docx.Document(ORIG[tipo])
    aplicar_hallazgos(d, tipo)
    restituir_notas(d, tipo)
    d.core_properties.comments = ("Copia corregida en la auditoría pre-OE2 (01/12/2026), con control de cambios. "
                                  "Original preservado en auditoria_pre_oe2/00_respaldos/.")
    SALIDA[tipo].parent.mkdir(parents=True, exist_ok=True)
    d.save(SALIDA[tipo])
    print(tipo, "->", SALIDA[tipo].name)

buf = io.StringIO(newline="")
w = csv.DictWriter(buf, fieldnames=list(REG[0]), lineterminator="\n")
w.writeheader()
w.writerows(REG)
(EVI / "registro_cambios_docx.csv").write_bytes(buf.getvalue().encode())
from collections import Counter  # noqa: E402
print(Counter((r["doc"], r["accion"].split(" (")[0]) for r in REG))
for r in REG:
    if r["accion"].startswith("NO"):
        print("  ", r["doc"], r["id"], r["fuente"], r["accion"][:120])
