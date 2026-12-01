#!/usr/bin/env bash
# Genera el informe OE2: contenido (cambios controlados) -> campos/PDF (Word) -> páginas -> repetir hasta estabilizar.
set -e
cd "$(dirname "$0")"
B="$(cd .. && pwd -W)/documentacion"
PY="env -u PYTHONPATH ../../../correcciones_v2/.venv/Scripts/python.exe"
PYM="env -u PYTHONPATH /c/Users/USUARIO/AppData/Local/Programs/Python/Python313/python.exe"
for i in 1 2 3; do
  $PY actualizar_informe.py
  mv Informe_de_Tesis_TB_HNERM_OE2.docx _sin_campos.docx; rm -f Informe_de_Tesis_TB_HNERM_OE2.pdf
  powershell -NoProfile -ExecutionPolicy Bypass -File campos.ps1 "$B/_sin_campos.docx" "$B/Informe_de_Tesis_TB_HNERM_OE2.docx" "$B/Informe_de_Tesis_TB_HNERM_OE2.pdf"
  rm -f _sin_campos.docx
  cp paginas.json _prev.json 2>/dev/null || echo '{}' > _prev.json
  $PYM paginas.py Informe_de_Tesis_TB_HNERM_OE2.pdf paginas.json 2>/dev/null
  if cmp -s paginas.json _prev.json; then echo "páginas estables (iteración $i)"; rm -f _prev.json; break; fi
done
