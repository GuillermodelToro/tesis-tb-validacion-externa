"""Manifiesto final SHA-256 de auditoria_pre_oe2/ y de los archivos del repositorio tocados por la auditoría."""
import csv, hashlib, io
from pathlib import Path
R = Path(__file__).resolve().parents[2]
A = R / "auditoria_pre_oe2"
extra = ["src/evaluacion/delong.py", "src/evaluacion/contrastes.py", "src/evaluacion/calibracion.py",
         "src/evaluacion/preparacion_futura.py", "tests/test_auditoria_estadistica.py",
         "tests/test_auditoria_integridad.py", "tests/test_preparacion_futura.py",
         "modelo_congelado/principal.pt", "modelo_congelado/principal.onnx",
         "registros/registro_congelamiento.json", "registros/umbrales.json", "registros/seleccion.json", "data/splits/particion.csv"]
salida = A / "manifiestos" / "manifiesto_final_sha256.csv"
filas = []
for p in sorted([*A.rglob("*")] + [R / e for e in extra]):
    if p.is_file() and p != salida and "__pycache__" not in p.parts:
        filas.append((p.relative_to(R).as_posix(), p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()))
b = io.StringIO(newline="")
w = csv.writer(b, lineterminator="\n"); w.writerow(["ruta", "bytes", "sha256"]); w.writerows(filas)
salida.write_text(b.getvalue(), encoding="utf-8")
print(len(filas), "archivos ->", salida.relative_to(R))
