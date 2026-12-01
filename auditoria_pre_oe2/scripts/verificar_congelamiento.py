"""Auditoría pre-OE2, Fase 0 y Fase 3: inventario de hashes y verificación del congelamiento.
Solo lectura: calcula SHA-256 y compara con los valores registrados; NO actualiza ningún registro.
Salidas:
  auditoria_pre_oe2/07_Verificacion_congelamiento.json
  auditoria_pre_oe2/manifiestos/inventario_hashes_inicial.csv
Uso: env -u PYTHONPATH .venv/Scripts/python.exe auditoria_pre_oe2/scripts/verificar_congelamiento.py
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
AUD = RAIZ / "auditoria_pre_oe2"


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git(*a) -> str:
    return subprocess.run(["git", "-C", str(RAIZ), *a], capture_output=True, text=True, encoding="utf-8").stdout.strip()


reg = json.loads((RAIZ / "registros/registro_congelamiento.json").read_text(encoding="utf-8"))
web = json.loads((RAIZ / "registros/modelo_web.json").read_text(encoding="utf-8"))
sel = json.loads((RAIZ / "registros/seleccion.json").read_text(encoding="utf-8"))
umb = json.loads((RAIZ / "registros/umbrales.json").read_text(encoding="utf-8"))
desc = json.loads((RAIZ / "registros/descarga_tbx11k.json").read_text(encoding="utf-8-sig"))
hashes_txt = (RAIZ / "registros/hashes.txt").read_text(encoding="utf-8").split()

items = []


def comparar(elemento, archivo, registrado, fuente_registro):
    p = RAIZ / archivo
    calc = sha(p) if p.exists() else None
    items.append({"elemento": elemento, "archivo": archivo, "sha256_registrado": registrado,
                  "fuente_del_registro": fuente_registro, "sha256_calculado": calc,
                  "resultado": "COINCIDE" if calc == registrado else ("FALTA" if calc is None else "DIFIERE")})


comparar("modelo principal (EfficientNet-B0)", reg["modelo"]["archivo"], reg["modelo"]["sha256_pesos"], "registro_congelamiento.json")
for m in reg["modelos_secundarios"]:
    comparar(f"modelo secundario ({m['arquitectura']})", m["archivo"], m["sha256_pesos"], "registro_congelamiento.json")
comparar("partición congelada", "registros/particion.csv", reg["particion"]["sha256"], "registro_congelamiento.json")
comparar("partición congelada (hashes.txt)", "registros/particion.csv", hashes_txt[0], "registros/hashes.txt")
comparar("requirements.lock", reg["requirements_lock"]["archivo"], reg["requirements_lock"]["sha256"], "registro_congelamiento.json")
comparar("código de conversión DICOM", "src/datos/conversion_dicom.py", reg["conversion_dicom"]["sha256_codigo"], "registro_congelamiento.json")
comparar("modelo ONNX del prototipo", "modelo_congelado/principal_web.onnx", web["sha256"], "modelo_web.json")
comparar("manifiesto TBX11K", "registros/manifiesto_tbx11k.csv", desc["sha256_manifiesto"], "descarga_tbx11k.json")
# checkpoints de origen en runs/ (copias del congelado)
for m in [reg["modelo"], *reg["modelos_secundarios"]]:
    comparar(f"checkpoint de origen {m['id_ejecucion']}", f"runs/{m['id_ejecucion']}/mejor.pt", m["sha256_pesos"], "registro_congelamiento.json")

# coherencia entre registros
coherencia = {
    "seleccion_vs_registro_principal": sel["principal"]["sha256_pesos"] == reg["modelo"]["sha256_pesos"],
    "umbrales_json_vs_registro": umb["tau"] == reg["umbrales"]["tau"] and umb["tau_youden"] == reg["umbrales"]["tau_youden"],
    "web_vs_registro_umbrales": web["tau"] == reg["umbrales"]["tau"] and web["tau_youden"] == reg["umbrales"]["tau_youden"],
    "web_origen_sha_vs_registro": web["origen"]["sha256_pesos"] == reg["modelo"]["sha256_pesos"],
    "dicom_codigo_en_commit_registrado": subprocess.run(
        ["git", "-C", str(RAIZ), "show", f"{reg['conversion_dicom']['commit']}:src/datos/conversion_dicom.py"],
        capture_output=True).stdout and hashlib.sha256(subprocess.run(
            ["git", "-C", str(RAIZ), "show", f"{reg['conversion_dicom']['commit']}:src/datos/conversion_dicom.py"],
            capture_output=True).stdout).hexdigest() == reg["conversion_dicom"]["sha256_codigo"],
}

# código que interviene en la inferencia: ¿cambió después del congelamiento?
cod_inferencia = ["src/datos/preprocesamiento.py", "src/datos/conversion_dicom.py", "src/modelos/entrenar.py",
                  "configs/entrenamiento.yaml", "configs/datos.yaml", "configs/seleccion.yaml"]
cambios = {f: git("log", "--format=%h %ci %s", f"{reg['commit_git']}..HEAD", "--", f) for f in cod_inferencia}

# etiquetas y evidencia temporal
etiquetas = git("for-each-ref", "refs/tags", "--format=%(refname:short)|%(taggerdate:iso-strict)|%(*objectname)")
evid_github = AUD / "evidencias/github_actividad_pushes.json"
gh = json.loads(evid_github.read_text(encoding="utf-8")) if evid_github.exists() else []
push_cong = [g for g in gh if g.get("after", "").startswith("6ff61d7")]

res = {
    "fecha_verificacion": datetime.now().astimezone().isoformat(timespec="seconds"),
    "commit_head": git("rev-parse", "HEAD"), "rama": git("rev-parse", "--abbrev-ref", "HEAD"),
    "estado_arbol": git("status", "--porcelain") or "limpio (antes de los archivos de auditoría)",
    "registro_congelamiento": {"fecha": reg["fecha"], "hora": reg["hora"], "commit_git_registrado": reg["commit_git"],
                               "commit_que_lo_contiene": git("log", "-1", "--format=%H %ci", "--", "registros/registro_congelamiento.json"),
                               "tau_exacto": reg["umbrales"]["tau"], "tau_youden_exacto": reg["umbrales"]["tau_youden"],
                               "modelo": reg["modelo"]["id_ejecucion"]},
    "artefactos": items,
    "todos_coinciden": all(i["resultado"] == "COINCIDE" for i in items),
    "coherencia_entre_registros": coherencia,
    "cambios_en_codigo_de_inferencia_despues_del_commit_registrado": {k: (v or "sin cambios") for k, v in cambios.items()},
    "etiquetas": [dict(zip(("etiqueta", "fecha_etiquetador", "commit"), e.split("|"))) for e in etiquetas.splitlines()],
    "evidencia_temporal_externa": {
        "fuente": "API de GitHub /repos/{owner}/{repo}/activity (marca de tiempo del servidor al recibir el push)",
        "archivo": "auditoria_pre_oe2/evidencias/github_actividad_pushes.json",
        "push_del_congelamiento": push_cong,
        "interpretacion": ("La marca del servidor acredita que el registro de congelamiento y los pesos referidos por su "
                           "SHA-256 existían en GitHub en esa fecha. No acredita que se haya compartido con el asesor (H3)."),
    },
    "observaciones": [
        "El registro cita commit_git 4d19413 (HEAD al momento de escribirlo); el registro y requirements.lock se versionaron en el commit siguiente 6ff61d7 (etiqueta modelo-congelado).",
        "El registro no fija el modo numérico de inferencia (AMP/FP16 frente a FP32) ni la precisión de comparación con τ; ver controles_desarrollo.json (hallazgos NUEVO-03 y NUEVO-04).",
        "Los hashes acreditan integridad, no antigüedad (O42).",
        "Los pesos se mantienen fuera de Git (.gitignore); su integridad se verifica por SHA-256 frente al registro.",
    ],
    "h3": {"estado": "PENDIENTE", "evidencia": "No existe constancia fechada de que el registro se haya compartido con el asesor.",
           "accion": "Los tesistas deben remitir el expediente H3 (auditoria_pre_oe2/plantillas/H3_*) al asesor y conservar la constancia."},
}
(AUD / "07_Verificacion_congelamiento.json").write_bytes((json.dumps(res, ensure_ascii=False, indent=1) + "\n").encode())

# inventario general de hashes (sin datos crudos de imágenes)
inv = []
for patron in ("registros/*.json", "registros/*.csv", "registros/*.txt", "registros/*.md", "registros/*.log",
               "registros/figuras/*", "configs/*.yaml", "entorno/*", "src/**/*.py", "tests/*.py", "docs/*.md",
               "docs/calculos/*", "modelo_congelado/*.pt", "modelo_congelado/*.onnx", "runs/*/mejor.pt",
               "runs/*/pred_validacion.csv", "runs/*/meta.json", "runs/*/historial.csv",
               "data/demo/*", "auditoria_pre_oe2/00_respaldos/*"):
    for p in sorted(RAIZ.glob(patron)):
        if p.is_file() and "__pycache__" not in p.parts and p.name not in ("clave_web.txt", "enlace_presentacion.txt"):
            inv.append({"ruta": p.relative_to(RAIZ).as_posix(), "bytes": p.stat().st_size, "sha256": sha(p)})
buf = io.StringIO(newline="")
w = csv.DictWriter(buf, fieldnames=["ruta", "bytes", "sha256"], lineterminator="\n")
w.writeheader()
w.writerows(inv)
(AUD / "manifiestos/inventario_hashes_inicial.csv").write_bytes(buf.getvalue().encode())
print(json.dumps({k: res[k] for k in ("todos_coinciden", "coherencia_entre_registros",
                                       "cambios_en_codigo_de_inferencia_despues_del_commit_registrado")}, ensure_ascii=False, indent=1))
print([(i["elemento"], i["resultado"]) for i in items])
print("inventario:", len(inv), "archivos")
sys.exit(0 if res["todos_coinciden"] else 1)
