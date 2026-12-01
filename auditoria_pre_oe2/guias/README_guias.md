# Matrices preliminares de guías de reporte (STARD 2015, TRIPOD+AI, CLAIM 2024)

Estado al 01/12/2026. Documento de auditoría previo a OE2. Solo cubre el **informe** (`auditoria_pre_oe2/evidencias/informe_texto.tsv`; ubicaciones `informe#<índice>`). OE1 ejecutado; OE2 (prueba interna, 1 749) **no ejecutado**; OE3/OE4 (HNERM) **no ejecutados y sin permisos**; H3 pendiente.

> **Advertencia.** Cumplir una guía de reporte significa informar de forma completa y transparente; **no es una certificación clínica** ni prueba la validez o la utilidad del modelo. **No puede declararse un cumplimiento completo de ninguna guía mientras falten OE2, OE3 y OE4**: los ítems de resultados, participantes y discusión final dependen de esas evaluaciones. Estas matrices son preliminares y deben actualizarse después de cada fase.

## Archivos
- `STARD2015_preliminar.csv`: 30 ítems (34 filas con los subítems a/b).
- `TRIPOD_AI_preliminar.csv`: 27 ítems (52 filas con subítems); se indica [D], [E] o [D;E].
- `CLAIM2024_preliminar.csv`: 44 ítems.
- `STARD_diagrama_flujo_hospitalario_plantilla.md`: estructura prospectiva del diagrama STARD del HNERM, con todos los recuentos en `[PENDIENTE]` (M04).

Columnas: `id,requisito,aplicabilidad,ubicacion_informe,evidencia_repositorio,estado,accion_pendiente,fuente_item` (UTF-8, coma, LF). El requisito es un resumen fiel en español del texto original; no se añadieron ítems.

## Fuentes consultadas (acceso: 01/12/2026)
| Guía | Fuente original | Cotejo |
|---|---|---|
| STARD 2015 | Bossuyt et al. (2015), BMJ 351:h5527, Tabla 1, texto completo en PMC: https://pmc.ncbi.nlm.nih.gov/articles/PMC4623764/ | Lista EQUATOR: https://equator-network.org/reporting-guidelines/stard/stard-checklist.html. Las 34 filas coinciden (solo difiere una coma en el ítem 9) |
| TRIPOD+AI | Lista oficial, versión 11-01-2024, «From: Collins GS et al. BMJ 2024;385:e078378»: https://www.tripod-statement.org/wp-content/uploads/2019/12/TRIPODAI_checklist.pdf | Lista EQUATOR: https://equator-network.org/reporting-guidelines/tripod/tripod-ai-checklist.html. 52 subítems idénticos. El artículo del BMJ no se leyó en texto completo; se usó la lista oficial que lo reproduce |
| CLAIM 2024 | Tejani et al. (2024), Radiol Artif Intell 6(4):e240300, texto completo en PMC (ítems 1–44 tomados del cuerpo del artículo; la Tabla 1 es una imagen): https://pmc.ncbi.nlm.nih.gov/articles/PMC11304031/ | RSNA: https://rsna.github.io/claim/claim-items.html (44 títulos coincidentes) |

## Criterios de estado
- **cumplido en el informe**: el texto contiene el elemento. En los métodos hospitalarios equivale a «descrito como protocolo»; al ejecutarse debe redactarse en pasado y señalar las desviaciones.
- **parcial**: está informado en parte. Lo que falta puede corregirse ahora o depende de una fase pendiente (se indica en `accion_pendiente`).
- **pendiente OE2 / pendiente OE3-OE4**: ítem de resultados (o de aprobación) sin contenido posible hasta esa fase. Si requiere ambas, se marca la primera fase que lo alimenta.
- **no aplica** / **no encontrado**: con la justificación correspondiente.

## Conteos por estado
| Estado | STARD 2015 (34) | TRIPOD+AI (52) | CLAIM 2024 (44) |
|---|---|---|---|
| cumplido en el informe | 16 | 22 | 20 |
| parcial | 10 | 17 | 13 |
| pendiente OE2 | 2 | 1 | 4 |
| pendiente OE3-OE4 | 3 | 6 | 5 |
| no aplica | 1 | 2 | 2 |
| no encontrado | 2 | 4 | 0 |

## Brechas transversales que pueden corregirse sin datos nuevos
1. Declaraciones de registro del estudio, participación de pacientes y público, enfoques de equidad y desigualdades conocidas (TRIPOD 3c, 14, 18d, 19; STARD 28).
2. Disponibilidad de código, modelo y datos: el informe dice «modelo abierto» (informe#270) y «repositorio privado» (informe#788) (TRIPOD 18e-18f, 22; CLAIM 43).
3. Evidencia de preespecificación: citar el plan de desarrollo v1.2 (commit 9ad101f, 03/11/2026), porque el plan .docx es posterior (STARD 12a, 29; CLAIM 4, 42).
4. Revisión de duplicados: precisar quién hizo la revisión visual; no consta revisión humana par por par (CLAIM 10; TRIPOD 7).
5. Estándar de referencia: reglas de adjudicación, perfil de los clasificadores y variables de gravedad y diagnósticos alternativos (STARD 10b, 21a, 21b; CLAIM 14, 16, 17).

Sin cambios en otros archivos del repositorio.
