# 15. Dictamen final de OE2

**Dictamen: ANÁLISIS PRINCIPAL CUMPLIDO, CON COMPLEMENTOS PENDIENTES**

El pendiente principal es la constancia H3 firmada (DEV-09). Si se archiva con fecha de comunicación anterior a las 15:00:40 del 01/12/2026, el estado pasa a «cumplido y verificado».

> Este dictamen lo emite un agente de IA y **no equivale a una aprobación académica**. Deben revisarlo los tesistas y el asesor.

## Criterios de aceptación

| Criterio | Estado | Evidencia |
|---|---|---|
| Requisitos metodológicos y éticos aplicables documentados | Cumple, por declaración de los tesistas (exoneración ética de la fase pública) | `registros/decisiones_pre_oe2.json` |
| H3 documentado antes de la evaluación | **Con salvedad**: declaración provisional publicada en GitHub a las 14:59:41, antes del inicio a las 15:00:40; el PDF firmado está pendiente | `registros/H3_declaracion_provisional.json`, `oe2/manifiestos/github_actividad_pushes_oe2.json` |
| Modelo oficial congelado y partición oficial reservada | Cumple: SHA verificados antes y después; 1 749 = partición congelada | `02`, `12`, `10` |
| AUC-ROC, sensibilidad y especificidad con IC 95 % | Cumple: 0,9998 (0,9996–1,0000); 0,9146 (0,8618–0,9485); 0,9994 (0,9964–0,9999) | `05`, `14` |
| Las métricas coinciden con las predicciones individuales | Cumple: 39/39 controles independientes | `10` |
| Sin optimización posterior basada en la prueba | Cumple: umbrales, modelo y partición sin cambios; evaluación única (`--verificar-unica`) | manifiesto y etiqueta `prueba-interna-evaluada` |
| Evidencias preservadas | Cumple: salidas brutas en el commit `4ccd6be`; recálculo de formato documentado (I-02) | `11`, `13` |

## Estado de los objetivos

| Objetivo | Estado inicial | Actividades | Evidencia | Estado final |
|---|---|---|---|---|
| OE1 | Ejecutado y verificado (auditoría pre-OE2) | Se conservaron los resultados | Tabla 35 y artefactos | Cumplido |
| OE2 | Implementado en parte, no ejecutado | Implementación, evaluación única y control de calidad | `oe2/`, `registros/*interna*` | **Análisis principal cumplido; H3 firmado pendiente** |
| OE3 | Pendiente | Fuera del alcance | No corresponde | Pendiente (autorizaciones y datos del HNERM) |
| OE4 | Pendiente | Fuera del alcance | No corresponde | Pendiente |

**Análisis secundarios cumplidos:**
- τ′, preespecificado en el registro de congelamiento;
- comparación de arquitecturas, descriptiva;
- TB latente;
- calibración;
- comparación con desarrollo.

**Grad-CAM de la prueba interna (paso 4.3):** se ejecutó el 01/12/2026 con autorización expresa, como análisis exploratorio. Son 75 mapas: 30 VP, 14 FN, 1 FP y 30 VN (`16_GradCAM_prueba_interna.md`). Falta que los tesistas clasifiquen la región dominante de cada mapa.

## Limitaciones y decisiones humanas pendientes

1. Archivar `registros/constancia_H3.pdf` (DEV-09).
2. Archivar el documento de exoneración ética y la declaración o registro de la revisión humana de duplicados. Hoy ambas se sostienen solo en lo declarado.
3. Independencia por paciente no verificable en TBX11K. Además, el rendimiento casi perfecto puede depender de rasgos de procedencia de TBX11K. Ninguna de las dos cosas invalida OE2, pero limita su interpretación.
4. Clasificar la región dominante de los 75 mapas Grad-CAM (`registros/gradcam_interna_indice.csv`). La carta del comité de ética sigue pendiente.
5. Revisar y aceptar los cambios del informe actualizado (`oe2/documentacion/Informe_de_Tesis_TB_HNERM_OE2.docx`, 97 cambios controlados sobre la versión de la auditoría con sus cambios aceptados; la revisión de los cambios de la auditoría sigue en `auditoria_pre_oe2/documentos/`).
