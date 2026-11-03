# Plan de implementación v1.0: arranque del desarrollo (Fases 0–5 del plan técnico v1.2)

Tesis: «Desarrollo de un modelo de aprendizaje profundo basado en CNN para identificar radiografías de tórax compatibles con TB pulmonar activa y su validación externa retrospectiva en el HNERM» (USIL).
Fuentes: `Informe_de_Tesis_TB_HNERM.docx` (Tablas 3, 7, 8, 9, 14 y 23–27; Cap. III y IV) y `PLAN_DESARROLLO_HERMES_v1.2.md`.
Fecha: 03/11/2026. Estado: **propuesta para aprobación de los tesistas.**

Este documento no reemplaza el plan v1.2, que sigue siendo la especificación de cada paso. Lo que hace es:
1. registrar lo que encontré al cruzar ambos documentos con el equipo real;
2. listar las decisiones que hay que tomar antes de escribir código;
3. ordenar los pasos en el calendario del Anexo B (Tabla 14).

---

## 1. Resultado del análisis

### 1.1 Lo que coincide entre el informe y el plan v1.2 (no se toca)
- **Mapeo de clases (Tabla 3).** Entrenamiento oficial: 6 496 elegibles (496 positivas). Validación oficial: 1 764 elegibles (164 positivas). Latente sola excluida (104 + 36). La prueba oficial no se usa.
- **Partición.** 80/20 estratificada por categoría publicada, con semilla 2026. La validación oficial queda como prueba interna.
- **Protocolo (Tabla 9).**
  - Arquitecturas y entrada: 3 arquitecturas con pesos IMAGENET1K_V1, entrada 512 × 512.
  - Entrenamiento: BCEWithLogits, AdamW (1e-4), lotes de 16, AMP, decaimiento coseno, 30 épocas, paciencia 5.
  - Aumento de datos sin volteo y muestreo ponderado.
  - Rejilla: 27 ejecuciones.
- **Selección y umbrales.** La regla de selección (márgenes 0,005 y 0,01, semilla mediana), τ (sensibilidad ≥ 0,90) y τ′ (Youden).
- **Estadística (Tabla 7).** Wilson, DeLong, bootstrap 2 000 con semilla 2027, calibración descriptiva y DeLong pareado como análisis secundario.
- **Hitos.** H2 en la semana 4, H3 en la semana 11 y evaluación interna en las semanas 11–12. El plan v1.2 los respeta.
- **Fichas.** Los campos de las fichas E, F y H (Tablas 23, 24 y 27) están completos en el v1.2.

### 1.2 Lo que encontré al revisar el equipo (03/11/2026)

| Elemento | Plan v1.2 | Estado real | Efecto |
|---|---|---|---|
| Sistema donde corre Hermes | WSL2 (Ubuntu) | **WSL no está instalado.** Hermes corre en Windows 11 nativo (git-bash) | El paso 0.2 no se puede ejecutar tal como está escrito → **D-I1** |
| GPU | RTX 3060 | RTX 3060, 12 288 MiB, driver 610.88, visible con `nvidia-smi` | OK |
| Disco | — | C: tiene 228 GB libres | Suficiente: TBX11K ocupa unos GB y los 27 `mejor.pt` caben en menos de 5 GB |
| Git | — | 2.51.2 instalado | OK |
| GitHub CLI (`gh`) | Autenticado (D-H3) | Instalado (2.102.0), **sin sesión** | Paso humano antes del 0.1 |
| `uv` | Gestor del entorno | **No instalado** | Se instala en el 0.2 |
| Python | 3.13.x (línea base 3.13.16) | Hay 3.13 del sistema y 3.14.9 propio de Hermes | El proyecto usará su propio 3.13.16 vía `uv`, separado del de Hermes |
| Google Drive / Colab | Colab Pro solo como contingencia (Tabla 9) | Conexión a Drive y ejecución en Colab ya configuradas (03/11) | Solo para contingencia y respaldos. **Las 27 ejecuciones no se reparten entre la PC y Colab** |

### 1.3 Inconsistencias menores en el plan v1.2

Ninguna cambia el protocolo de la Tabla 9. Aun así, el v1.2 dice «no improvisar», así que las dejo escritas para que las aprueben como **v1.3**:

1. **Regla 0.2 frente al paso 1.3.** La regla dice que antes del 4.2 solo se leen hashes de la prueba interna. Pero el 1.3 verifica 512 × 512 y que no haya archivos corruptos en *todas* las imágenes, y para eso hay que abrir los píxeles de la validación oficial.
   → Propuesta: permitir en 1.3 y 1.4 la **lectura de integridad** (dimensiones, decodificación, hash y pHash), sin ningún modelo ni estadística sobre los píxeles.
2. **Determinismo en el 2.2.** `cudnn.benchmark=False` solo no garantiza repetibilidad.
   → Propuesta: añadir `torch.backends.cudnn.deterministic=True`, `torch.use_deterministic_algorithms(True, warn_only=True)` y `CUBLAS_WORKSPACE_CONFIG=:4096:8`, y registrar las advertencias en `informe_entorno.md`. No toca ningún hiperparámetro.
3. **Ficha E en 1.2 y 1.3.** Los dos pasos dicen «se genera `ficha_auditoria_tbx11k.csv`».
   → Propuesta: el 1.2 la **crea**, y el 1.3 escribe `registros/auditoria_recuentos.json` (observado frente a esperado) y **completa** ancho, alto y canales.
4. **Orden en el calendario.** El 5.1 (DICOM) bloquea al 3.3 (semana 11). Si se deja para el final se convierte en ruta crítica.
   → Se programa en paralelo en las semanas 3–7 (ver §3).
5. **Windows nativo.** Si se aprueba D-I1, hay que reescribir la nota de entorno del v1.2 (`~/…` y `/mnt/c`) y fijar `num_workers` del DataLoader en `configs/entrenamiento.yaml`. En Windows los procesos de carga se crean con *spawn*, así que hay que usar `if __name__ == "__main__"` y un `worker_init_fn` con semilla.

---

## 2. Decisiones que necesito antes de empezar

| ID | Pregunta | Recomendación | Por qué |
|---|---|---|---|
| **D-I1** | ¿Windows nativo o instalar WSL2? | **Windows nativo** | PyTorch tiene wheels CUDA para Windows. Hermes ya corre aquí y ve la GPU. El motivo del v1.2 para WSL era evitar la lentitud de `/mnt/c`, y ese problema no existe en Windows nativo. Instalar WSL2 requiere administrador y un reinicio, y Hermes tendría que moverse a WSL. |
| **D-I2** | ¿Dónde va el repositorio? | `C:\Users\USUARIO\Documents\pfc2\tesis-tb-validacion-externa` | Mismo disco y misma carpeta que los documentos de la tesis. `data/`, `runs/` y `modelo_congelado/` quedan fuera de Git por `.gitignore`. |
| **D-I3** | Nombre y dueño del repositorio privado en GitHub | `tesis-tb-validacion-externa`, en la cuenta de uno de los tesistas | Según D-H3, ustedes lo crean y autentican `gh`. Yo solo hago push. |
| **D-I4** | ¿Aprueban las 5 aclaraciones de §1.3 como plan v1.3? | Sí | Ninguna toca la Tabla 9 ni la regla de selección. |
| **D-I5** | ¿Respaldo de registros en Drive? | Sí: solo `registros/` y `entorno/`, en una carpeta privada «Tesis TB – respaldos» | Nunca pesos ni imágenes (la licencia de TBX11K lo permitiría, pero no aporta nada). Nunca datos del HNERM. |

---

## 3. Calendario de implementación

Supuesto: la **semana 1 del Anexo B es la del 02/11/2026** (lunes). Si el cronograma oficial empieza en otra fecha, se corre todo el bloque.

| Sem. | Fechas | Pasos del plan v1.2 | Responsable | Entregable y verificación | Hito (Tabla 14) |
|---|---|---|---|---|---|
| 1 | 02–08 nov | **Previos humanos:** `gh auth login`; crear el repositorio privado; descargar el .zip de TBX11K (D-H1). **0.1** esqueleto. **0.2** entorno con `uv` | Tesistas + Hermes | `verificar_entorno.py` OK con la RTX 3060; `pytest -q` en verde; `informe_entorno.md` | — |
| 2 | 09–15 nov | **1.1** verificar la descarga. **1.2** mapeo y creación de la ficha E. **1.3** auditoría de recuentos | Hermes | `test_mapeo.py`; `auditoria --check` = 0. **Si algún recuento difiere de la Tabla 3, Hermes se detiene** | — |
| 3 | 16–22 nov | **1.4** duplicados (SHA-256 + pHash ≤ 5) y mosaicos. En paralelo: **4.1** métricas y DeLong; **5.1** DICOM (inicio) | Hermes; luego **revisión visual de los tesistas** | `duplicados_candidatos.csv` con la columna `confirmado` vacía → los tesistas la completan | — |
| 4 | 23–29 nov | **1.5** partición y congelamiento | Hermes | `test_particion.py` (determinismo, sin solapes, ±1 %); `particion.csv` + SHA | **H2** `particion-congelada` |
| 5 | 30 nov–06 dic | **2.1** preprocesamiento y cargador. **2.2** script de entrenamiento y piloto | Hermes | `test_preprocesamiento.py`; piloto sin errores; `estimacion_tiempo.md` | — |
| 6–9 | 07 dic–03 ene | **2.3** las 27 ejecuciones (reanudables). En paralelo: cerrar **4.1** y **5.1** | Hermes. **Antes:** los tesistas desactivan suspensión e hibernación | `lanzar_rejilla --estado` = 27/27; ficha F con 27 filas; `test_metricas`, `test_delong`, `test_dicom` en verde | — |
| 10 | 04–10 ene | **3.1** regla de selección. **3.2** umbrales τ y τ′ | Hermes | `test_seleccion.py`, `test_umbrales.py`; `seleccion.json` con la traza | — |
| 11 | 11–17 ene | **3.3** congelamiento + **envío al asesor** | Hermes; luego los tesistas (correo + `constancia_H3.pdf`) | `congelar --verificar`; `requirements.lock` + SHA | **H3** `modelo-congelado` |
| 12 | 18–24 ene | **4.2** evaluación única de la prueba interna. **4.3** Grad-CAM | Hermes; la región dominante la clasifican los tesistas | `resultados_internos.csv` con IC 95 %; curvas ROC, PR y de calibración | `prueba-interna-evaluada` |
| 12–16 | 18 ene–21 feb | **5.2** prototipo Gradio (127.0.0.1) | Hermes | `app --autotest` = 0 | Parte de F7 |

**Holgura.** Las semanas 6 a 9 caen en fiestas de fin de año. La rejilla corre sola y se reanuda si se corta, pero alguien tiene que comprobar una vez al día que la PC sigue encendida.

**Tiempo de GPU (estimación gruesa, la reemplaza el piloto del 2.2).** Unas 5 200 imágenes de 512 × 512 por época, más la validación de unas 1 300. En una RTX 3060 con AMP eso da del orden de 2 a 5 min por época según la arquitectura (DenseNet121 es la más lenta). Con parada temprana, 27 ejecuciones serían unas **30 a 60 h de GPU**, que caben con holgura en 4 semanas. Si el piloto da más de 150 h, se avisa a los tesistas antes de lanzar la rejilla. **No se cambia el protocolo.**

---

## 4. Pasos humanos (checklist)

- [ ] Responder D-I1 a D-I5 (§2).
- [ ] `gh auth login` en esta PC y crear el repositorio privado en GitHub (D-H3).
- [ ] Descargar a mano el .zip oficial de TBX11K desde https://mmcheng.net/tb y dejarlo en `data/raw/` (D-H1).
- [ ] Semana 3: revisar los mosaicos y completar la columna `confirmado` con `si` o `no` (D-H4).
- [ ] Antes de la semana 6: desactivar la suspensión y la hibernación de Windows mientras dure la rejilla.
- [ ] Semana 11: enviar `registro_congelamiento.json` al asesor y guardar `registros/constancia_H3.pdf`.
- [ ] Semana 12: clasificar la región dominante de los mapas Grad-CAM.

## 5. Riesgos y respuestas

| Riesgo | Señal | Respuesta (ya decidida) |
|---|---|---|
| No hay wheel de torch 2.14.1 + CUDA para Windows/py3.13 | Falla el 0.2 | Se usa la versión más cercana compatible, se documenta en `informe_entorno.md` y se sella en el 3.3 (Cap. IV lo permite) |
| La estructura del .zip no permite separar activa, latente y activa y latente | 1.2 | Hermes se detiene y reporta la estructura que encontró (plan v1.2) |
| Los recuentos difieren de la Tabla 3 | 1.3 | Se registra en la ficha E y Hermes se detiene (regla 6) |
| OOM con lotes de 16 (DenseNet121 a 512 px) | 2.2 | Acumulación 2 × 8 (decidido en v1.2) |
| Corte de luz o reinicio de Windows Update durante la rejilla | 2.3 | El lanzador se reanuda. Recomendación: pausar Windows Update 4 semanas |
| La PC deja de estar disponible | Antes o durante el 2.3 | Colab Pro (conexión lista). **Se repite la serie completa de 27 allí**, nunca una mezcla |
| H1 (autorizaciones) se retrasa | Semana 12 | No afecta este plan, que termina antes de la Fase 5 de CRISP-DM |

## 6. Lo que queda fuera
- Todo lo que use datos del HNERM: F5–F6, HE1/HE2 ejecutadas, OE3, OE4, kappa y el diagrama STARD.
- La redacción de resultados en el informe de tesis, que hacen los tesistas.

## 7. Primer bloque que ejecutaré cuando se aprueben las decisiones
1. **0.1:** esqueleto del Cap. IV, `README.md`, `.gitignore` (`data/`, `runs/`, `*.pt`, `modelo_congelado/`, `registros/duplicados_mosaicos/`), `pyproject.toml`, primer commit `paso 0.1: estructura del repositorio` y push.
2. **0.2:** instalar `uv`, Python 3.13.16, `requirements.txt` con la línea base y el wheel CUDA, y `verificar_entorno.py` (CUDA, matmul en GPU, versiones). Luego `informe_entorno.md` y el commit `paso 0.2: entorno`.
3. Quedo detenido en el **1.1** hasta que el .zip de TBX11K esté en `data/raw/`.
