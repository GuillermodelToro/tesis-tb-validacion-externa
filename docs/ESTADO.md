# Estado del proyecto y cómo retomar

Última actualización: 01/12/2026, 15:30 (UTC−5). Paso 4.2 hecho (etiqueta `prueba-interna-evaluada`). Auditoría pre-OE2 en `auditoria_pre_oe2/` y entregables de OE2 en `oe2/`.

## Avance
| Paso | Estado | Verificación |
|---|---|---|
| 0.1 Estructura del repositorio | ✅ | `pytest -q` (prueba de estructura) |
| 0.2 Entorno | ✅ | `entorno/verificar_entorno.py` → ENTORNO OK (RTX 3060, torch 2.14.1+cu130, 14/14 versiones) |
| 1.1 Obtener TBX11K | ✅ | `python -m src.datos.verificar_descarga` → OK; SHA del manifiesto `b4be7e5d9e5abdd485aa270cce2cf47609ba53ab4ecb312d68c023433d85f08c` |
| 1.2 Mapear clases | ✅ | `tests/test_mapeo.py`; ficha E con 8 400 filas |
| 1.3 Auditar recuentos | ✅ | `python -m src.datos.auditoria --check` → 0 (solo diferencias D-H5); 8 400 imágenes 512 × 512, 0 corruptas |
| 1.4 Duplicados | ✅ | `python -m src.datos.duplicados --aplicar` → 0; 0 grupos con más de una imagen incluida |
| 1.5 Partición (H2) | ✅ | `python -m src.datos.particion --verificar` → OK; etiqueta `particion-congelada` |
| 2.1 Preprocesamiento y cargador | ✅ | `tests/test_preprocesamiento.py` (incluye workers con spawn y bloqueo de la prueba interna) |
| 2.2 Entrenamiento y piloto | ✅ | `python -m src.modelos.entrenar --piloto` → sin OOM; `registros/estimacion_tiempo.md`: 20 h como máximo, de 8 a 14 h esperadas |
| 2.3 Las 27 ejecuciones | ✅ | `lanzar_rejilla --estado` → 27/27; todas del commit `7d2e1cd` |
| 3.1 Selección | ✅ | EfficientNet-B0 (desempate por parámetros) |
| 3.2 Umbrales | ✅ | τ = 0,8988; τ′ = 0,0519 |
| 3.3 Congelamiento | ✅ | `congelar --verificar` → OK; etiqueta `modelo-congelado`. H3: el asesor aprobó (01/12/2026); falta archivar la constancia firmada en `registros/constancia_H3.pdf` (declaración provisional en `registros/H3_declaracion_provisional.json`, DEV-09) |
| 4.1 Métricas y DeLong | ✅ | `tests/test_metricas.py`, `tests/test_delong.py` (valores publicados) |
| 5.1 DICOM | ✅ | `tests/test_dicom.py` (solo `pydicom.data`) |
| 5.2 Prototipo | ✅ | `python -m src.prototipo.app --autotest` → 0; para abrirlo: `lanzar_prototipo.bat` |
| 4.2 Evaluación única de la prueba interna | ✅ 01/12/2026 | `python -m src.evaluacion.inferencia --verificar-unica` → OK; ejecución `oe2_20261201T150040`; AUC 0,9998 (0,9996–1,0000), Se(τ) 0,915 (0,862–0,948), Sp(τ) 0,999 (0,996–1,000); control de calidad 39/39 (`oe2/`) |
| 4.3 Grad-CAM de la prueba interna | ✅ 01/12/2026 (exploratorio, con autorización expresa) | `python -m src.evaluacion.gradcam --verificar` → 75 mapas OK; los tesistas deben clasificar la región dominante en `registros/gradcam_interna_indice.csv` |

## Resultado del paso 1.4
193 pares confirmados en 178 grupos. Se eliminaron 190 imágenes: 175 de entrenamiento y 15 de validación, todas negativas. Elegibles tras la deduplicación:
- entrenamiento: 6 321 (496 positivas);
- prueba interna: 1 749 (164 positivas).

## Decisiones registradas (detalle en `docs/PLAN_DESARROLLO_HERMES_v1.4.md`)
- **D-I1:** Windows nativo.
- **D-I2:** ruta del repositorio.
- **D-I3:** GitHub privado `GuillermodelToro/tesis-tb-validacion-externa`.
- **D-I4:** aclaraciones v1.3.
- **D-I5:** respaldo en Drive.
- **D-H5:** tb1199 sin anotación → excluida.
- **D-H6:** copia a `data/raw/TBX11K`; el original queda en `Documents\pfc2\TBX11K\TBX11K`.
- **D-H7:** manifiesto SHA-256 en lugar del .zip.
- **D-H4 v1.4:** SSIM ≥ 0,99 automático + pre-revisión de Hermes (100 pares) + validación de los tesistas.
- **D-H9:** el mismo paciente cuenta como duplicado (mejor esfuerzo).
- **D-H10:** «dudoso» → `si`.
- **D-H8:** duplicados dentro de la prueba interna → se conserva el menor id. La prueba interna queda en unas 1 756 imágenes; las positivas siguen siendo 164.

## Cómo retomar
```bash
cd C:/Users/USUARIO/Documents/pfc2/tesis-tb-validacion-externa
env -u PYTHONPATH .venv/Scripts/python.exe entorno/verificar_entorno.py
env -u PYTHONPATH .venv/Scripts/python.exe -m pytest -q          # 62 pruebas
env -u PYTHONPATH .venv/Scripts/python.exe -m src.datos.verificar_descarga
```
`PYTHONPATH` debe estar vacío: Hermes exporta su propio entorno.

## Respaldos
- **GitHub:** todo el código, `registros/` (sin mosaicos) y `docs/`.
- **Drive:** carpeta «Tesis TB - respaldos» (`1KLO708DEb3fx3cuF61DXbchx5xihw3og`), con `entorno/` y `registros/`.
- **Disco local:** `data/raw/TBX11K` (copia) y `Documents\pfc2\TBX11K\TBX11K` (original).

## Partición congelada (H2)
| Conjunto | n | Positivas |
|---|---|---|
| entrenamiento | 5 056 | 396 |
| validacion_desarrollo | 1 265 | 100 |
| prueba_interna | 1 749 | 164 |
| latente_interna | 36 | — |

SHA-256 de `particion.csv`: `6adf0ffd1a0e35a8ce8ce496c4041573790a87379b9858f42b6b7ca5478eee16`.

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

## Prototipo web (22/11/2026)
- Repositorio **público** `GuillermodelToro/prototipo-tb-radiografia`, publicado en https://guillermodeltoro.github.io/prototipo-tb-radiografia/ (TypeScript, Tailwind, ONNX Runtime Web y PWA).
- El modelo **no** se publica, por la regla de no subir pesos a un repositorio público. El usuario carga `modelo_congelado/principal_web.onnx` y la app lo verifica por SHA-256 (`registros/modelo_web.json`). Copia del `.onnx` en el Drive privado de respaldos.
- La exportación (`src/prototipo/exportar_onnx.py`, entorno aparte `.venv-onnx` para no alterar el `requirements.lock` congelado) comprueba antes el SHA-256 de `principal.pt`. Paridad con PyTorch: diferencia de puntuación ≤ 3,3e-5 y correlación del mapa Grad-CAM 0,99999996. En el navegador, el preprocesamiento y el DICOM coinciden píxel a píxel con Python, y las puntuaciones de los 16 ejemplos difieren ≤ 5e-4.
- Los ejemplos web salen de la validación de desarrollo de TBX11K, Shenzhen y Montgomery; nunca de la prueba interna.
- **D-H12 (22/11/2026):** a pedido de los tesistas, para presentar con solo un enlace, el modelo se publica **cifrado con AES-256-GCM** en el repositorio público del prototipo (`public/modelo/principal_web.onnx.enc`). La clave va solo en el fragmento del *enlace de presentación* (`#k=…`), que no se envía al servidor. La clave y el enlace están en `modelo_congelado/clave_web.txt` y `modelo_congelado/enlace_presentacion.txt` (fuera de Git) y en el Drive privado. Sin la clave, el archivo publicado no sirve. Riesgo aceptado: quien tenga el enlace puede usar el modelo. Para cambiar la clave, borrar `clave_web.txt` y volver a ejecutar `scripts/cifrar_modelo.mjs`.
- A pedido de los tesistas se quitó la alerta superior de la web. Queda una nota discreta en el pie, en la impresión y en la imagen descargada. El prototipo local (Gradio) mantiene el aviso que exige el paso 5.2.

## Documentación actualizada (22/11/2026)
- Informe de tesis (Google Doc `1HPbpfnhaQl20k8dKByVab4JdIQ3EmjgJyk3bt1gEYLo`) actualizado **como sugerencias** (control de cambios, autor «Hermes (asistente IA)»): Cap. IV (tiempos verbales, estructura real del repositorio, entorno, prototipos local y web, estado y decisiones), Cap. V (resultados del desarrollo y Tabla 10 completa), Anexos E y F (resultados; unidad del tiempo corregida a segundos) y Anexo J nuevo con las Tablas 29 a 31. Respaldo previo: Doc `1mpt8LWQfmyrXJAFYlSDp3vgxMhABvFVy_MGRTI3yGOQ`.
- Documento aparte «Avance del desarrollo: interpretación, limitaciones, pendientes y recomendaciones» (Google Doc `105FakP2JGk857DHU7Qo3PozXxP_-j2wIZQRUN9J0CGc`).
- Pendiente para los tesistas: aceptar o ajustar las sugerencias y actualizar la lista de tablas (29 a 31).

## Capítulos VI, VII, Recomendaciones y figuras (22/11/2026)
- `src/evaluacion/figuras_desarrollo.py` genera las Figuras 5–10 del Cap. V en `registros/figuras/` (solo validación de desarrollo; la prueba interna sigue sin abrir) y `figuras_desarrollo.json` con las cifras citadas.
- Informe (Doc `1HPbpfnhaQl20k8dKByVab4JdIQ3EmjgJyk3bt1gEYLo`) actualizado como sugerencias: figuras 5–10 en el Cap. V (el Gantt pasa a Figura 11), Cap. VI (discusión de lo ejecutado), Cap. VII (siete conclusiones) y Recomendaciones (ocho), redactados según Hernández Sampieri et al. (2014) y sin pronunciarse sobre HG/HE1/HE2. Fuentes Gungsuh/Caudex heredadas corregidas a Times New Roman. Respaldo previo: Doc `1wADrlIHR4NR1wPPmcxpdcPhWiz10wsNc-QNFEbFRFjU`.
- Cuando existan resultados de la prueba interna y del hospital, los Caps. VI y VII deberán ampliarse (contraste de hipótesis, OE2–OE4).

## Bases teóricas y definiciones con libros (23/11/2026)
- Informe actualizado como sugerencias: las 18 bases teóricas citan solo libros (53 libros distintos entre bases y definiciones, ninguno repetido), las definiciones pasan de 15 a 30 y la lista de referencias queda en 114 entradas (−17 artículos que solo se citaban en las bases, +50 libros), en orden APA 7. Respaldo previo: Doc `16GmeBUj0fqvmkXFsebb8QJCa3I1ePClps_Z4wUo6HZM`.
- Ficha de verificación (ISBN + catálogo): `Documents/pfc2/Verificacion_libros_bases_definiciones.docx`.
- Pendientes de decisión: «Congelamiento del modelo» y «Radiografía índice» (definiciones operacionales sin libro); Bouthillier (2021) figura en la lista pero no se cita.
