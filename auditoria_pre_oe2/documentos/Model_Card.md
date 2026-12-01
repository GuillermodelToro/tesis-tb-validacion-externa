# Model Card: EfficientNet-B0 congelado para identificar radiografías de tórax compatibles con TB pulmonar activa (M12)

Estado al 01/12/2026: **modelo de investigación**. Solo se evaluó en la validación de desarrollo. Las evaluaciones de la prueba interna (OE2) y del hospital (OE3) **no se han realizado**.

## Identificación
| Campo | Valor |
|---|---|
| Ejecución | `efficientnet_b0_1e-04_1` (torchvision EfficientNet-B0, pesos IMAGENET1K_V1, salida única) |
| Parámetros | 4 008 829 |
| Archivo y SHA-256 | `modelo_congelado/principal.pt`, `d5889e4657ae65977120c7397f717a9e206ad639a750931cd3568bf9cb1b481e` |
| Congelamiento | 22/11/2026, 14:46 (−05:00); etiqueta `modelo-congelado` (commit 6ff61d7). H3 (comunicación al asesor) **pendiente** |
| Umbrales | τ = 0,898767 (principal); τ′ = 0,051942 (Youden, secundario). Regla: positiva si puntuación ≥ umbral |
| Entrada | Escala de grises → 512 × 512 (bilineal) → 3 canales → normalización ImageNet. DICOM: conversión congelada (`conversion_dicom.py`, SHA-256 `6101abc0…`) |
| Modo de inferencia del registro de umbrales | AMP (FP16) en GPU; puntuaciones con 6 decimales (ver EN-01) |
| Variantes | ONNX para la web (`principal_web.onnx`, SHA-256 `ea957893…`), reempaquetado sin cambiar los pesos |

## Uso previsto
- Investigación académica: estimar el rendimiento en la prueba interna de TBX11K (OE2) y, con autorización, en una muestra retrospectiva del HNERM (OE3).
- Salida: «compatible / no compatible con TB pulmonar activa» en una radiografía PA de adulto. **No diagnostica**: el diagnóstico requiere confirmación bacteriológica según la NTS N.° 200-MINSA/DGIESP-2023.

## Usos no permitidos
- Decisiones clínicas, cribado poblacional o triaje real de pacientes.
- Uso con pediatría, radiografías laterales, TC u otras modalidades.
- Presentar el prototipo (local o web) como dispositivo validado.
- Usar como evidencia de la ausencia de TB.
- Cargar datos identificables de pacientes en el prototipo web público.

## Datos de entrenamiento y validación
TBX11K (Liu et al., 2024), particiones públicas etiquetadas:
- entrenamiento: 5 056 imágenes (396 positivas);
- validación de desarrollo: 1 265 (100 positivas).

Las etiquetas son las de TBX11K, que no es un estándar bacteriológico del HNERM. No hay metadatos demográficos ni identificadores de paciente. Ver `ficha_TBX11K.md`.

## Rendimiento conocido (solo desarrollo; optimista por selección)
- AUC de la validación de desarrollo: 0,999863.
- Con τ: sens 0,90 y esp 1,00.
- Con τ′: sens 1,00 y esp 0,9906.

Estos datos se usaron para seleccionar la arquitectura, la tasa, la época y los umbrales, por lo que **no estiman el rendimiento fuera de la muestra**.

## Riesgos y limitaciones
1. Efecto techo y optimismo de selección (O24, O31).
2. τ en el borde: con la precisión completa, la sens de desarrollo es 0,89 (EN-01).
3. Fragilidad ante perturbaciones fuera de distribución (oclusiones artificiales, ruido). AMP puede producir NaN con entradas anómalas (NUEVO-06).
4. Posible asociación procedencia–clase en TBX11K, porque las clases difieren en propiedades globales de imagen (A-05).
5. Independencia por paciente no verificable. Hay duplicados residuales no adjudicados (DEV-01).
6. La distribución, los equipos y el estándar de referencia del HNERM difieren de TBX11K, así que el rendimiento puede variar. **Una sola institución no generaliza a todo el Perú.**
7. VPP y VPN dependen de la proporción de positivos.
8. Grad-CAM es ilustrativo: no demuestra la localización de lesiones ni descarta atajos.

## Prototipo web
- La inferencia se ejecuta en el navegador; las imágenes no se envían a ningún servidor. Revisión del código: solo hay descargas GET del mismo origen (ejemplos y modelo cifrado) y no hay peticiones POST.
- El modelo se publica cifrado con AES-256-GCM y la clave viaja en el fragmento del enlace.
- **El cifrado no impide extraer los pesos:** quien tenga el enlace puede descifrarlos, y la copia descifrada queda en el IndexedDB del navegador.
- Las pruebas funcionales no acreditan exactitud clínica.

## Contacto y versión
Tesistas: William J. Pinedo Millones y Jair F. Saavedra García (USIL). Asesor: Mg. Juan Orlando Salazar Campos. Repositorio privado `tesis-tb-validacion-externa`.
