# Plantilla prospectiva del diagrama de flujo STARD 2015: muestra hospitalaria (HNERM)

> **Estado (01/12/2026):** plantilla vacía. OE3 y OE4 **no se han ejecutado**: no hay autorización del CEI-USIL, del CEI-HNERM ni de la Gerencia del hospital, y no se ha accedido a ningún dato del HNERM. Todos los recuentos son `[PENDIENTE]` y solo se completarán con la base externa cerrada (hito H4) y sellada con SHA-256. **No se deben rellenar con valores estimados, ilustrativos ni de otros estudios.** Los escenarios de la Tabla 7 (informe#618-#621) son supuestos de tamaño de muestra, no recuentos.

Fundamento: STARD 2015, ítem 19 («Flow of participants, using a diagram»), y elementos relacionados 15, 16, 22 y 23 (Bossuyt et al., 2015, BMJ 351:h5527). Criterios: Tabla 5 (informe#606) y Tabla 6 (informe#612). Campos: ficha de extracción hospitalaria (Anexo G, informe#1208) y ficha de predicciones (Anexo H, informe#1216). Sustituye a la Figura 9 prevista (informe#631) cuando haya datos.

## 1. Datos de cabecera (completar antes de dibujar)

| Elemento | Valor |
|---|---|
| Periodo de extracción (fecha inicial y final) | [PENDIENTE: lo acuerdan el hospital y el tutor clínico] |
| Fuente de identificación de pacientes | Registro de laboratorio de micobacterias (informe#678) [PENDIENTE: confirmar con el hospital] |
| Fecha de cierre de la base externa y SHA-256 | [PENDIENTE] |
| Modelo y umbrales aplicados | `efficientnet_b0_1e-04_1` congelado; τ = 0,898767 (principal); τ′ = 0,051942 (secundario). No se modifican |
| Versión de las reglas de adjudicación (Tabla 6 y anexos aprobados) | [PENDIENTE] |

## 2. Estructura del diagrama (Mermaid)

```mermaid
flowchart TD
  A["Episodios registrados en el laboratorio con muestra respiratoria enviada para baciloscopia, cultivo o prueba molecular de M. tuberculosis en el periodo [PENDIENTE]<br/>episodios = [PENDIENTE]; pacientes = [PENDIENTE]"]
  A --> B["Pacientes únicos (primer episodio del periodo; regla de unidad)<br/>n = [PENDIENTE]"]
  B --> X1["Excluidos antes de la prueba índice: n = [PENDIENTE]<br/>• Edad < 15 años en la radiografía índice: [PENDIENTE]<br/>• Sin radiografía índice (sin radiografía frontal digital DICOM entre −30 y +7 días de la primera muestra): [PENDIENTE]<br/>• Tratamiento antituberculoso iniciado > 7 días antes de la radiografía índice: [PENDIENTE]<br/>• Radiografía índice no legible (archivo corrupto o sin píxeles): [PENDIENTE]<br/>• Otros motivos (especificar): [PENDIENTE]"]
  B --> C["Pacientes elegibles con radiografía índice<br/>n = [PENDIENTE]"]
  C --> X2["Sin resultado del modelo (fallo de lectura o conversión DICOM tras el cierre de la base)<br/>n = [PENDIENTE]"]
  C --> D["Con resultado del modelo (puntuación registrada en el Anexo H)<br/>n = [PENDIENTE]"]
  D --> X3["Sin estándar bacteriológico disponible (muestra enviada sin resultado registrado)<br/>n = [PENDIENTE]"]
  D --> X4["Estándar de referencia indeterminado (Tabla 6): n = [PENDIENTE]<br/>• Baciloscopia positiva sin cultivo ni prueba molecular: [PENDIENTE]<br/>• TB diagnosticada clínicamente sin confirmación bacteriológica: [PENDIENTE]<br/>• Estudio incompleto o solo baciloscopia negativa: [PENDIENTE]<br/>• Seguimiento < 60 días o no disponible (posibles negativos): [PENDIENTE]<br/>• Resultados contradictorios: [PENDIENTE]<br/>Clase predicha con τ: positiva [PENDIENTE] / negativa [PENDIENTE]"]
  D --> E["Incluidos en el análisis principal (resultado del modelo y referencia positiva o negativa)<br/>n = [PENDIENTE]"]
  E --> P["Referencia positiva<br/>n = [PENDIENTE]"]
  E --> N["Referencia negativa<br/>n = [PENDIENTE]"]
  P --> P1["Clase predicha positiva con τ (VP)<br/>n = [PENDIENTE]"]
  P --> P0["Clase predicha negativa con τ (FN)<br/>n = [PENDIENTE]"]
  N --> N1["Clase predicha positiva con τ (FP)<br/>n = [PENDIENTE]"]
  N --> N0["Clase predicha negativa con τ (VN)<br/>n = [PENDIENTE]"]
```

Notas de construcción:
- Un mismo paciente se cuenta en **un solo** motivo de exclusión, en el orden de la tabla anterior (el primero que cumpla), para que las cajas sumen el total.
- Los indeterminados y los que no tienen estándar bacteriológico no entran en el análisis principal, pero se informan con su clase predicha y se usan en los análisis de sensibilidad (Tabla 8, informe#696).
- Los 60 días de seguimiento forman parte de la definición de la clase negativa: un posible negativo sin seguimiento completo es indeterminado, no negativo.

## 3. Tablas que acompañan al diagrama

**Tabla A. Comprobación aritmética (debe cuadrar exactamente)**

| Relación | Valor |
|---|---|
| Pacientes de A (episodios repetidos del mismo paciente contados una vez) = B | [PENDIENTE] |
| B − excluidos (X1) = C | [PENDIENTE] |
| C − sin resultado del modelo (X2) = D | [PENDIENTE] |
| D − sin estándar (X3) − indeterminados (X4) = E | [PENDIENTE] |
| E = referencia positiva + referencia negativa | [PENDIENTE] |
| VP + FN = referencia positiva; FP + VN = referencia negativa | [PENDIENTE] |

**Tabla B. Tabla cruzada 2 × 2 con τ = 0,898767 (STARD 23)**

| | Referencia positiva | Referencia negativa | Total |
|---|---|---|---|
| Clase predicha positiva | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |
| Clase predicha negativa | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |
| Total | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |

**Tabla C. Tabla cruzada 2 × 2 con τ′ = 0,051942 (análisis secundario)**

| | Referencia positiva | Referencia negativa | Total |
|---|---|---|---|
| Clase predicha positiva | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |
| Clase predicha negativa | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |
| Total | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |

**Tabla D. Indeterminados y sin estándar, por clase predicha (análisis de sensibilidad)**

| Categoría | n | Predicha positiva con τ | Predicha negativa con τ |
|---|---|---|---|
| Sin estándar bacteriológico | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |
| Indeterminado: baciloscopia positiva aislada | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |
| Indeterminado: TB clínica sin confirmación | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |
| Indeterminado: estudio incompleto o solo baciloscopia negativa | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |
| Indeterminado: seguimiento < 60 días o no disponible | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |
| Indeterminado: resultados contradictorios | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |

## 4. Origen de cada recuento

| Caja | Campo o regla (Anexo G/H) |
|---|---|
| Edad < 15 | `edad` |
| Sin radiografía índice | `dias_radiografia_muestra` fuera de la ventana o sin DICOM |
| Tratamiento previo | `inicio_tratamiento` (días) |
| No legible | lectura con `src/datos/conversion_dicom.py` (comprobación sin calcular puntuaciones) |
| Referencia (positivo, negativo, indeterminado, sin estándar) | `resultados_bacteriologicos`, `inicio_tratamiento`, `referencia_extractor_1`, `referencia_extractor_2`, `referencia_final` |
| Clase predicha | `puntuacion`, `clase_predicha_tau`, `clase_predicha_tauY` y `sha256_modelo` igual al del registro de congelamiento |

Responsables del llenado: los tesistas, con verificación del asesor y del tutor clínico [PENDIENTE: designación]. Esta plantilla no constituye autorización ni resultado.
