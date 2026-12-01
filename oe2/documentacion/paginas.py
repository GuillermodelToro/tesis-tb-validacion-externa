"""Calcula la página impresa de cada título de tabla y figura a partir del PDF renderizado por Word.

  python paginas.py <informe.pdf> <salida.json>   (requiere pymupdf)
"""
import json
import re
import sys

sys.path.insert(0, r"C:\Users\USUARIO\AppData\Local\hermes\cache\scratch\pdfmod")
import fitz  # noqa: E402

d = fitz.open(sys.argv[1])
pag = {}
for p in d:
    lineas = [l.strip() for l in p.get_text().splitlines() if l.strip()]
    num = next((l for l in lineas[:4] if re.fullmatch(r"\d{1,3}", l)), None)
    if num is None:
        continue
    for l in lineas:
        m = re.fullmatch(r"(Tabla|Figura) (\d+)\.", l)
        if m and f"{m[1]} {m[2]}" not in pag:
            pag[f"{m[1]} {m[2]}"] = int(num)
open(sys.argv[2], "w", encoding="utf-8").write(json.dumps(pag, ensure_ascii=False, indent=1))
print(len(pag), "títulos;", {k: pag[k] for k in list(pag)[:3]}, "...", {k: pag.get(k) for k in ("Tabla 16", "Figura 25", "Figura 28")})
