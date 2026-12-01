# Ficha descriptiva del conjunto TBX11K usado en la tesis (M13)

| Campo | Descripción |
|---|---|
| Nombre y referencia | TBX11K (Liu et al., 2024, *Revisiting Computer-Aided Tuberculosis Diagnosis*, IEEE TPAMI). Sitio oficial: https://mmcheng.net/tb |
| Licencia o uso | Uso académico no comercial (condiciones del sitio oficial). No se redistribuye |
| Obtención | Descargado por los tesistas (D-H1); extraído el 03/11/2026. El .zip no se conservó (D-H7). Integridad: manifiesto SHA-256 de 13 101 archivos (`registros/manifiesto_tbx11k.csv`, SHA global `b4be7e5d…`) |
| Imágenes con etiqueta pública | 8 400: entrenamiento oficial 6 600 y validación oficial 1 800. La prueba oficial (sin etiquetas públicas) no se usa |
| Formato | PNG, 512 × 512, RGB con contenido en grises; sin anotaciones superpuestas (las cajas están en `annotations/xml`) |
| Categorías publicadas | sana (3 800), enferma sin TB (3 800), TB activa (630), TB activa y latente (30), TB latente (139), TB sin anotación (1: `tb1199`) |
| Clase del estudio | 1 = activa o activa y latente; 0 = sana o enferma sin TB; excluidas: latente y sin anotación |
| Origen clínico | Hospitales de China según los autores; sin metadatos de equipo, edad, sexo ni identificador de paciente (`edad` y `sexo` vacíos en la ficha E) |
| Estándar de referencia | Etiquetas de TBX11K definidas por sus autores. **No es** el estándar bacteriológico con seguimiento de 60 días que se usará en el HNERM (O13) |
| Preprocesamiento del estudio | Escala de grises → 512 × 512 → 3 canales → normalización ImageNet; aumento solo en el entrenamiento (rotación ±10°, escala 0,9–1,1, traslación 5 %, brillo y contraste ±10 %, sin volteo) |
| Duplicados | pHash ≤ 5 → 2 840 candidatos; 193 pares confirmados; 190 negativas eliminadas (ver `05_Auditoria_de_datos.md`). La independencia por paciente no es verificable |
| Partición del estudio | Entrenamiento 5 056 (396 +), validación de desarrollo 1 265 (100 +), prueba interna 1 749 (164 +), latente interna 36; semilla 2026, SHA `6adf0ffd…` |
| Sesgos conocidos o posibles | Las clases difieren en estadísticas globales de imagen (AUC univariado de hasta 0,75): posible procedencia distinta por clase. Proporción de positivas de 8–9 %, que no representa la prevalencia de un servicio hospitalario |
| Usos no adecuados | Estimar la prevalencia; generalizar a la población peruana; sustituir la evaluación externa |
