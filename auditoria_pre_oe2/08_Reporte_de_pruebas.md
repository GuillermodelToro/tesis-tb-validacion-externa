# 08. Reporte de pruebas (Fase 5)

## 1. Pruebas automatizadas del repositorio de la tesis

Comando: `env -u PYTHONPATH .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider -rs` (log en `evidencias/pytest_final.log`).

| Conjunto | Pruebas | Aprobadas | Fallidas | Omitidas |
|---|---:|---:|---:|---:|
| Existentes antes de la auditoría (`test_estructura` … `test_umbrales`) | 74 | 74 | 0 | 0 |
| `test_auditoria_estadistica.py` (Fase 4) | 19 | 19 | 0 | 0 |
| `test_auditoria_integridad.py` (Fase 5) | 12 | 12 | 0 | 0 |
| `test_preparacion_futura.py` (O21, M14) | 4 | 4 | 0 | 0 |
| **Total** | **109** | **109** | **0** | **0** |

Tras la ejecución, `git status` no muestra cambios en `registros/`, `runs/`, `modelo_congelado/` ni `configs/`.

**Ciclo rojo-verde (O33, O34):** 5 de las pruebas nuevas fallaron al principio, porque el código no informaba los casos degenerados. Después se añadió el mínimo necesario:
- `auc_delong()` → `degenerado`;
- `delong_pareada()` → `estimable`;
- `he1_z_unilateral()` → guarda contra la varianza nula y `estimable`;
- `calibracion()` → `convergio`, `separacion` y `avisos`.

Las estimaciones y los métodos no cambian. Todas las pruebas anteriores de métricas y DeLong (valores publicados) siguen aprobadas.

**Cobertura** (coverage.py, instalado aparte, sin tocar el lock): 46 % de `src/` (`evidencias/cobertura.txt`).
- Módulos de evaluación: 97–100 %.
- Scripts de fase (entrenar, congelar, duplicados, verificar_descarga): 22–58 %. Se verifican con sus modos `--verificar`/`--check`, ejecutados en esta auditoría con resultado OK (`evidencias/verificaciones_existentes.log`).

### Qué cubren las pruebas nuevas (solo datos sintéticos o registros de desarrollo)

| Área | Prueba |
|---|---|
| Conjuntos reservados | Ningún archivo de `src/`, `tests/` ni de los scripts de la auditoría activa `permitir_prueba_interna=True`. `cargar_muestras` bloquea `prueba_interna` y `latente_interna` |
| Partición | Recuentos 5 056/396, 1 265/100, 1 749/164 y 36; identificadores únicos |
| Congelamiento | Coherencia `registro ↔ seleccion ↔ umbrales` (τ = 0,898767; τ′ = 0,051942) |
| OE1 | 27 combinaciones únicas y un solo commit |
| Selección | El criterio 3 compara las dos primeras (O26). La lectura con tres arquitecturas da el mismo modelo. Semilla mediana |
| Umbrales | τ reproduce sens 0,90 y esp 1,00 con las puntuaciones registradas; τ es el 11.º positivo. La comparación depende de la precisión (N04) |
| Estadística | Wilson = statsmodels. AUC = sklearn. DeLong degenerado. HE1 unilateral y con varianza nula. AP frente a trapecio. Bootstrap reproducible. Holm = statsmodels. Logit acotado solo en la calibración. Calibración perfecta y con separación. Métricas indefinidas devuelven NaN. Brier |
| Entradas inválidas | PNG corrupto, archivo vacío y DICOM truncado: lanzan una excepción, no se procesan en silencio |
| Fases futuras | Kappa (ejemplo clásico 0,40 = sklearn), n = 20, caso no estimable; comparación de distribuciones |

## 2. Reproducción técnica controlada (O43) y paridad (D06, O40)

| Comparación (validación de desarrollo, 1 265) | Diferencia máxima | Cambios de clase τ / τ′ | Evidencia |
|---|---|---|---|
| Reinferencia AMP (GPU) vs. `pred_validacion.csv`: principal | 0,0019 (AUC idéntico 0,999862660944206) | 1 / 1 (`tb0166`, `tb1043`: precisión) | `controles_desarrollo.json` |
| Ídem: DenseNet121 / ResNet50 | 1,3e-4 / 1,7e-4 (AUC idénticos) | — | ídem |
| PyTorch FP32 (como Gradio) vs. AMP | 0,031 (media 1,6e-4) | 0 / 0 | ídem |
| ONNX (CPU) vs. PyTorch FP32 (CPU) | 2,5e-4 (media 2,4e-6; 7 > 1e-4) | 0 / 0 | `paridad_onnx_desarrollo.json` |
| ONNX vs. registro AMP | 0,0295 | 1 / 1 | ídem |
| Navegador vs. PyTorch (registro previo, 16 ejemplos) | 5e-4 | — | `registros/modelo_web.json`, README del prototipo |

**Lectura:**
- El **criterio original < 1e-4** se cumple entre ONNX y PyTorch en el 99,4 % de las imágenes, pero no en todas; tampoco se cumple en el navegador ni entre Gradio y el módulo AMP.
- Ninguna diferencia cambia la clase frente a la referencia del mismo modo numérico. Frente al registro AMP, la clase cambia en los dos casos de borde que motivan EN-01.
- Los prototipos **no producen resultados**. Sus tolerancias se registran como propias de la ampliación (DEV-04) y no se cambia el criterio de forma retroactiva.

**Rendimiento** (CPU, ONNX Runtime 1.32): carga de la sesión 0,61 s; inferencia media 154 ms (p95 998 ms). En GPU con PyTorch AMP: 1 265 imágenes en unos 11 s.

Hardware: NVIDIA GeForce RTX 3060 de 12 GB, torch 2.14.1+cu130 y Windows 11.

No se midieron en esta sesión la memoria ni el tiempo dentro del navegador. Requieren una prueba manual o Playwright con el modelo, que queda pendiente.

## 3. Prototipo web: comunicación y privacidad (O41, O44)

| Verificación | Resultado | Método |
|---|---|---|
| Pruebas unitarias del prototipo | 15/15 aprobadas | `npx vitest run` (`evidencias/vitest_prototipo_web.log`) |
| Peticiones de red en el código | Solo `fetch` GET del mismo origen: `ejemplos/ejemplos.json`, `ejemplos/*` y `modelo/principal_web.onnx.enc`. **No hay POST ni envío de imágenes** | Revisión estática de `src/main.ts` |
| Dependencias externas | Runtime WASM empaquetado localmente (`dist/assets/ort-wasm-simd-threaded-*.wasm`); sin CDN ni analítica | Búsqueda de URL en `dist/` |
| Almacenamiento | El modelo descifrado se guarda en IndexedDB (`idb-keyval`); el tema, en `localStorage` | `src/lib/utilidades.ts` |
| Cifrado | AES-256-GCM con clave en el fragmento `#k=` (no se envía al servidor). **Quien tenga el enlace puede descifrar y extraer los pesos**, que además quedan en IndexedDB | `src/main.ts` |
| Tráfico de red medido | **Pendiente**: requiere ejecutar el navegador con el modelo | — |

Se distingue la **descarga del modelo** (sí ocurre, desde el mismo origen) del **envío de imágenes** (no ocurre por diseño). Las pruebas funcionales no acreditan exactitud clínica (O39).
