# 03. Plan de correcciones: prioridades y dependencias

Orden de ejecución que exige el encargo: primero validez, independencia y congelamiento; luego lo metodológico y estadístico, lo técnico, lo administrativo y lo documental.

| Prioridad | Bloque | ID | Acción | Depende de | Ejecutado en esta sesión | Queda para |
|---|---|---|---|---|---|---|
| P0 | Integridad del congelamiento | O42, O29, N04, M16 | Verificar los hashes, recuperar los umbrales exactos y reinferir en desarrollo | — | Sí (`07`, `06`) | EN-01 (aprobación) |
| P0 | Independencia de la prueba interna | O11, A-02 | Inventariar los accesos y comprobar que no hay uso predictivo | — | Sí (`05` §4, prueba estática) | — |
| P0 | H3 | H3, M07 | Expediente y borrador | Verificación del congelamiento | Sí (plantillas) | **Tesistas: envío y constancia** |
| P1 | Duplicados y riesgo residual | D01, O08–O10 | Manifiesto por par, desviación DEV-01 y priorización | — | Sí (`05`, 158 pares priorizados) | **Adjudicación humana (EN-08)** |
| P1 | Reconstruir OE1 y la selección | O24–O27, O30, O31 | 27 ejecuciones, dos interpretaciones del criterio 3 | — | Sí (`06`) | — |
| P1 | Atajos y efecto techo | O23, M09–M11 | Estadísticas de imagen y oclusiones (solo desarrollo) | — | Sí | — |
| P2 | Plan estadístico | O04, O12, O20, O33–O37, M15 | Pruebas sintéticas y casos degenerados | — | Sí (19 pruebas; 3 módulos con indicadores) | EN-06 |
| P2 | Potencia y muestra | O32, O15 | Recálculo y simulación | — | Sí | Datos autorizados |
| P3 | Software y prototipos | D05, D06, O38–O41, O43, O44 | Paridad ONNX (1 265), revisión de privacidad, pruebas | — | Sí (`08`) | Medir el tráfico de red en el navegador |
| P3 | Preparación hospitalaria | O13–O22, M04, M06, M14, D10 | Reglas, subgrupos, piloto, STARD, EN-03 | — | Sí (propuestas) | Tutor, comités, autorizaciones |
| P4 | Presupuesto y cronograma | E01, D03, D04, D09 | Recálculo y separación del costo económico frente al desembolso | — | Sí (informe) | — |
| P5 | Documentos | E03–E07, D02, D07, D08, N01, N02, N07–N10, N13 | Copias con control de cambios | Todo lo anterior | Sí (`10`) | Revisión y aceptación de los tesistas |
| P5 | Guías de reporte | M04, M08 | Matrices preliminares STARD/TRIPOD+AI/CLAIM | Documentos | Sí (`guias/`) | Completar después de OE2 y OE3 |

**Dependencias críticas para OE2:**
1. H3 con constancia real.
2. EN-01 aprobada.
3. Decisión sobre la adjudicación de duplicados (EN-08).
4. Recomendado: EN-06 en lo que toca a O33/O34.

OE3 y OE4 dependen además de las aprobaciones éticas e institucionales.
