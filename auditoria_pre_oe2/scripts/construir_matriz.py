"""Construye 02_Matriz_de_observaciones.csv (77 IDs + hallazgos nuevos N01–N20) combinando:
- la verificación técnica del auditor principal (texto de cada fila en FILAS),
- las ubicaciones de los hallazgos documentales (evidencias/hallazgos_*.json),
- las correcciones aplicadas en las copias DOCX (evidencias/registro_cambios_docx.csv).
"""
from __future__ import annotations

import csv
import io
import json
from collections import defaultdict
from pathlib import Path

AUD = Path(__file__).resolve().parents[1]
EVI = AUD / "evidencias"
ubic, n_hall, aprob = defaultdict(list), defaultdict(int), defaultdict(bool)
for f in ("hallazgos_informe_A.json", "hallazgos_informe_B.json", "hallazgos_informe_C.json", "hallazgos_plan.json"):
    for h in json.loads((EVI / f).read_text(encoding="utf-8")):
        if h.get("clase") in ("no aplicable",) and not h.get("texto_actual"):
            continue
        ubic[h["id"]].append(h["ubicacion"])
        n_hall[h["id"]] += 1
        aprob[h["id"]] |= bool(h.get("requiere_aprobacion"))
aplic = defaultdict(lambda: defaultdict(int))
for r in csv.DictReader(open(EVI / "registro_cambios_docx.csv", encoding="utf-8")):
    if r["accion"].startswith(("aplicado", "insertado")):
        aplic[r["id"]][r["doc"]] += 1
ALIAS = {"N01": ["NUEVO-01"], "N02": ["NUEVO-02", "NUEVO-08"], "N09": ["NUEVO-05"], "N08": [], "N07": []}

DOCI = "documentos/Informe_de_Tesis_TB_HNERM_corregido_auditoria_pre_OE2.docx"
DOCP = "documentos/Plan_de_Trabajo_TB_HNERM_corregido_auditoria_pre_OE2.docx"
# ID: (hallazgo, prioridad, verificación, componente, evidencia inicial, corrección propuesta, evidencia final, requiere aprobación, fase, estado)
FILAS = {
 "E01": ("Depreciación de equipos propios: separar costo económico de desembolso efectivo", "Alta", "Recálculo de las Tablas 20–25 con Python: la depreciación (954,42; 1 049,86 con imprevistos) estaba en el desembolso", "Informe, Anexo B", "Desembolso declarado S/ 2 575,10", "Desembolso efectivo estimado S/ 1 525,24; especie con imprevistos S/ 16 889,86; Colab con imprevistos S/ 227,24 (no activada)", "hallazgos_informe_C.json; " + DOCI, "No", "Fase 7", "corregido y verificado"),
 "E02": ("Año 2026 separado de la portada del plan", "Baja", "Render del plan original con Word: «Lima – Perú 2026» en la página 1 (render/po_000.png)", "Plan, carátula", "plan#25: año en el mismo párrafo que el salto de sección", "Ninguna en Word; verificar en el PDF de entrega o en Google Docs", "render/po_000.png", "No", "Fase 8", "no verificable"),
 "E03": ("Diferenciar fuga de datos de la modificación de una regla con datos de desarrollo", "Alta", "Lectura de informe#918 y contraste con la definición de fuga (uso de datos reservados)", "Informe, Cap. VI", "informe#918 llamaba «fuga» a cambiar τ con datos de desarrollo", "Reformulado como desviación de una regla preespecificada; fuga solo si se usan datos reservados", DOCI, "No", "Fase 8", "corregido y verificado"),
 "E04": ("«Arquitecturas indistinguibles» → empate práctico", "Media", "Búsqueda en ambos documentos: la expresión no aparece; se reforzó «margen práctico» (O25)", "Informe", "No aparece «indistinguibles»", "Precisar que el margen de 0,005 no es equivalencia estadística (O25)", DOCI, "No", "Fase 8", "previamente resuelto"),
 "E05": ("Congelamiento previo a evaluaciones predictivas reservadas, no a toda evaluación", "Alta", "Contraste con evidencia: la prueba interna se auditó (recuentos, hashes, duplicados) antes del congelamiento", "Informe (resumen, abstract, Cap. I, III, IV, VI, VII, recomendaciones); plan", "«antes de cualquier evaluación», «antes de abrir cualquier prueba»", "«antes de cualquier evaluación predictiva de los datos reservados»", DOCI, "No (informe); Sí (plan: enmienda formal)", "Fase 8", "corregido y verificado"),
 "E06": ("Vincular conclusiones a objetivos e identificar resultados complementarios", "Media", "Revisión del Cap. VII: una conclusión por objetivo y una complementaria (tercera) sin rotular", "Informe, Cap. VII", "informe#939", "Rotular la conclusión complementaria", DOCI, "No", "Fase 8", "corregido y verificado"),
 "E07": ("Lenguaje causal → diferencia de rendimiento asociada al ámbito", "Alta", "Búsqueda de «efecto», «cambio de dominio», «deberse a» en ambos documentos", "Ambos", "informe#246, #268, #292, #324, #918; plan#215, #227, #417", "Sustituir por «diferencia de rendimiento asociada al ámbito de evaluación»; en el plan, como enmienda formal", DOCI, "Sí (plan)", "Fase 8", "corregido y verificado"),
 "D01": ("Confirmación visual de cada candidato frente a SSIM y revisión parcial", "Alta", "Conciliación por par de 2 840 candidatos (manifiestos/duplicados_manifiesto_por_par.csv)", "Repositorio, informe Cap. IV–V, Tabla 36", "Se describía revisión visual completa", "Describir 126 SHA + 29 SSIM + 38 por la regla D-H10 tras pre-revisión de 100 pares; 2 585 descartados por regla; desviación DEV-01; adjudicación priorizada", "05_Auditoria_de_datos.md; plantillas/adjudicacion_duplicados_pendiente.csv; " + DOCI, "Sí (adjudicación antes de OE2)", "Fase 1", "documentado y justificado"),
 "D02": ("Grad-CAM interno frente a alcance hospitalario", "Alta", "Plan: Grad-CAM sistemático solo en OE4; informe#874 anunciaba la prueba interna", "Informe Cap. V; enmienda EN-02", "informe#874", "Limitar el análisis sistemático a OE4; mapas de desarrollo solo ilustrativos; extensión solo con registro previo", DOCI + "; 04_Registro_de_desviaciones.md", "Sí (si se quisiera ampliar)", "Fase 4", "corregido y verificado"),
 "D03": ("Laptop adicional: recurso real sin trasladarlo al plan", "Media", "Plan sin laptop (verificado); informe la incluía como si estuviera prevista", "Informe, Anexo B", "informe#1112", "Declararla recurso real no previsto; el plan no se modifica", DOCI, "No", "Fase 7", "corregido y verificado"),
 "D04": ("Presupuesto S/ 18 221,86 frente a S/ 18 415,10", "Media", "Diferencia = depreciación de la laptop 175,67 × 1,10 = 193,24 (recálculo)", "Informe, Anexo B", "Totales sin explicación de la diferencia", "Explicar la actualización frente al plan; aclarar que son estimaciones, no gasto acreditado", DOCI, "No", "Fase 7", "corregido y verificado"),
 "D05": ("Prototipo web adicional: ampliación tecnológica", "Media", "Repositorio web público verificado; no previsto en el plan", "Informe Cap. IV", "informe#801", "Rotular como ampliación no prevista y separada del software científico", DOCI, "No", "Fase 5", "corregido y verificado"),
 "D06": ("Tolerancia < 1e-4 frente a 5e-4 en el navegador", "Media", "Paridad ONNX–PyTorch en 1 265 imágenes de desarrollo: máx. 2,5e-4 (7 > 1e-4; 0 cambios de clase); FP32 frente a AMP: 0,031", "Repositorio, informe Tabla 14", "Se mezclaban criterios de pruebas distintas", "Distinguir ONNX–PyTorch (criterio original < 1e-4) de navegador–PyTorch (ampliación) y científico–Gradio (modo numérico distinto)", "06_Auditoria_OE1.md §5; 08_Reporte_de_pruebas.md", "Sí (criterio web como ampliación)", "Fase 5", "documentado y justificado"),
 "D07": ("Aprobaciones antes del desarrollo frente a avance con datos públicos", "Media", "Cronograma real: el protocolo aún no se presentó a los comités; desarrollo con datos públicos anonimizados", "Ambos", "informe#225, #1159, #1166; plan#514", "Explicar la secuencia real (desarrollo antes de los trámites, permitido por el plan); verificar si la USIL exige exoneración", DOCI + "; documentos/Preparacion_hospitalaria.md §6", "Sí (consulta al comité USIL)", "Fase 6", "documentado y justificado"),
 "D08": ("«HNERM» frente al nombre completo en el título", "Baja", "Carátula con «HNERM»; declaraciones y matriz con nombre completo", "Ambos", "informe#78, #102; plan#786", "Uniformar con el título de la carátula", DOCI, "Sí (confirmar el título aprobado)", "Fase 8", "corregido y verificado"),
 "D09": ("Entrenamiento adelantado: conservar cronograma previsto", "Media", "Fechas reales de la Tabla 26 coinciden con Git y con la API de GitHub", "Informe Anexo C", "informe#716, #1163, #1166", "Conservar el plan; explicar el adelanto (H2 en la semana 3 frente a 4)", DOCI, "No", "Fase 7", "corregido y verificado"),
 "D10": ("Imágenes de demostración: exclusión futura de la contingencia", "Media", "Inventario: 16 Shenzhen/Montgomery (12 web + 8 local, 4 comunes) + 4 DA/DB", "Registro, informe, enmienda EN-03", "informe#922 citaba 12", "Manifiesto D10 y enmienda EN-03 de exclusión por exposición previa", "manifiestos/D10_imagenes_expuestas_en_demostraciones.csv; 04_Registro_de_desviaciones.md", "Sí", "Fase 6", "pendiente de aprobación"),
}
O = {
 "O01": ("Compatibilidad radiográfica, no diagnóstico", "Media", "Búsqueda de «diagnosticar/diagnóstico» en ambos documentos", "Ambos", "Formulaciones correctas en general", "Mantener «compatibles con tuberculosis»", "previamente resuelto"),
 "O02": ("Correspondencia PE1/OE1 sobre la selección del umbral", "Media", "PE1 no menciona el umbral que OE1 sí incluye", "Ambos, Cap. I", "plan e informe (formulación del problema)", "Propuesta de enmienda EN-04 (ajuste de PE1)", "pendiente de aprobación"),
 "O03": ("Unidad individual e indicadores agregados", "Baja", "Revisión de la operacionalización y Cap. I", "Informe", "informe#253", "Precisar que los indicadores se calculan de forma agregada", "corregido y verificado"),
 "O04": ("Decisión de HE2 tras Holm", "Media", "Código `holm()` validado frente a statsmodels; Tabla 17", "Informe Cap. III/V", "informe#894", "Rotular «ajustado por Holm en HE2»", "corregido y verificado"),
 "O05": ("Seguimiento de 60 días como parte del estándar de referencia", "Baja", "Tabla 6 y texto del Cap. III", "Informe", "informe#293, #608", "Explicitar que forma parte del estándar", "corregido y verificado"),
 "O06": ("Evitar la atribución causal al ámbito", "Alta", "Igual que E07", "Ambos", "ver E07", "ver E07", "corregido y verificado"),
 "O07": ("Limitar la generalización de una institución", "Media", "Delimitación y limitaciones", "Informe", "Cap. I", "Precisar «población estudiada»", "corregido y verificado"),
 "O08": ("Independencia por paciente no verificable en TBX11K", "Alta", "Sin ID de paciente; pares «dos tomas» confirmados", "Informe Cap. I/III", "informe#295, #587", "Declarar la limitación (mejor esfuerzo)", "limitación inherente"),
 "O09": ("Suficiencia de la revisión parcial de pHash y riesgo residual", "Alta", "1 304 candidatos no confirmados entre conjuntos (859 con prueba interna; 86 Hamming ≤ 2)", "Repositorio, informe Cap. V–VI", "informe#843, #844, #926, #930, #1269", "Sexta limitación; adjudicación de 158 pares priorizados antes de OE2", "pendiente de aprobación"),
 "O10": ("190 duplicados negativos y procedencia–clase", "Media", "190/190 negativas; estadísticas de imagen difieren por clase (AUC univariado hasta 0,747)", "Repositorio, informe", "informe#843", "Declarar posible asociación procedencia–clase (A-05)", "documentado y justificado"),
 "O11": ("Auditoría previa de la prueba frente a uso predictivo", "Alta", "Tabla de accesos (05 §4); prueba estática de no uso", "Informe", "informe#601, #721, #834, #835, #1177", "«no se calcularon predicciones; solo se auditó»", "corregido y verificado"),
 "O12": ("Sensibilidad, especificidad, AUC-PR y matrices ante desbalance", "Baja", "Plan de análisis (Tabla 8)", "Informe", "informe#452", "Nota sobre la dependencia del AUC-PR de la proporción", "corregido y verificado"),
 "O13": ("Estándares de referencia TBX11K/HNERM", "Media", "Tabla 1 y Cap. III", "Informe", "informe#367", "Diferenciar etiquetas públicas frente a bacteriológico con seguimiento", "corregido y verificado"),
 "O14": ("Exclusión de TB latente y análisis separado", "Baja", "36 latentes reservadas verificadas", "Informe", "informe#250", "Explicitar la exclusión del análisis principal", "corregido y verificado"),
 "O15": ("Factibilidad; proporción hospitalaria pendiente", "Media", "Escenarios de la Tabla 7 recalculados", "Preparación hospitalaria", "Cap. III", "Evaluación autorizada de factibilidad", "pendiente de evidencia"),
 "O16": ("Periodo retrospectivo con autorización", "Media", "No definido (correcto)", "Plan/informe", "Cap. III", "Definir con autorización y tutor", "pendiente de evidencia"),
 "O17": ("Adjudicación de pruebas bacteriológicas contradictorias", "Media", "Tabla 6 sin reglas finas", "Preparación hospitalaria §2", "Tabla 6", "Propuesta de reglas (M06)", "pendiente de aprobación"),
 "O18": ("Antecedente de TB y pruebas moleculares", "Media", "Tabla 6", "Preparación hospitalaria §2", "Tabla 6", "Propuesta de reglas (M06)", "pendiente de aprobación"),
 "O19": ("Sensibilidad por indeterminados y sesgo potencial", "Baja", "Previsto en el Cap. III", "Informe", "Tabla 5/6", "Conservar; declarar el sesgo de verificación", "documentado y justificado"),
 "O20": ("Subgrupos pequeños: denominadores, IC, no estimables", "Baja", "`wilson` devuelve NaN con n = 0; `auc_delong` marca degenerado (pruebas)", "Código, preparación §3", "src/evaluacion", "Regla ≥ 10 + / ≥ 10 − para AUC", "documentado y justificado"),
 "O21": ("Piloto de 20 registros: acuerdo, tabla, kappa, IC", "Media", "Función `concordancia` con pruebas sintéticas (kappa 0,40 de referencia)", "Código, preparación §4", "src/evaluacion/preparacion_futura.py", "Instrumento preparado; resultados pendientes", "mejora diferida"),
 "O22": ("Diferencias de población, equipos, etiquetas y referencia sin causa única", "Media", "Igual que E07", "Ambos", "informe#292", "Reformulado", "corregido y verificado"),
 "O23": ("Atajos y sesgos solo con desarrollo", "Alta", "Estadísticas de imagen y 9 controles de oclusión en desarrollo", "Repositorio, informe Cap. VI", "informe#922", "No hay evidencia de dependencia del borde; fragilidad OOD; posible procedencia–clase", "documentado y justificado"),
 "O24": ("Efecto techo sin superioridad de EfficientNet-B0", "Media", "Selección resuelta por parámetros (recálculo)", "Informe", "Cap. V–VI", "Ya formulado como empate práctico", "previamente resuelto"),
 "O25": ("Margen 0,005 práctico, no equivalencia", "Media", "Revisión del texto", "Informe", "informe#132, #137, #296, #858", "Añadir «margen práctico; no equivalencia estadística»", "corregido y verificado"),
 "O26": ("«Dos primeras» frente a tres empatadas", "Media", "Reproducción con ambas interpretaciones: ambas eligen EfficientNet-B0", "Repositorio, informe", "informe#834", "Documentar que la selección no cambia (prueba sintética añadida)", "corregido y verificado"),
 "O27": ("Presupuesto común de búsqueda no garantiza el óptimo", "Baja", "Revisión del texto", "Informe", "informe#268, #913, #1177", "Añadir la salvedad", "corregido y verificado"),
 "O28": ("Falsos negativos del umbral principal", "Media", "10 FN verificados (9 activas, 1 activa y latente; puntuaciones 0,052–0,827)", "Repositorio, informe", "informe#860, #1269", "Documentar sin cambiar τ", "documentado y justificado"),
 "O29": ("Precisión exacta de los umbrales", "Alta", "τ = 0,898767 y τ′ = 0,051942 exactos; redondeo a 6 decimales y AMP afectan casos de borde", "Repositorio, informe", "informe#859", "EN-01 (comparar la puntuación redondeada a 6 decimales, modo AMP)", "pendiente de aprobación"),
 "O30": ("Tasa de aprendizaje limitada a las configuraciones", "Baja", "Revisión del texto", "Informe", "informe#913, #942", "Reformular «el AUC varió más con…»", "corregido y verificado"),
 "O31": ("Optimismo de selección del AUC e IC de desarrollo", "Alta", "Los datos de desarrollo se usaron para la selección y los umbrales", "Informe (resumen, abstract, Cap. VII)", "informe#132, #137, #934", "Declarar el optimismo", "corregido y verificado"),
 "O32": ("Sustento reproducible de la potencia y el tamaño muestral", "Media", "Recalculo idéntico del JSON y simulación independiente (potencia analítica conservadora)", "docs/calculos", "evidencias/verificacion_potencia.json", "Documentar los supuestos", "corregido y verificado"),
 "O33": ("Varianza DeLong nula, AUC perfecto, IC degenerados", "Media", "Pruebas sintéticas; se añadieron indicadores `degenerado` y `estimable` y una guarda en HE1", "src/evaluacion/delong.py, contrastes.py", "tests/test_auditoria_estadistica.py", "Corrección técnica sin cambiar el método", "corregido y verificado"),
 "O34": ("Separación completa o cuasicompleta y convergencia en calibración", "Media", "`calibracion()` informa `convergio`, `separacion` y avisos", "src/evaluacion/calibracion.py", "tests/test_auditoria_estadistica.py", "Corrección técnica sin cambiar el método", "corregido y verificado"),
 "O35": ("Puntuaciones 0/1 acotadas solo para el logit", "Baja", "Prueba `test_logit_acota_solo_para_calibracion`", "Código", "src/evaluacion/calibracion.py", "Ya implementado", "previamente resuelto"),
 "O36": ("VPP/VPN dependen de la prevalencia", "Baja", "Texto del Cap. III", "Informe", "Cap. III", "Ya declarado", "previamente resuelto"),
 "O37": ("No significancia ≠ igualdad", "Baja", "Texto", "Informe", "Cap. III/VI", "Ya declarado", "previamente resuelto"),
 "O38": ("Prototipo web separado del software científico", "Media", "Repositorios distintos; ONNX reempaquetado", "Informe", "informe#270, #507", "Rotular como ampliación separada", "corregido y verificado"),
 "O39": ("Pruebas funcionales ≠ exactitud clínica", "Baja", "Texto", "Informe", "Cap. IV", "Ya declarado", "previamente resuelto"),
 "O40": ("Concordancia de clases cerca de ambos umbrales", "Alta", "tb0166 en el borde de τ (registro 0,898767; AMP 0,8987666; FP32 0,8983); tb1043 en τ′", "Repositorio, informe Tabla 14", "informe#811", "Declarar pendiente la medición en el navegador; EN-01", "documentado y justificado"),
 "O41": ("Comunicación y privacidad del navegador", "Media", "Revisión estática: solo GET del mismo origen, sin POST, WASM local, modelo en IndexedDB", "Prototipo web, informe", "informe#801, #934", "«por diseño»; medición de tráfico pendiente", "documentado y justificado"),
 "O42": ("Evidencia temporal; el hash no acredita antigüedad", "Alta", "API de actividad de GitHub: push del congelamiento el 22/11/2026 19:46:13 UTC; plan .docx creado el 29/11", "Repositorio, informe", "informe#532", "Salvedad sobre el hash; declarar la procedencia del protocolo", "corregido y verificado"),
 "O43": ("Reproducción controlada ≠ independiente", "Media", "Reinferencia: AUC idéntico en los tres modelos; selección y umbrales reproducidos", "Repositorio, informe", "informe#934", "Formular «técnicamente trazable»", "corregido y verificado"),
 "O44": ("Limitación real del cifrado en el navegador", "Media", "Clave en el fragmento; modelo descifrado en IndexedDB", "Informe Tabla 36, Model Card", "informe#1269", "Declarar que se puede extraer", "corregido y verificado"),
}
M = {
 "M01": ("Matriz de trazabilidad plan–ejecución–evidencia", "Esta matriz y 10_Cambios_documentales.md", "corregido y verificado"),
 "M02": ("Registro formal de desviaciones", "04_Registro_de_desviaciones.md", "corregido y verificado"),
 "M03": ("Preservar el protocolo histórico fechado", "00_respaldos/ (hashes); evidencia de PLAN_DESARROLLO_HERMES_v1.2.md en GitHub el 03/11/2026; el .docx del plan es del 29/11", "documentado y justificado"),
 "M04": ("Plantilla STARD; recuentos tras la fase hospitalaria", "guias/STARD_diagrama_flujo_hospitalario_plantilla.md", "mejora diferida"),
 "M05": ("Matriz de amenazas a la validez", "09_Matriz_de_amenazas_a_la_validez.md", "corregido y verificado"),
 "M06": ("Reglas de adjudicación bacteriológica", "documentos/Preparacion_hospitalaria.md §2", "pendiente de aprobación"),
 "M07": ("Actas y registros de decisiones con el asesor", "plantillas/Acta_registro_de_decisiones_asesor.md; plantillas/H3_expediente_y_borrador_de_comunicacion.md", "pendiente de evidencia"),
 "M08": ("Listas de verificación STARD/TRIPOD+AI/CLAIM preliminares", "guias/*.csv", "mejora diferida"),
 "M09": ("Distribución de puntuaciones por clase en desarrollo", "figuras/M09_distribucion_puntuaciones_desarrollo.png", "corregido y verificado"),
 "M10": ("Diez FN del umbral principal", "06_Auditoria_OE1.md §3", "corregido y verificado"),
 "M11": ("Marcas, bordes e intensidades en desarrollo", "manifiestos/desarrollo_estadisticas_imagen.csv; evidencias/controles_oclusion.json", "corregido y verificado"),
 "M12": ("Model Card", "documentos/Model_Card.md", "corregido y verificado"),
 "M13": ("Ficha descriptiva de TBX11K", "documentos/ficha_TBX11K.md", "corregido y verificado"),
 "M14": ("Comparación de puntuaciones entre ámbitos (datos reales tras OE3)", "src/evaluacion/preparacion_futura.py::comparar_distribuciones (prueba sintética)", "mejora diferida"),
 "M15": ("Verificar la calibración ahora; gráficos oficiales en OE2/OE3", "tests/test_auditoria_estadistica.py (calibración perfecta y separación)", "corregido y verificado"),
 "M16": ("Verificar ambos umbrales en desarrollo", "06_Auditoria_OE1.md §3 (matrices exactas)", "corregido y verificado"),
}
N = {
 "N01": ("Rayas (—) eliminadas por los tesistas: incisos sin puntuación y frases rotas", "Media", "Comparación con la v2 en ambos documentos", "Ambos", "informe#270, #273, #507, #621, #692; plan#80, #191, #224, #365, #484, #532, #575, #576", "Restituir con paréntesis o comas", "corregido y verificado"),
 "N02": ("Notas «Nota. …» de tablas y figuras eliminadas (incluida la atribución de fuente)", "Alta", "Comparación con la v2: 38 notas restituibles en el informe y 11 de atribución en el plan", "Ambos", "Tablas y figuras de los Cap. II–V y anexos", "Reinsertar con control de cambios; en el plan solo la atribución de fuente", "corregido y verificado"),
 "N03": ("pred_validacion.csv redondeada a 6 decimales: AUC recalculado distinto en 2 ejecuciones (1e-3)", "Baja", "Reconciliación de las 27 ejecuciones", "Repositorio", "runs/resnet50_1e-03_2, runs/densenet121_1e-03_2", "Documentar; sin efecto en la selección", "limitación inherente"),
 "N04": ("Modo numérico (AMP/FP32) y redondeo no fijados en el congelamiento: 1 cambio de clase en τ y 1 en τ′ al reinferir", "Alta", "Reinferencia controlada en desarrollo", "Repositorio, registro de congelamiento", "evidencias/controles_desarrollo.json", "EN-01 aprobada antes de OE2", "pendiente de aprobación"),
 "N05": ("`auditoria --check` reescribe la fecha de registros/auditoria_recuentos.json", "Baja", "Ejecución en la auditoría; restaurado con git checkout", "src/datos/auditoria.py", "evidencias/verificaciones_existentes.log", "Modo de verificación de solo lectura (mejora futura)", "documentado y justificado"),
 "N06": ("Fragilidad ante perturbaciones fuera de distribución; AMP produce NaN con ruido", "Media", "Controles de oclusión en desarrollo", "Modelo / canalización OE2-OE3", "evidencias/controles_oclusion.json", "Detectar valores no finitos y registrarlos como incidencia", "documentado y justificado"),
 "N07": ("τ lo fija el 11.º positivo de menor puntuación (no el 10.º)", "Baja", "Estadístico de orden recalculado", "Informe, docs/ESTADO.md", "informe#917", "Corregir el ordinal", "corregido y verificado"),
 "N08": ("Declaraciones de autenticidad fechadas el 20/11/2026, antes de los resultados que contienen", "Media", "Comparación con las fechas de Git", "Informe", "informe#86, #110", "Los tesistas fijan la fecha real al firmar", "pendiente de evidencia"),
 "N09": ("Tiempos verbales: lo ejecutado en futuro y lo pendiente como hecho", "Media", "Revisión de los Cap. I–IV", "Informe", "informe#253, #270, #312, #339, #346, #367, #424, #642, #649, #839", "Pasado para lo ejecutado; futuro para lo pendiente", "corregido y verificado"),
 "N10": ("«Preprocesamiento ajustado solo con el entrenamiento» cuando es fijo (ImageNet)", "Baja", "configs/entrenamiento.yaml", "Informe", "informe#439", "Reformular", "corregido y verificado"),
 "N11": ("Exposición en demostraciones: 16 radiografías Shenzhen/Montgomery + 4 DA/DB (no 12)", "Media", "Inventario de los dos prototipos", "Registro", "manifiestos/D10_*.csv", "EN-03", "pendiente de aprobación"),
 "N12": ("Paridad módulo científico–Gradio no verificada (FP32 frente a AMP, máx. 0,031)", "Media", "Reinferencia FP32 frente a AMP", "Prototipo local", "evidencias/controles_desarrollo.json", "Documentar; el prototipo no produce resultados", "documentado y justificado"),
 "N13": ("Referencias: orden de Altman, letras a/b de Newcombe, páginas de Liu (2020), número de BMC", "Baja", "Verificación de 51 DOI (Crossref/DataCite)", "Informe, referencias", "informe#995, #1028", "Corregir páginas y número; orden y letras pendientes de revisión manual", "corregido y verificado"),
 "N14": ("Plan: rastros menores de ejecución (parámetros con salida única; módulo revision_duplicados)", "Baja", "Comparación con el historial", "Plan", "plan (Tabla 10, estructura del repositorio)", "Documentar; no se borran (contenido sustantivo)", "documentado y justificado"),
 "N15": ("Plan: se eliminó el umbral «Hamming ≤ 5» de los documentos originales", "Baja", "Comparación con el plan v1.2 y el informe original", "Plan", "plan (procedimiento de duplicados)", "Propuesta de restitución (enmienda formal)", "pendiente de aprobación"),
 "N16": ("Carta del Anexo I: «versión 1.0 del 20/11/2026» no verificable", "Baja", "Metadatos del plan (.docx del 29/11)", "Informe Anexo I", "Anexo I", "Los tesistas confirman la versión y la fecha reales", "no verificable"),
 "N17": ("Tabla 35 sin número de parámetros; Tabla 36 sin identificadores D-H ni desviaciones D01–D03/D10", "Baja", "Comparación celda por celda con la ficha F y ESTADO.md", "Informe Anexo J", "Tablas 35–36", "Completar (mejora)", "mejora diferida"),
 "N18": ("Regla de empate de Youden (el mayor) fijada en el código, no en el plan v1.4", "Baja", "Código umbrales.py (commit be7a692, anterior al cálculo)", "Repositorio / protocolo", "src/modelos/umbrales.py", "Registrar en las desviaciones como precisión técnica previa al cálculo", "documentado y justificado"),
 "N20": ("«Modelo abierto» en el informe frente a un repositorio privado y pesos no publicados", "Media", "Guías de reporte (TRIPOD 18e-f, 22; CLAIM 43) y revisión del repositorio", "Informe, política de acceso", "informe#270, #788", "Decisión de los tesistas sobre la disponibilidad; ajustar la redacción", "pendiente de aprobación"),
 "N19": ("Cobertura de pruebas del 46 %: los scripts se verifican con modos --verificar, no con pruebas unitarias", "Baja", "coverage.py en un entorno aparte", "Repositorio", "evidencias/cobertura.txt", "Ampliar en el futuro", "mejora diferida"),
}

campos = ["ID", "Hallazgo original", "Prioridad", "Verificación realizada", "Documento/componente", "Ubicación exacta",
          "Evidencia inicial", "Corrección propuesta", "Corrección ejecutada", "Evidencia final/ruta", "Archivo modificado",
          "Requiere aprobación", "Fase correspondiente", "Estado final"]
filas = []


def ejecutada(i):
    claves = [i] + ALIAS.get(i, [])
    a = {d: sum(aplic[k][d] for k in claves) for d in ("informe", "plan")}
    partes = [f"{n} cambio(s) en {d}" for d, n in a.items() if n]
    return ("; ".join(partes) + " (control de cambios)") if partes else "sin cambio en DOCX", a


def ubicaciones(i, base):
    claves = [i] + ALIAS.get(i, [])
    u = sorted({x for k in claves for x in ubic.get(k, [])})
    return (base + (" | " if base else "") + ", ".join(u[:12]) + (" …" if len(u) > 12 else "")).strip(" |")


for i, (h, pr, ver, comp, ev0, prop, evf, ap, fase, est) in FILAS.items():
    txt, a = ejecutada(i)
    filas.append(dict(zip(campos, [i, h, pr, ver, comp, ubicaciones(i, ""), ev0, prop, txt, evf,
                                   "; ".join(x for x, d in ((DOCI, "informe"), (DOCP, "plan")) if a[d]) or "—", ap, fase, est])))
for i, (h, pr, ver, comp, ev0, prop, est) in O.items():
    txt, a = ejecutada(i)
    filas.append(dict(zip(campos, [i, h, pr, ver, comp, ubicaciones(i, ev0), ev0, prop, txt,
                                   "06_Auditoria_OE1.md / 05_Auditoria_de_datos.md / documentos/ / tests/", "; ".join(x for x, d in ((DOCI, "informe"), (DOCP, "plan")) if a[d]) or ("src/evaluacion/*.py" if i in ("O33", "O34") else "—"),
                                   "Sí" if est == "pendiente de aprobación" or aprob.get(i) else "No", {"O1": "Fase 4", "O2": "Fase 2-3", "O3": "Fase 4-5", "O4": "Fase 5"}.get(i[:2], "Fase 4"), est])))
for i, (h, evf, est) in M.items():
    filas.append(dict(zip(campos, [i, h, "Media", "Elaborado y revisado en la auditoría", "Auditoría", "—", "—", h, "artefacto creado" if est != "pendiente de aprobación" else "propuesta creada",
                                   evf, evf.split(";")[0], "Sí" if est in ("pendiente de aprobación", "pendiente de evidencia") else "No", "Fase 8-9", est])))
for i, (h, pr, ver, comp, ev0, prop, est) in N.items():
    txt, a = ejecutada(i)
    filas.append(dict(zip(campos, [i, h, pr, ver, comp, ubicaciones(i, ev0), ev0, prop, txt, ev0, "; ".join(x for x, d in ((DOCI, "informe"), (DOCP, "plan")) if a[d]) or "—",
                                   "Sí" if est == "pendiente de aprobación" else "No", "Fase 0-8", est])))
# Actualización del 01/12/2026: decisiones de los investigadores (13_Decisiones_01-12-2026.md)
ACT = {
 "D01": ("previamente resuelto", "Revisión humana de todos los candidatos declarada por los tesistas (01/12/2026); sin registro individual por par"),
 "O09": ("previamente resuelto", "Ídem D01; riesgo residual bajo según la revisión humana declarada"),
 "D07": ("documentado y justificado", "Exoneración ética de la fase pública declarada por los tesistas (01/12/2026)"),
 "O29": ("corregido y verificado", "EN-01 aprobada; verificada con 0 diferencias en 1 265 × 3 modelos (verificacion_en01.json)"),
 "N04": ("corregido y verificado", "EN-01: el procedimiento congelado (AMP + 6 decimales) reproduce el registro exactamente; no es una desviación"),
 "O40": ("corregido y verificado", "Con EN-01 los casos de borde (tb0166, tb1043) mantienen su clase"),
 "M07": ("corregido y verificado", "Registro N.° 1 en el acta (01/12/2026); falta adjuntar la confirmación del asesor"),
 "N08": ("corregido y verificado", "Declaraciones fechadas el 01/12/2026, fecha real de la versión con OE2"),
 "N20": ("documentado y justificado", "Decisión de los tesistas: el modelo será abierto"),
 "D08": ("corregido y verificado", "Título aprobado (confirmado por los tesistas)"),
 "O02": ("pendiente de aprobación", "Sin cambio (EN-04)"),
}
for f in filas:
    if f["ID"] in ACT:
        f["Estado final"], nota = ACT[f["ID"]]
        f["Corrección ejecutada"] += " | 01/12/2026: " + nota
        f["Requiere aprobación"] = "No (aprobado 01/12/2026)" if f["ID"] not in ("O02",) else f["Requiere aprobación"]
ids77 = [k for k in list(FILAS) + list(O) + list(M)]
assert len(ids77) == 77 and len(set(ids77)) == 77, len(ids77)
buf = io.StringIO(newline="")
w = csv.DictWriter(buf, fieldnames=campos, lineterminator="\n")
w.writeheader()
w.writerows(filas)
(AUD / "02_Matriz_de_observaciones.csv").write_bytes(("\ufeff" + buf.getvalue()).encode("utf-8"))
from collections import Counter  # noqa: E402
print(len(filas), Counter(f["Estado final"] for f in filas))
print(Counter(f["Estado final"] for f in filas if f["ID"] in ids77))
