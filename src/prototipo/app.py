"""Paso 5.2: prototipo demostrativo en Gradio (Cap. IV, Figura 4).

  python -m src.prototipo.app              # abre http://127.0.0.1:7860
  python -m src.prototipo.app --autotest   # procesa imágenes de ejemplo y sale (código 0 si todo bien)

- Carga `modelo_congelado/principal.pt` **solo si** su SHA-256 coincide con el registro de
  congelamiento. El umbral τ y la arquitectura salen del mismo registro.
- Recibe un PNG/JPG o un DICOM desidentificado. El DICOM se convierte con el código congelado
  (`src/datos/conversion_dicom.py`, paso 5.1).
- Muestra la puntuación, la clase según τ (y, como referencia, según τ′) y el mapa Grad-CAM.
- Aviso permanente: «Herramienta de investigación. No emite diagnósticos».
- Solo escucha en 127.0.0.1. No guarda las imágenes subidas.

Ejemplos y autoprueba: imágenes de la **validación de desarrollo** (nunca de la prueba interna
antes del paso 4.2).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from src.comun import cargar_config, ruta, sha256_archivo
from src.datos.preprocesamiento import cargar_muestras, transformacion
from src.modelos.entrenar import construir_modelo

AVISO = "⚠️ **Herramienta de investigación. No emite diagnósticos.** Uso exclusivamente demostrativo (tesis USIL). " \
        "No usar con pacientes ni para decisiones clínicas."
CAPA_GRADCAM = {"efficientnet_b0": lambda m: m.features[-1], "densenet121": lambda m: m.features[-1],
                "resnet50": lambda m: m.layer4[-1]}


class Prototipo:
    def __init__(self):
        cfg_s = cargar_config("seleccion")
        self.registro = json.loads(ruta(cfg_s["registro_congelamiento"]).read_text(encoding="utf-8"))
        m = self.registro["modelo"]
        pesos = ruta(m["archivo"])
        if sha256_archivo(pesos) != m["sha256_pesos"]:
            raise RuntimeError("El SHA-256 de los pesos no coincide con el registro de congelamiento.")
        self.arq, self.tau, self.tau_y = m["arquitectura"], self.registro["umbrales"]["tau"], \
            self.registro["umbrales"]["tau_youden"]
        self.disp = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.modelo = construir_modelo(self.arq, None)
        self.modelo.load_state_dict(torch.load(pesos, map_location="cpu", weights_only=True))
        self.modelo.to(self.disp).eval()
        self.tf = transformacion(cargar_config("entrenamiento"), entrenamiento=False)

    # ------------------------------------------------------------ entrada
    @staticmethod
    def leer_imagen(path: str | Path) -> Image.Image:
        """Devuelve la imagen en escala de grises. DICOM → conversión congelada del paso 5.1.
        PNG/JPG no cuadrados → relleno hasta cuadrado (TBX11K es 512 × 512 y no lo necesita)."""
        p = Path(path)
        if p.suffix.lower() in (".dcm", ".dicom") or _es_dicom(p):
            import pydicom
            from src.datos.conversion_dicom import dicom_a_matriz
            return Image.fromarray(dicom_a_matriz(pydicom.dcmread(p), cargar_config("datos").get("dicom")))
        with Image.open(p) as im:
            gris = im.convert("L")
        if gris.width != gris.height:
            # imágenes no cuadradas de otros conjuntos: relleno negro centrado, como en el Cap. III,
            # para no deformar la anatomía al llevarlas a 512 × 512
            from src.datos.conversion_dicom import rellenar_cuadrado
            gris = Image.fromarray(rellenar_cuadrado(np.asarray(gris), 0))
        return gris

    # ------------------------------------------------------------ inferencia
    def inferir(self, path: str | Path) -> dict:
        from pytorch_grad_cam import GradCAM
        from pytorch_grad_cam.utils.image import show_cam_on_image
        from pytorch_grad_cam.utils.model_targets import BinaryClassifierOutputTarget

        gris = self.leer_imagen(path)
        x = self.tf(gris).unsqueeze(0).to(self.disp)
        with torch.no_grad():
            puntuacion = float(torch.sigmoid(self.modelo(x)).item())
        with GradCAM(model=self.modelo, target_layers=[CAPA_GRADCAM[self.arq](self.modelo)]) as cam:
            mapa = cam(input_tensor=x, targets=[BinaryClassifierOutputTarget(1)])[0]
        base = np.asarray(gris.resize((mapa.shape[1], mapa.shape[0])), dtype=np.float32) / 255.0
        superpuesta = show_cam_on_image(np.repeat(base[..., None], 3, axis=2), mapa, use_rgb=True, image_weight=0.6)
        return {"puntuacion": puntuacion,
                "clase_tau": "Compatible con TB pulmonar activa" if puntuacion >= self.tau else "No compatible",
                "clase_tau_youden": "Compatible" if puntuacion >= self.tau_y else "No compatible",
                "original": np.asarray(gris), "gradcam": superpuesta}


def _es_dicom(p: Path) -> bool:
    try:
        with open(p, "rb") as f:
            f.seek(128)
            return f.read(4) == b"DICM"
    except OSError:
        return False


def ejemplos(n_por_clase: int = 2, semilla: int = 7) -> list[str]:
    va = cargar_muestras("validacion_desarrollo")
    rng = random.Random(semilla)
    pos = rng.sample([m for m in va if m.y == 1], n_por_clase)
    neg = rng.sample([m for m in va if m.y == 0], n_por_clase)
    return [str(m.ruta) for m in pos + neg]


# ---------------------------------------------------------------- interfaz
def construir_interfaz(proto: Prototipo):
    import gradio as gr

    m = proto.registro["modelo"]

    def procesar(archivo):
        if archivo is None:
            return None, None, "Suba una radiografía PNG/JPG o un DICOM desidentificado."
        path = archivo if isinstance(archivo, str) else archivo.name
        try:
            r = proto.inferir(path)
        except Exception as exc:  # noqa: BLE001
            return None, None, f"No se pudo procesar el archivo: {exc}"
        texto = (f"### {r['clase_tau']}\n"
                 f"- **Puntuación del modelo:** {r['puntuacion']:.4f} (no es una probabilidad clínica)\n"
                 f"- **Umbral de operación τ:** {proto.tau:.4f} → {r['clase_tau']}\n"
                 f"- Referencia, umbral de Youden τ′ = {proto.tau_y:.4f} → {r['clase_tau_youden']}\n\n"
                 "El mapa Grad-CAM muestra las regiones que más influyen en la puntuación. "
                 "No demuestra que el modelo localice lesiones (Adebayo et al., 2018).")
        return r["original"], r["gradcam"], texto

    with gr.Blocks(title="Prototipo TB – investigación") as demo:
        gr.Markdown("# Identificación de radiografías de tórax compatibles con TB pulmonar activa\n"
                    "Prototipo demostrativo de la tesis *Desarrollo de un modelo de aprendizaje profundo basado en "
                    "CNN… y su validación externa retrospectiva en el HNERM* (USIL).")
        gr.Markdown(AVISO)
        with gr.Row():
            with gr.Column(scale=1):
                entrada = gr.File(label="Radiografía (PNG, JPG o DICOM desidentificado)",
                                  file_types=[".png", ".jpg", ".jpeg", ".dcm", ".dicom"], type="filepath")
                boton = gr.Button("Analizar", variant="primary")
                from src.prototipo.muestras import archivos_demo
                demo_files = archivos_demo()
                if demo_files:
                    gr.Examples(examples=[[str(e)] for e in demo_files], inputs=[entrada], examples_per_page=16,
                                label="Muestra de demostración: TBX11K (validación de desarrollo), Shenzhen, "
                                      "Montgomery y DA/DB. El nombre indica la fuente y la etiqueta real (TB / sinTB)")
                else:
                    gr.Examples(examples=[[e] for e in ejemplos()], inputs=[entrada],
                                label="Ejemplos (validación de desarrollo de TBX11K)")
            with gr.Column(scale=2):
                with gr.Row():
                    original = gr.Image(label="Imagen procesada (512 × 512)", type="numpy")
                    mapa = gr.Image(label="Grad-CAM", type="numpy")
                resultado = gr.Markdown()
        gr.Markdown(f"**Modelo congelado:** {m['arquitectura']} (lr {m['tasa_aprendizaje']}, semilla {m['semilla']}) · "
                    f"SHA-256 `{m['sha256_pesos'][:16]}…` · congelado el {proto.registro['fecha']} · "
                    f"commit `{proto.registro['commit_git'][:7]}`\n\n{AVISO}")
        boton.click(procesar, inputs=[entrada], outputs=[original, mapa, resultado])
        entrada.change(procesar, inputs=[entrada], outputs=[original, mapa, resultado])
    return demo


def autotest(proto: Prototipo) -> int:
    from pydicom.data import get_testdata_file
    casos = ejemplos(1) + [get_testdata_file("CT_small.dcm")]
    for c in casos:
        r = proto.inferir(c)
        assert 0.0 <= r["puntuacion"] <= 1.0
        assert r["original"].shape == (512, 512) and r["gradcam"].shape == (512, 512, 3)
        print(f"OK  {Path(c).name:<16} puntuación={r['puntuacion']:.4f}  {r['clase_tau']}")
    demo = construir_interfaz(proto)
    assert demo is not None
    print("AUTOTEST OK: modelo verificado por SHA-256, inferencia, Grad-CAM, DICOM e interfaz construida.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--autotest", action="store_true")
    ap.add_argument("--puerto", type=int, default=7860)
    ap.add_argument("--no-abrir", action="store_true", help="no abrir el navegador")
    a = ap.parse_args(argv)
    proto = Prototipo()
    if a.autotest:
        return autotest(proto)
    construir_interfaz(proto).launch(server_name="127.0.0.1", server_port=a.puerto, share=False,
                                     inbrowser=not a.no_abrir, allowed_paths=[str(ruta("data/raw/TBX11K/imgs")), str(ruta("data/demo"))])
    return 0


if __name__ == "__main__":
    sys.exit(main())
