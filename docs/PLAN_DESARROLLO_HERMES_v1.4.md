# Plan de desarrollo técnico (v1.4) — Fases 2 a 4 de CRISP-DM + prototipo (sin datos del HNERM)
Proyecto: tesis «Desarrollo de un modelo de aprendizaje profundo basado en CNN para identificar radiografías de tórax compatibles con tuberculosis pulmonar activa y su validación externa retrospectiva en el HNERM, Lima» (USIL).
Ejecutor: **Hermes Agent**, paso a paso. Hermes no puede hacer preguntas a mitad de un paso: cada paso trae todas sus decisiones tomadas. Si algo no coincide con lo escrito, Hermes **se detiene y lo reporta**; no improvisa.
Fuente de verdad: `Informe_de_Tesis_TB_HNERM.docx` (31/10/2026): Tabla 3 (mapeo), Tabla 9 (protocolo), Cap. III (preprocesamiento y análisis) y Cap. IV (estructura del repositorio).
Estado: **v1.4, aprobada por los tesistas el 03/11/2026** (la v1.3 se conserva en `docs/`). Las decisiones D-H1 a D-H4 y D-I1 a D-I5 están respondidas. Los cambios respecto de la v1.2 se resumen al final (sección «Cambios v1.3»).

**Entorno de ejecución (D-I1, v1.3):**
- PC Windows 11 con RTX 3060 (12 GB) y Hermes corriendo **directamente en Windows** (sin WSL).
- El repositorio va en `C:\Users\USUARIO\Documents\pfc2\tesis-tb-validacion-externa` (D-I2) y es privado en GitHub (D-I3).
- Los procesos del DataLoader se crean con *spawn*: todo script ejecutable usa `if __name__ == "__main__":`, `num_workers` se fija en `configs/entrenamiento.yaml` y cada worker recibe su semilla con `worker_init_fn`.
- Respaldo (D-I5): solo `registros/` y `entorno/` se copian a una carpeta privada de Google Drive. Nunca imágenes, pesos ni datos del HNERM.

---

## 0. Reglas que Hermes debe cumplir siempre

1. **Nunca usar, pedir ni descargar datos del HNERM.** Este plan termina antes de la Fase 5 de CRISP-DM. Para probar el pipeline DICOM solo se usan los archivos DICOM de prueba que trae pydicom (`pydicom.data`).
2. **La prueba interna (validación oficial de TBX11K, 1 764 imágenes) no se toca hasta el paso 4.2.** No se usa para elegir, ajustar ni decidir nada. Ningún script anterior al 4.2 puede leerla, salvo la auditoría (1.2–1.3) y los duplicados (1.4), que hacen solo **lectura de integridad**: etiquetas, dimensiones, que el archivo decodifique, SHA-256 y pHash. Ningún modelo ni estadístico de píxeles se calcula sobre ella antes del 4.2.
3. Todos los parámetros van en `configs/*.yaml`, nunca escritos en el código. Las semillas son: partición 2026, entrenamiento 1, 2 y 3, y bootstrap 2027.
4. Cada paso termina con su comando de verificación en verde y un commit Git con el mensaje `paso X.Y: <título>`.
5. Los hitos llevan etiqueta Git: `particion-congelada`, `modelo-congelado`, `prueba-interna-evaluada`.
6. Si cualquier recuento difiere de la Tabla 3, Hermes **lo registra en la ficha de auditoría y se detiene**. No "corrige" los datos.
7. No se inventan resultados. Las cifras salen solo de los CSV que se generan.

---

## Fases

### Fase 0 — Entorno y repositorio
Verificado cuando: `python entorno/verificar_entorno.py` imprime que la GPU está disponible (RTX 3060) y `pytest -q` corre en verde (aunque haya 0 pruebas).

#### Paso 0.1: Crear el repositorio y su estructura (Tamaño: S)
- Criterios de aceptación:
  - Existe la estructura del Cap. IV: `configs/`, `src/datos/`, `src/modelos/`, `src/evaluacion/`, `src/prototipo/`, `tests/`, `registros/`, `entorno/`.
  - Existen `README.md`, `.gitignore` y `pyproject.toml`. El `.gitignore` excluye `data/`, `runs/` y `*.pt`.
- **D-H3 (respondida):** el repositorio va en **GitHub privado**. Los tesistas crean el repositorio y autentican `gh` en WSL; Hermes solo hace push. El `.gitignore` también excluye `modelo_congelado/` y `registros/duplicados_mosaicos/`.
- Verificación: `git log --oneline | head -1 && git remote -v && tree -L 2`
- Archivos: todo el esqueleto.
- Bloqueado por: ninguno.

#### Paso 0.2: Instalar el entorno con versiones fijadas (Tamaño: S)
- Criterios de aceptación:
  - Entorno virtual con `uv` en WSL2, con Python 3.13.x y las versiones de la línea base del Cap. IV: torch 2.14.1 + torchvision 0.29.1 (wheel CUDA compatible con la RTX 3060), numpy 2.5.3, scipy 1.18.1, scikit-learn 1.9.1, statsmodels 0.15.0, pandas 3.0.6, pydicom 3.0.2, Pillow 12.3.0, ImageHash 4.3.2, grad-cam 1.5.7, matplotlib 3.11.2, gradio 6.29.0, pyyaml y pytest.
  - Existe `entorno/informe_entorno.md` con el SO, el driver NVIDIA, la versión de CUDA, la salida de `torch.cuda.get_device_name(0)` y cualquier versión que haya tenido que cambiarse y por qué.
- Verificación: `nvidia-smi` dentro de WSL y `python entorno/verificar_entorno.py`. Comprueba `cuda.is_available()`, una multiplicación de matrices en la GPU y las versiones.
- Archivos: `entorno/requirements.txt`, `entorno/verificar_entorno.py`, `entorno/informe_entorno.md`.
- Bloqueado por: 0.1.
- Nota: el `requirements.lock` definitivo, con su SHA-256, se sella en el paso 3.3.

---

### Fase 1 — Comprensión y preparación de TBX11K (CRISP-DM Fase 2)
Verificado cuando: existen la ficha de auditoría (Anexo E) y la partición congelada, con **cero duplicados confirmados entre particiones** (hito H2).

#### Paso 1.1: Obtener TBX11K (Tamaño: XS)
- Criterios de aceptación:
  - El conjunto está en `data/raw/TBX11K/` con sus listas oficiales de entrenamiento y validación.
  - Se calculan y guardan el SHA-256 del archivo descargado y la fecha de descarga.
- Verificación: `python -m src.datos.verificar_descarga`
- Archivos: `src/datos/verificar_descarga.py`, `registros/descarga_tbx11k.json`.
- Bloqueado por: 0.2.
- **D-H1 (respondida): los tesistas descargan a mano** el .zip oficial desde https://mmcheng.net/tb y lo copian a `data/raw/`. Hermes no lo descarga.
- **Paso humano:** el zip debe estar en `data/raw/`. Hermes se detiene hasta que el archivo exista.
- **D-H6 (respondida 03/11/2026):** los tesistas entregaron el conjunto ya extraído en `Documents\pfc2\TBX11K\TBX11K`. Hermes lo **copia** a `data/raw/TBX11K` y deja el original como respaldo.
- **D-H7 (respondida 03/11/2026):** el .zip no se conservó. En lugar de su SHA-256 se registra `registros/manifiesto_tbx11k.csv` (ruta, bytes y SHA-256 de cada archivo) y el SHA-256 global del manifiesto en `registros/descarga_tbx11k.json`. Las corridas siguientes de `verificar_descarga` fallan si cambia cualquier archivo.

#### Paso 1.2: Mapear clases (Tamaño: S)
- Criterios de aceptación:
  - Se genera `registros/ficha_auditoria_tbx11k.csv` con **todos los campos de la Tabla 23 (Anexo E)**: `id_imagen, particion_oficial, categoria_publicada, clase_estudio, particion_estudio, edad, sexo, ancho, alto, canales, sha256, phash, grupo_duplicado, decision, incluida`.
  - Los campos que todavía no se conocen (partición del estudio, duplicados) se completan en los pasos 1.4 y 1.5.
  - Edad y sexo se dejan vacíos si TBX11K no los publica, y eso se anota en la ficha.
- La categoría de cada imagen se obtiene así:
  - de la carpeta: `health` es sana, `sick` es enferma sin TB y `tb` es tuberculosis;
  - en las imágenes `tb`, de las etiquetas de las cajas de anotación:
    - solo cajas de TB activa → **activa**;
    - solo cajas de TB latente u obsoleta → **latente**;
    - cajas de los dos tipos → **activa y latente**.
  - Si la estructura del zip no permite aplicar esta regla, Hermes **se detiene** y reporta qué estructura encontró.
  - El mapeo sigue la Tabla 3:
    - Sana y Enferma sin TB → **0**.
    - TB activa y TB activa + latente → **1**.
    - TB latente sola → **excluida** del entrenamiento y de las métricas principales, pero se registra. Las 36 imágenes latentes de la validación oficial se conservan como el subconjunto `latente_interna` para el análisis descriptivo del OE2 (paso 4.2).
    - La prueba oficial no se usa.
  - **D-H5 (respondida 03/11/2026):** `tb/tb1199.png` (entrenamiento oficial) está en la carpeta `tb` pero no tiene cajas de anotación, ni en el XML ni en el JSON. Se registra con `categoria_publicada = tb_sin_anotacion` y `clase_estudio = excluida`. La diferencia con la Tabla 3 (103 latentes observadas frente a 104 esperadas) se documenta en la ficha E. Los elegibles no cambian: 6 496, con 496 positivas.
- Verificación: `pytest tests/test_mapeo.py`. Comprueba que cada categoría va a su clase y que no se pierden filas.
- Archivos: `src/datos/auditoria.py`, `configs/datos.yaml` (tabla de mapeo), `tests/test_mapeo.py`.
- Bloqueado por: 1.1.

#### Paso 1.3: Auditar los recuentos (Tamaño: S)
- Criterios de aceptación:
  - Se escribe `registros/auditoria_recuentos.json` y se **completan** en la ficha E (creada en 1.2) los campos `ancho, alto, canales`. El JSON compara los recuentos observados con los esperados de la Tabla 3: entrenamiento 6 496 elegibles (496 positivas) y validación 1 764 elegibles (164 positivas).
  - También se verifica que todas las imágenes miden 512 × 512 y que ninguna está corrupta.
  - Si hay diferencias, se registran y Hermes **se detiene** (regla 6).
- Verificación: `python -m src.datos.auditoria --check`. Devuelve código 0 solo si no hay diferencias.
- Archivos: `src/datos/auditoria.py`.
- Bloqueado por: 1.2.

#### Paso 1.4: Detectar duplicados (Tamaño: M)
- Criterios de aceptación:
  - Se buscan duplicados exactos (SHA-256) y casi duplicados (pHash con distancia de Hamming ≤ 5) en todo el conjunto elegible, dentro de cada partición y entre particiones.
  - Se genera `registros/duplicados_candidatos.csv`, con un mosaico PNG por par en `registros/duplicados_mosaicos/`.
  - Regla de resolución:
    - Si el par cruza entrenamiento oficial ↔ validación oficial, se elimina la copia del **entrenamiento**. La prueba interna no se altera.
    - Si el par está dentro de una misma partición, se conserva la imagen de menor `id`.
  - Solo se eliminan los pares **confirmados** (ver D-H4).
- Verificación: `pytest tests/test_duplicados.py`. Usa imágenes sintéticas: una copia exacta y una ligeramente modificada deben detectarse, y dos imágenes distintas no.
- Archivos: `src/datos/duplicados.py`, `tests/test_duplicados.py`.
- Bloqueado por: 1.3.
- **D-H8 (respondida 03/11/2026):** la regla «misma partición: se conserva el menor id» también se aplica **dentro de la validación oficial**. La prueba interna puede quedar por debajo de 1 764 imágenes (hay 8 pares repetidos, todos `enferma_sin_tb`). Las 164 positivas no cambian. La diferencia se documenta en la ficha E y en `duplicados_resumen.json`.
- **D-H4 v1.4 (respondida 03/11/2026), reemplaza la confirmación manual de los 2 714 casi duplicados.** La 64-bit pHash da muchos falsos positivos en radiografías de tórax. Ahora `src/datos/revision_duplicados.py` hace lo siguiente:
  1. Calcula la SSIM tras alinear el par e igualar brillo y contraste.
  2. Si SSIM ≥ 0,99, marca `si` automático: es la misma imagen recodificada (29 pares).
  3. Hermes revisa a ojo los 100 pares siguientes y deja su sugerencia (si/dudoso/no) en `registros/sugerencias_hermes.csv`. **Un tesista valida** los si y dudoso (38 pares), y los «no» de Hermes quedan en `no`.
  4. El resto (2 585 pares) queda en `no` por esta regla escrita.
- **D-H10 (respondida 03/11/2026):** los tesistas deciden que todo par marcado «dudoso» o «si» por Hermes se confirma como duplicado (criterio conservador contra la fuga). Los 38 pares quedan con `confirmado = si` y `origen_decision = tesista_D-H10`. Resultado de `--aplicar`: 193 pares confirmados, 178 grupos y 190 imágenes eliminadas (175 de entrenamiento y 15 de validación, todas `sana` o `enferma_sin_tb`). Quedan elegibles: entrenamiento 6 321 (496 positivas) y prueba interna 1 749 (164 positivas). Ningún grupo conserva más de una imagen.
- **D-H9 (respondida 03/11/2026):** dos radiografías distintas del **mismo paciente** también cuentan como duplicado y se resuelven con la misma regla. Su detección es de **mejor esfuerzo**: TBX11K no publica identificadores de paciente, y la lista de candidatos solo cubre los pares con pHash ≤ 5. Ese límite se documenta en la ficha E y coincide con la limitación «Información limitada de TBX11K» del informe. El hito H2 se lee como «cero duplicados confirmados entre particiones» con esta definición operativa.
- **D-H4 (respondida): un tesista confirma a ojo.** Hermes genera `duplicados_candidatos.csv` con la columna `confirmado` vacía y **se detiene**. El tesista revisa los mosaicos y llena la columna con `si` o `no`. Hermes continúa cuando no quede ninguna celda vacía. Los duplicados exactos por SHA-256 se confirman solos.

#### Paso 1.5: Partición de desarrollo y congelamiento (Tamaño: S)
- Criterios de aceptación:
  - El entrenamiento oficial elegible, ya sin duplicados, se divide 80/20 estratificado por **categoría publicada**, con la semilla 2026. Resultado esperado: unas 5 196 imágenes de entrenamiento (unas 396 positivas) y unas 1 300 de ajuste y selección (unas 100 positivas).
  - La validación oficial queda como `prueba_interna`.
  - Se genera `registros/particion.csv` (`id, conjunto`) con su SHA-256 en `registros/hashes.txt`.
- Verificación: `pytest tests/test_particion.py`. Comprueba:
  - determinismo: dos corridas dan un SHA idéntico;
  - que no hay ids compartidos entre conjuntos;
  - que no hay pHash ≤ 5 entre conjuntos;
  - las proporciones de cada clase con un margen de ±1 %.
- Archivos: `src/datos/particion.py`, `configs/datos.yaml`.
- Bloqueado por: 1.4.
- **Hito H2:** etiqueta Git `particion-congelada`.
- **Nota v1.4 (paso 1.5):** el criterio de prueba «sin pHash ≤ 5 entre conjuntos» se lee como «sin pares **confirmados** entre conjuntos». Con la 64-bit pHash hay miles de pares ≤ 5 que son pacientes distintos (D-H4 v1.4).
- **Resultado (21/11/2026):** entrenamiento 5 056 (396 positivas), validación de desarrollo 1 265 (100), prueba interna 1 749 (164) y latente interna 36. SHA-256 de `particion.csv`: `6adf0ffd1a0e35a8ce8ce496c4041573790a87379b9858f42b6b7ca5478eee16`.

---

### Fase 2 — Modelado (CRISP-DM Fase 3, OE1)
Verificado cuando: las 27 ejecuciones están completas y la ficha de entrenamiento (Anexo F) tiene 27 filas.

#### Paso 2.1: Preprocesamiento y cargador de datos (Tamaño: S)
- Criterios de aceptación:
  - Preprocesamiento:
    - escala de grises replicada en 3 canales, 512 × 512, normalización de ImageNet;
    - aumento de datos **solo en el entrenamiento**: rotación ±10°, escala de 0,9 a 1,1, traslación del 5 % y brillo y contraste ±10 %, **sin volteo**.
  - Muestreo ponderado con reemplazo para equilibrar las clases en el entrenamiento.
  - El cargador **se niega** a abrir `prueba_interna` si no recibe la bandera `--permitir-prueba-interna`.
- Verificación: `pytest tests/test_preprocesamiento.py`. Comprueba la forma del tensor (3, 512, 512), que la validación no se aumenta, que el muestreador queda balanceado (aprox. 50/50 en 10 000 muestras) y el bloqueo de la prueba interna.
- Archivos: `src/datos/preprocesamiento.py`, `tests/test_preprocesamiento.py`.
- Bloqueado por: 1.5.

#### Paso 2.2: Script de entrenamiento y ejecución piloto (Tamaño: M)
- Criterios de aceptación:
  - `src/modelos/entrenar.py --arq {resnet50,densenet121,efficientnet_b0} --lr {1e-4,3e-4,1e-3} --semilla {1,2,3}` implementa:
    - pesos `IMAGENET1K_V1` de torchvision y capa final con una sola salida;
    - BCEWithLogits, AdamW con decaimiento de pesos de 1e-4, lotes de 16 y precisión mixta (AMP);
    - decaimiento coseno de la tasa de aprendizaje;
    - máximo de 30 épocas y parada temprana con paciencia de 5 sobre el AUC de validación, conservando la mejor época.
  - Para la reproducibilidad se fijan las semillas de `random`, `numpy` y `torch` (también CUDA) y del `worker_init_fn`, y se activan `torch.backends.cudnn.benchmark=False`, `torch.backends.cudnn.deterministic=True`, `torch.use_deterministic_algorithms(True, warn_only=True)` y la variable `CUBLAS_WORKSPACE_CONFIG=:4096:8`. Las advertencias de operaciones no deterministas se registran en el informe del entorno, donde también se anota que el resultado en la GPU puede no ser idéntico bit a bit.
  - `sens_con_esp70` es la **mayor sensibilidad** entre todos los umbrales cuya especificidad de validación sea ≥ 0,70.
  - Al terminar, cada ejecución guarda `runs/<arq>_<lr>_<semilla>/` con `mejor.pt`, `historial.csv` y `pred_validacion.csv` (`id, y, score`).
  - Además, `--piloto` corre una ejecución de 1 época con 200 imágenes. Esa ejecución **no cuenta** dentro de las 27 y se borra.
- Verificación: `python -m src.modelos.entrenar --piloto`. Termina sin errores, con un AUC calculado y un tiempo por época medido. Ese tiempo sirve para estimar la duración total y se escribe en `registros/estimacion_tiempo.md`.
- Archivos: `src/modelos/entrenar.py`, `configs/entrenamiento.yaml`.
- Bloqueado por: 2.1.
- Si hay falta de memoria (OOM) con lotes de 16 en la RTX 3060, Hermes **no cambia el tamaño de lote** por su cuenta. Usa acumulación de gradiente (2 × 8, que equivale a 16) y lo registra en el informe del entorno.

#### Paso 2.3: Las 27 ejecuciones (Tamaño: M; corrida larga)
- Criterios de aceptación:
  - Las 27 combinaciones (3 arquitecturas × 3 tasas × 3 semillas) se completan con `src/modelos/lanzar_rejilla.py`.
  - El lanzador se puede reanudar: si una ejecución ya tiene `mejor.pt` y la marca `COMPLETO`, la salta.
  - Se genera `registros/ficha_entrenamiento.csv` con **todos los campos de la Tabla 24 (Anexo F)**: `id_ejecucion, arquitectura, tasa_aprendizaje, semilla, epoca_mejor, epocas_totales, auc_validacion, sens_con_esp70, parametros, tiempo_entrenamiento, sha256_pesos, commit, seleccionada`. La columna `seleccionada` se completa en el paso 3.1.
  - **Paso humano previo:** los tesistas desactivan la suspensión y la hibernación de Windows mientras dure la corrida. Si la corrida se corta, el lanzador la retoma sin perder lo ya terminado.
- Verificación: `python -m src.modelos.lanzar_rejilla --estado`. Debe informar 27/27 COMPLETO.
- Archivos: `src/modelos/lanzar_rejilla.py`.
- Bloqueado por: 2.2.
- Las 27 ejecuciones deben correr en **un único entorno**. Si alguna tiene que pasar a Colab, se repite la serie completa allí (Tabla 9).

---

### Fase 3 — Selección y congelamiento (CRISP-DM Fase 3–4, OE1)
Verificado cuando: existe `registros/registro_congelamiento.json`, firmado con SHA-256 y enviado al asesor (hito H3).

#### Paso 3.1: Aplicar la regla de selección (Tamaño: S)
- Criterios de aceptación: `src/modelos/seleccionar.py` implementa la regla de la Tabla 9 tal cual:
  1. Para cada arquitectura, se toma la tasa con mayor AUC medio de validación en sus 3 semillas.
  2. Entre arquitecturas, se elige la de mayor AUC medio.
  3. Si la diferencia entre las dos primeras es menor que 0,005, gana la de mayor sensibilidad media con especificidad ≥ 0,70. Si esa diferencia también es menor que 0,01, gana la de menos parámetros.
  4. Como modelo final se toma la semilla cuyo AUC es la **mediana** de la configuración elegida.
  - A las **otras dos arquitecturas** se les aplican los criterios (1) y (4): mejor tasa y semilla mediana. El resultado son los modelos «secundarios» del OE2. Se congelan junto al principal, pero no cambian la selección.
  - El script escribe `registros/seleccion.json` con la traza de cada paso de la regla.
- Verificación: `pytest tests/test_seleccion.py`. Prueba tres casos sintéticos: un ganador claro, un empate resuelto por la sensibilidad y un empate resuelto por los parámetros.
- Archivos: `src/modelos/seleccionar.py`, `configs/seleccion.yaml`.
- Bloqueado por: 2.3.

#### Paso 3.2: Fijar los umbrales τ y τ′ (Tamaño: XS)
- Criterios de aceptación:
  - τ es el **mayor** umbral con sensibilidad ≥ 0,90 en las predicciones de validación del modelo elegido.
  - τ′ es el umbral de Youden en esa misma validación.
  - Se registran la sensibilidad y la especificidad de validación de cada uno. Se informa la especificidad con τ aunque sea menor que 0,70.
- Verificación: `pytest tests/test_umbrales.py`, con un caso de resultado conocido.
- Archivos: `src/modelos/umbrales.py`.
- Bloqueado por: 3.1.

#### Paso 3.3: Congelar el modelo (Tamaño: S)
- Criterios de aceptación:
  - `registros/registro_congelamiento.json` cubre la **Tabla 25 (Anexo F)**: la fecha, la hora y los **responsables** (los dos tesistas); el commit de **preprocesamiento y conversión DICOM** con sus parámetros; los SHA-256 de los dos modelos secundarios. Además incluye: arquitectura, lr, semilla, SHA-256 de `mejor.pt`, τ, τ′, la configuración de preprocesamiento, el commit de Git, el SHA-256 de `requirements.lock` (`pip freeze` en ese momento) y la fecha y hora.
  - Los pesos congelados se copian a `modelo_congelado/` en modo de solo lectura.
- Verificación: `python -m src.modelos.congelar --verificar`. Recalcula los SHA y compara.
- Archivos: `src/modelos/congelar.py`, `entorno/requirements.lock`.
- Bloqueado por: 3.2 y **5.1**. El registro de congelamiento exige que el código de conversión DICOM ya esté terminado y fijado.
- **Hito H3:**
  - Etiqueta Git `modelo-congelado`.
  - **Paso humano:** los tesistas envían el `registro_congelamiento.json` al asesor por correo y guardan la constancia del envío en `registros/constancia_H3.pdf`.
  - Hermes **se detiene aquí** hasta que exista ese archivo.

---

### Fase 4 — Evaluación interna (OE2)
Verificado cuando: existen `registros/resultados_internos.csv` con los IC 95 % y la etiqueta `prueba-interna-evaluada`.

#### Paso 4.1: Módulo de métricas y validación de los métodos (Tamaño: M)
- Criterios de aceptación: `src/evaluacion/` incluye:
  - `metricas.py`: sensibilidad, especificidad, VPP, VPN, F1 y Brier, con IC de Wilson.
  - `delong.py`: AUC con su varianza e IC por DeLong (1988), más la **prueba de DeLong pareada** para comparar dos AUC sobre las mismas imágenes (análisis secundario del OE2).
  - `metricas.py` también calcula la **exactitud** y la **matriz de confusión**.
  - `bootstrap.py`: 2 000 remuestreos estratificados por clase, semilla 2027, para el AUC-PR y las medidas sin fórmula cerrada.
  - `calibracion.py`: intercepto y pendiente de calibración, y curva de calibración.
  - `contrastes.py` queda escrito y probado, pero **no se ejecuta**, porque HE1 y HE2 necesitan los datos del HNERM.
- Verificación: `pytest tests/test_metricas.py tests/test_delong.py`. Compara contra valores de referencia conocidos, por ejemplo el AUC y la varianza de DeLong frente a `sklearn` y un ejemplo publicado.
- Archivos: `src/evaluacion/*.py`, `tests/`.
- Bloqueado por: 1.5. Se puede hacer en paralelo con la Fase 2.

#### Paso 4.2: Evaluación única de la prueba interna (Tamaño: S)
- Criterios de aceptación:
  - Se corre **una sola vez** `src/evaluacion/inferencia.py --permitir-prueba-interna` con el modelo congelado, después de verificar sus SHA.
  - La misma corrida única puntúa también:
    - los dos modelos secundarios, para informar sus diferencias pareadas de AUC frente al modelo seleccionado, sin cambiar la selección;
    - el subconjunto `latente_interna`, para informar la **proporción de imágenes con solo TB latente clasificadas como positivas** con τ.
  - Se generan `registros/ficha_predicciones_interna.csv`, con **los campos de la Tabla 27 (Anexo H)**: `id, ambito, modelo, sha256_modelo, clase_referencia, puntuacion, clase_predicha_tau, clase_predicha_tauY, ruta_gradcam, fecha_inferencia`, y `registros/resultados_internos.csv`, con el AUC-ROC (DeLong), la sensibilidad y especificidad con τ y τ′, el AUC-PR, el VPP, el VPN, el F1, la exactitud, la matriz de confusión, el Brier y la calibración, cada uno con su IC 95 % cuando corresponde. También se generan `registros/secundario_arquitecturas.csv` y `registros/latente_interna.csv`.
  - También se generan la curva ROC, la curva PR y la curva de calibración en PNG.
- Verificación: `python -m src.evaluacion.inferencia --verificar-unica`. Falla si ya existía una evaluación interna anterior con otro SHA de modelo.
- Archivos: `src/evaluacion/inferencia.py`.
- Bloqueado por: 3.3 (con la constancia H3) y 4.1.
- Etiqueta Git: `prueba-interna-evaluada`.

#### Paso 4.3: Grad-CAM sobre la prueba interna (Tamaño: S)
- Criterios de aceptación:
  - Con la misma regla que la Tabla 7 aplica al hospital, se toman al azar **hasta 30 imágenes por cada celda** de la matriz de confusión (semilla 2027) y se generan sus mapas Grad-CAM en `registros/gradcam_interna/`.
  - En la ficha H se completa `ruta_gradcam`.
  - La región dominante (campos pulmonares, mediastino, bordes o dispositivos y marcas) **la clasifican los tesistas**, no Hermes.
- Verificación: un PNG por cada fila marcada y un índice CSV.
- Archivos: `src/evaluacion/gradcam.py`.
- Bloqueado por: 4.2.

---

### Fase 5 — Código para la fase hospitalaria y prototipo (sin datos reales)
Verificado cuando: las pruebas DICOM pasan con los archivos de ejemplo de pydicom y el prototipo funciona en local.

#### Paso 5.1: Conversión y desidentificación de DICOM (Tamaño: M)
- Criterios de aceptación:
  - `conversion_dicom.py`, según el Cap. III, aplica:
    - la tabla de transformación de la modalidad y la de visualización (VOI) cuando existan;
    - la inversión de la escala si la imagen es MONOCHROME1;
    - el paso a 8 bits, el relleno hasta un cuadrado y el redimensionamiento a 512 bilineal.
  - `desidentificacion.py` elimina o reemplaza los identificadores directos de los metadatos y deja una bitácora de los cambios. El texto incrustado se marca para revisión visual.
- Verificación: `pytest tests/test_dicom.py`. Usa solo los archivos de `pydicom.data`:
  - la salida mide 512 × 512 y es uint8;
  - una imagen MONOCHROME1 queda invertida;
  - después de la desidentificación no quedan PatientName, PatientID ni BirthDate.
- Archivos: `src/datos/conversion_dicom.py`, `src/datos/desidentificacion.py`.
- Bloqueado por: 0.2. Se hace en paralelo con las Fases 1 y 2 (semanas 3–7 del calendario de `PLAN_IMPLEMENTACION_v1.0.md`) y **debe estar terminado antes del 3.3**.

#### Paso 5.2: Prototipo demostrativo en Gradio (Tamaño: S)
- Criterios de aceptación:
  - Interfaz local que carga `modelo_congelado/` y recibe un PNG o DICOM desidentificado.
  - Muestra la puntuación, la clase según τ y el mapa Grad-CAM.
  - Tiene un aviso permanente: «Herramienta de investigación. No emite diagnósticos».
  - Solo escucha en `127.0.0.1`.
- Verificación: `python -m src.prototipo.app --autotest`. Arranca, procesa una imagen de la prueba interna ya evaluada y termina con código 0.
- **Nota v1.4 (22/11/2026):** a pedido de los tesistas, que necesitan presentar un prototipo funcional, el 5.2 se hizo antes del 4.2. Mientras la prueba interna no esté evaluada, la autoprueba y los ejemplos usan imágenes de la **validación de desarrollo**, que el modelo ya vio durante la selección, más un DICOM de `pydicom.data`. Así no se toca la prueba interna (regla 2).
- Archivos: `src/prototipo/app.py`.
- Bloqueado por: 3.3.

---

## Registro de decisiones
| Decisión | Opción elegida | Por qué |
| --- | --- | --- |
| Alcance | Fases 0–5 de este plan; se detiene antes de cualquier dato del HNERM | Regla R-03: sin aprobación del CEI-USIL, del CEI-HNERM y de la Gerencia no se tocan datos del hospital |
| Protocolo | Tabla 9 del informe, tal cual | El protocolo está preestablecido; cambiarlo ahora debilita la validez |
| Duplicados entre particiones | Se elimina la copia del entrenamiento | Mantiene intacta la prueba interna, cuyo tamaño figura en el informe |
| OOM con lote de 16 | Acumulación de gradiente 2 × 8 | Conserva el lote efectivo de la Tabla 9 |
| H3 | Paso humano bloqueante antes de evaluar la prueba interna | Asegura que el congelamiento se compartió con el asesor antes de evaluar (Tabla 8, H3) |
| HE1/HE2 | Código escrito y probado, sin ejecutar | Necesitan los datos del hospital |

## Pendiente de definir
- Fases 5–7 de CRISP-DM (muestra del HNERM, evaluación externa, cierre): **falta información**. Se planificarán cuando lleguen las aprobaciones y el coinvestigador confirme las pruebas, las ventanas y el periodo de extracción.

## Siempre / Nunca
- Siempre:
  - configuración en YAML;
  - pruebas antes del commit;
  - un commit por paso;
  - detenerse ante cualquier diferencia con el informe.
- Nunca:
  - datos del HNERM;
  - usar la prueba interna antes de 4.2;
  - cambiar hiperparámetros, el espacio de búsqueda o la regla de selección;
  - reentrenar después de 3.3;
  - subir datos o pesos a un repositorio público;
  - escribir resultados en el informe de tesis (eso lo hacen los tesistas).

## Progreso
| Fase | Estado |
| --- | --- |
| 0 Entorno | **Completa** (03/11/2026): commits `paso 0.1` y `paso 0.2`; `verificar_entorno.py` → ENTORNO OK |
| 1 TBX11K y partición (H2) | 1.1–1.3 completos (03/11/2026): recuentos OK salvo D-H5; 8 400 imágenes 512 × 512 RGB, 0 corruptas. 1.1–1.5 completos. **H2 alcanzado** (`particion-congelada`, 21/11/2026) |
| 2 Las 27 ejecuciones | Completa (27/27, 22/11/2026) |
| 3 Selección y congelamiento (H3) | 3.1 y 3.2 completos; 3.3 completo; esperando la constancia H3 |
| 4 Evaluación interna | 4.1 completo (contrastes.py escrito y probado, sin ejecutar) |
| 5 DICOM y prototipo | 5.1 y 5.2 completos |

## Segunda verificación (31/10/2026): lo que faltaba y se corrigió en v1.2
1. **OE2 secundario (Tabla 7):** faltaba evaluar las tres arquitecturas en la prueba interna con DeLong pareado. Ahora se congelan dos modelos secundarios (3.1 y 3.3) y se agrega la prueba pareada (4.1 y 4.2).
2. **OE2, TB latente:** faltaba la proporción de imágenes con solo TB latente clasificadas como positivas. Ahora se reserva el subconjunto `latente_interna` (1.2 y 4.2).
3. **OE2, medidas:** faltaban la exactitud y la matriz de confusión (4.1).
4. **Fichas E, F y H:** los CSV no tenían todos los campos de las Tablas 23, 24 y 27. Ahora los tienen.
5. **Registro de congelamiento (Tabla 25):** debe incluir el commit y los parámetros de la conversión DICOM y los responsables. Por eso el 5.1 pasa a bloquear al 3.3.
6. **Cómo se lee la categoría de TBX11K:** faltaba la regla para separar activa, latente y activa y latente a partir de las anotaciones. Ahora está, con detención si la estructura no coincide (1.2).
7. **Definición operativa de `sens_con_esp70`** (2.2).
8. **Reproducibilidad:** semillas y cuDNN determinista (2.2).
9. **Corrida larga en Windows:** paso humano para desactivar la suspensión (2.3).
10. **Grad-CAM:** se alinea con la Tabla 7, hasta 30 imágenes por celda, con la región clasificada por los tesistas (4.3).

Se revisó y está bien desde la v1.1:
- el protocolo de la Tabla 9;
- la partición 80/20 con la semilla 2026;
- la regla de selección;
- τ y τ′;
- los métodos Wilson, DeLong y bootstrap 2027;
- la calibración;
- el bloqueo de la prueba interna;
- la ausencia de datos del HNERM.

Todo lo de la Fase 5 en adelante de la tesis (análisis de sensibilidad del OE3, subgrupos del OE4, kappa, diagrama STARD) necesita los datos del hospital y queda fuera de este plan.

## Cambios v1.3 (aprobados el 03/11/2026)
Ninguno de estos cambios toca la Tabla 9, el espacio de búsqueda ni la regla de selección.
1. **D-I1:** el entorno es Windows nativo, no WSL2, porque WSL no estaba instalado. Se agregan las reglas de *spawn* del DataLoader.
2. **D-I2 y D-I3:** ruta del repositorio y repositorio privado en GitHub, creado por Hermes con `gh`.
3. **Regla 2:** se precisa la «lectura de integridad» permitida en 1.2–1.4.
4. **Paso 1.3:** escribe `auditoria_recuentos.json` y completa la ficha E. Ya no la regenera.
5. **Paso 2.2:** determinismo ampliado (`cudnn.deterministic`, `use_deterministic_algorithms` y `CUBLAS_WORKSPACE_CONFIG`).
6. **Paso 5.1:** se programa en las semanas 3–7 para que no bloquee el H3.
7. **D-I5:** respaldo de `registros/` y `entorno/` en Google Drive.
9. **D-H8** (paso 1.4): duplicados dentro de la prueba interna resueltos con la regla de menor id.
8. **D-H5, D-H6 y D-H7** (paso 1.1): tb1199 sin anotación, copia a `data/raw/TBX11K` y manifiesto SHA-256 en lugar del .zip.

## Respaldo en Drive (D-I5)
Carpeta privada «Tesis TB - respaldos» (id `1KLO708DEb3fx3cuF61DXbchx5xihw3og`), con las subcarpetas `entorno/` y `registros/`. Solo se respaldan archivos de esas dos carpetas del repositorio.

## Cambios v1.4 (aprobados el 03/11/2026)
1. **D-H4 v1.4:** confirmación de casi duplicados con SSIM alineada (≥ 0,99 automático), pre-revisión de Hermes en 100 pares y validación de los tesistas solo en los si y dudoso.
3. **D-H10:** los «dudoso» se confirman como duplicados.
2. **D-H9:** el mismo paciente cuenta como duplicado; su detección es de mejor esfuerzo y queda documentada como limitación.

## Observación antes del congelamiento (22/11/2026)
- **Techo de AUC:** las 27 ejecuciones dan AUC de validación entre 0,978 y 0,99997. Con la tasa elegida, las tres arquitecturas superan 0,9996 y todas tienen sens@esp70 = 1,0.
- **Selección:** la regla se resolvió en su último criterio, el menor número de parámetros. DenseNet121 y EfficientNet-B0 difieren en 0,00015 de AUC (< 0,005) y en 0 de sensibilidad (< 0,01). Ganó **EfficientNet-B0** (`efficientnet_b0_1e-04_1`, semilla mediana). Secundarios: `densenet121_1e-04_3` y `resnet50_1e-04_3`.
- **τ (mayor umbral con sensibilidad ≥ 0,90) = 0,8988:** da sensibilidad 0,90 y especificidad 1,00 en validación, y deja fuera 10 de 100 positivos. Ningún negativo supera 0,3397: un umbral entre 0,340 y 0,347 daría sensibilidad 0,97 con especificidad 1,00 (corregido el 22/11/2026; antes decía «entre 0,34 y 0,63, sensibilidad 0,96», que era impreciso: en ese rango la sensibilidad va de 0,95 a 0,97). **τ′ (Youden) = 0,0519:** sensibilidad 1,00 y especificidad 0,99.
- Es la consecuencia literal de la regla preestablecida (Tabla 9).

### D-H11 (respondida 22/11/2026): se congela según la Tabla 9, sin cambiar la regla
**Decisión:** τ = 0,8988 («mayor umbral con sensibilidad ≥ 0,90») queda como umbral principal y τ′ = 0,0519 (Youden) como secundario. EfficientNet-B0 queda como modelo seleccionado por el desempate de parámetros. Los tesistas delegaron en Hermes la redacción de la justificación y eligieron la opción recomendada.

**Justificación:**
1. **Preespecificación y validez.** La regla de τ, la de selección y sus desempates se fijaron en la Tabla 9 antes de observar ningún resultado. Cambiar la regla ahora, después de ver las predicciones de validación, sería elegir el umbral en función de los datos. Eso introduce grados de libertad del investigador y produce estimaciones optimistas (Kapoor y Narayanan, 2023). También rompe el principio que el propio informe sostiene: el umbral se fija en el desarrollo con un criterio establecido de antemano (Hwang et al., 2019; Kazemzadeh et al., 2023; Collins et al., 2024).
2. **Coherencia con el objetivo de triaje.** La regla ancla τ al mínimo de sensibilidad del perfil de producto objetivo de la OMS (> 0,90; WHO, 2014). τ = 0,8988 cumple exactamente ese mínimo en la validación de desarrollo, que es lo que la regla pretende. La especificidad obtenida (1,00) se informa tal como exige la Tabla 9.
3. **La información sobre el umbral no se pierde.** El plan ya incluye τ′ (Youden) como umbral secundario, y la Tabla 7 contempla el análisis de sensibilidad (d) «umbral τ′» para el OE3. Si un umbral más bajo rinde mejor, se verá en ese análisis secundario preespecificado, sin tocar el análisis principal.
4. **El efecto techo no ofrece una alternativa mejor fundada.** Con un AUC de validación ≥ 0,999 y solo 100 positivos, cualquier umbral elegido en estos datos depende de unos pocos casos: τ lo fija el décimo positivo con menor puntuación. Una regla alternativa decidida ahora también se ajustaría a un conjunto casi separable y no tendría mejor sustento. Lo mismo vale para la selección: la diferencia de AUC entre DenseNet121 y EfficientNet-B0 (0,00015) está muy por debajo de la precisión que permite la validación. El informe lo anticipó en sus limitaciones («Precisión de la selección»), y por eso fijó los márgenes de empate y el desempate por parámetros.
5. **Coherencia con las hipótesis.** HE2 contrasta si el punto de operación fijado en el desarrollo se mantiene en el hospital. Un τ alto, fijado en un conjunto en el techo, es justamente el escenario que HE2 está diseñada para revelar. Modificarlo ahora cambiaría lo que se pone a prueba.
6. **Transparencia.** El efecto techo, el desempate por parámetros y la posición de τ se registran aquí y en el registro de congelamiento. Se comunican al asesor en el hito H3, antes de abrir la prueba interna, y se discuten en las limitaciones y en la discusión de resultados.
