# Notas de la ficha de auditoría de TBX11K (Anexo E)

Generada por `python -m src.datos.auditoria` el 03/11/2026 01:34.

- **edad, sexo:** vacíos. TBX11K no publica metadatos demográficos (README del conjunto; Liu et al., 2024).
- **categoria_publicada:** `sana` y `enferma_sin_tb` salen de la carpeta (`health`, `sick`). En `tb` salen de las cajas de `annotations/xml`: solo `ActiveTuberculosis` → `activa`; solo `ObsoletePulmonaryTuberculosis` → `latente`; ambas → `activa_y_latente`.
- **tb_sin_anotacion (D-H5):** `tb1199` (entrenamiento oficial) está en `tb` sin cajas, ni en el XML ni en el JSON. Se registra como excluida. Por eso hay 103 latentes observadas frente a 104 esperadas en la Tabla 3. No cambia los elegibles (6 496 / 496).
- **Latente de la validación oficial:** se conserva como subconjunto `latente_interna` para el análisis descriptivo del OE2 (paso 4.2).
- **ancho, alto, canales:** se completan en el paso 1.3. **phash, grupo_duplicado, decision:** en el paso 1.4. **particion_estudio:** en el paso 1.5. **incluida** es provisional (clase ≠ excluida) hasta el paso 1.4.
- **Duplicados (paso 1.4, D-H4 v1.4 y D-H9):**
  - La misma imagen se detecta de forma exhaustiva: 126 pares por SHA-256 y 29 por SSIM alineada ≥ 0,99, ambos con pHash ≤ 5.
  - El mismo paciente en dos radiografías distintas también cuenta como duplicado, pero su detección es de **mejor esfuerzo**. TBX11K no publica identificadores de paciente, y solo se revisaron a ojo los 100 pares más parecidos después de los idénticos. Pueden quedar pacientes repetidos sin detectar; es una limitación declarada.
