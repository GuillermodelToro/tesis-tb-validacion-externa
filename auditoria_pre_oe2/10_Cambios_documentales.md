# 10. Cambios documentales (Fase 8)

## Archivos

| Archivo | Naturaleza | SHA-256 |
|---|---|---|
| `00_respaldos/PLAN DE TRABAJO HNERMSSS.docx` | Original de los tesistas (01/12/2026), **sin modificar** | ver `manifiestos/manifiesto_final_sha256.csv` |
| `00_respaldos/INFORME DE TRABAJO HNERMSSS.docx` | Original de los tesistas, **sin modificar** | ídem |
| `documentos/Plan_de_Trabajo_TB_HNERM_corregido_auditoria_pre_OE2.docx` | Copia con **control de cambios** (autor «Hermes (asistente IA)», 01/12/2026) | ídem |
| `documentos/Informe_de_Tesis_TB_HNERM_corregido_auditoria_pre_OE2.docx` | Copia con **control de cambios** | ídem |
| `documentos/Propuestas_de_enmienda_plan.csv` | 42 cambios que requieren aprobación y **no se aplicaron** (plan e informe) | ídem |
| `evidencias/registro_cambios_docx.csv` | Registro de cada cambio: ID, ubicación, antes, después y resultado | ídem |

Los nombres de las copias siguen los de `Plan_de_Trabajo_de_Investigacion_TB_HNERM.docx` e `Informe_de_Tesis_TB_HNERM.docx` del encargo. La fuente son las últimas versiones entregadas por los tesistas (archivos «HNERMSSS»).

Para revisarlas: en Word, *Revisar → Siguiente cambio*, aceptando o rechazando uno a uno. En los PDF de control (`render/Informe_corregido_final.pdf`, 163 págs., 39 «Nota.»; `render/Plan_corregido_final.pdf`, 116 págs., 11 «Nota.»; sin páginas en blanco) se ven las marcas.

## Resumen

| Documento | Reemplazos aplicados | Notas restituidas | No aplicados | Propuestas sin aplicar (requieren aprobación) |
|---|---:|---:|---:|---:|
| Informe | 141 | 38 | 1 (E07 en la matriz: el texto aparece varias veces) | 17 |
| Plan | 12 | 11 (solo atribución de fuente) | 8 notas no restituidas (contienen ejecución o no son de fuente) | 25 |

## Informe: cambios por tipo

- **Congelamiento y acceso a la prueba interna (E05, O11, O42), 18 cambios.** «Antes de cualquier evaluación» pasa a «antes de cualquier evaluación predictiva de los datos reservados». Donde decía que la prueba interna «no participó en ninguna decisión», ahora dice «no se calcularon predicciones; solo se auditó (recuentos, integridad, duplicados)». El hito H3 se separa del congelamiento técnico. La procedencia del protocolo se explica con el plan de desarrollo versionado el 03/11/2026.
- **Duplicados (D01, O08–O10), 13 cambios.** Se describe el procedimiento real: 126 pares por SHA-256 y 29 por SSIM, pre-revisión asistida de 100 pares, 38 confirmados por la regla D-H10 y 2 585 descartados por regla. Se añade una sexta limitación y se precisa que H2 acredita la ausencia de duplicados confirmados, no su ausencia absoluta. Se indica que las eliminadas fueron todas negativas, con una posible asociación procedencia–clase.
- **Lenguaje causal (E07, O22, O30), 8 cambios.** Se sustituye por «diferencia de rendimiento asociada al ámbito de evaluación». Sobre la tasa de aprendizaje, se pasa a decir «el AUC varió más con…».
- **Fuga frente a desviación (E03), 1 cambio.**
- **Selección (O25–O27, O31), 11 cambios.** Se habla de margen práctico y se aclara que no es equivalencia estadística. Se indica que ambas interpretaciones del criterio 3 dan EfficientNet-B0, que el presupuesto común de búsqueda no garantiza el óptimo y que el AUC de desarrollo es optimista. El resumen y el abstract dicen ya que OE2 no se ha evaluado.
- **Umbrales (O28, O29, N07), 3 cambios.** El valor exacto de τ en el registro es 0,898767. Se corrige el ordinal: τ lo fija el **undécimo** positivo de menor puntuación, no el décimo. Se mencionan los 10 positivos excluidos.
- **Grad-CAM (D02), 1 cambio.** El análisis sistemático queda solo en OE4.
- **Prototipos y paridad (D05, D06, O38, O40, O41, O43, O44), 12 cambios.** Se presentan como ampliación separada del software científico. Se distinguen los criterios: navegador 5e-4 frente a < 1e-4 del plan (no alcanzado); Gradio frente al módulo hasta 0,031 por el modo numérico. La privacidad se describe «por diseño», con la medición del tráfico pendiente. Se añade que el cifrado no impide extraer el modelo.
- **Presupuesto (E01, D03, D04), 10 cambios.** Desembolso efectivo estimado de S/ 1 525,24 (antes S/ 2 575,10, porque incluía la depreciación). Especie con imprevistos: S/ 16 889,86. La contingencia Colab no se activó. La laptop se presenta como recurso real no previsto. Se explica la diferencia con el plan: +S/ 193,24.
- **Cronograma y ética (D07, D09), 6 cambios.** El desarrollo con datos públicos avanzó antes de iniciar los trámites; el protocolo aún no se ha presentado. Se indica el adelanto respecto de lo previsto: H2 en la semana 3 frente a la 4, y H3 previsto en la semana 12.
- **Contingencia (D10), 4 cambios.** Se corrige a 16 radiografías de Shenzhen/Montgomery (12 de la web y 4 del prototipo local) más 4 de DA/DB, que deberán excluirse.
- **Tiempos verbales (N09), 13 cambios.** **Rayas eliminadas (N01): 6 frases restituidas** con paréntesis o comas.
- **Notas de tablas y figuras (N02): 38 restituidas** desde la v2, como párrafos insertados. Incluyen la atribución de fuente de las figuras adaptadas (Géron, 2022; Zhang et al., 2023; Yang et al., 2020; Quiñonero-Candela et al., 2009; Molnar, 2022; Larose y Larose, 2014). Si la figura cerraba una sección, la nota queda en la misma página.
- **Otros (O03–O05, O12–O14, M12, anexos y referencias).** Unidad de análisis y agregación; HE2 ajustado por Holm; 60 días como parte del estándar de referencia; diferencias entre estándares de referencia; exclusión de la TB latente; mención de la Model Card y de la ficha TBX11K. En los anexos, latentes internas y campos de las fichas. Se completan [PENDIENTE] en la carta del CEI (versión y fecha no verificables) y en el nombre del coinvestigador. En las referencias, páginas de Liu et al. (2020) verificadas por DOI y número de BMC Infect. Dis.

## Plan: solo cambios formales

- 8 rayas restituidas (N01).
- «Centro de salud HNERM» pasa a «Hospital Nacional Edgardo Rebagliati Martins (HNERM)».
- «AUC-ROC media» pasa a «medio».
- Se añade un espacio que faltaba antes de una URL.
- Las «24 semanas» pasan a decir que «se redondean a seis meses».
- **11 notas de atribución de fuente** restituidas en las figuras adaptadas. No se restituyeron las notas con contenido de ejecución (por ejemplo, «no se usó Colab» o «registrados por el código de entrenamiento») ni las que no son de fuente.

El plan **no recibe** resultados, fechas reales, el prototipo web ni la laptop: sigue siendo un protocolo prospectivo.

Los cambios de redacción del plan que alteran su contenido van como **propuesta de enmienda EN-07**, sin aplicar. Son estos: la precisión de «antes de cualquier evaluación», «abrir» → «evaluar», el lenguaje causal, «Hamming ≤ 5» y el título uniforme.

## Lo que no se cambió y por qué

- **Fechas de las declaraciones de autenticidad (20/11/2026)** (N08): las fijan los tesistas al firmar. No se inventa ninguna fecha.
- **Título oficial y datos del jurado:** se requiere el título aprobado oficialmente. No se completan datos administrativos.
- **PE1 (O02), reglas de adjudicación (O17, O18), piloto (O21), varianza nula y separación (O33, O34) en el plan de análisis:** son enmiendas (EN-04 a EN-06).
- **E02 (año 2026 de la carátula del plan):** en el render de Word está en la página 1. Falta verificarlo en el PDF que se entregue.
- **Bibliografía de libros** (Holm, 1979, y libros): no se verificaron en línea. Queda registrado como «no verificable» en la matriz.
- **No se menciona el uso de herramientas de IA** en el texto de la tesis: la pre-revisión se describe como «pre-revisión asistida».
