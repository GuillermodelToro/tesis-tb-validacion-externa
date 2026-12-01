"""Extrae el texto de un DOCX (párrafos y celdas, en orden) con índice, para auditoría de solo lectura."""
import sys, docx
from docx.oxml.ns import qn
src, dst = sys.argv[1], sys.argv[2]
D = docx.Document(src)
out = []
def T(e): return "".join(t.text or "" for t in e.iter(qn("w:t")))
for i, e in enumerate(D.element.body):
    if e.tag == qn("w:p"):
        ps = e.find(qn("w:pPr") + "/" + qn("w:pStyle"))
        st = ps.get(qn("w:val")) if ps is not None else ""
        t = T(e).strip()
        if t: out.append(f"{i}\t{st}\t{t}")
    elif e.tag == qn("w:tbl"):
        for r, tr in enumerate(e.iter(qn("w:tr"))):
            out.append(f"{i}\tTBL r{r}\t" + " | ".join(T(tc).strip() for tc in tr.findall(qn("w:tc"))))
open(dst, "w", encoding="utf-8").write("\n".join(out))
print(dst, len(out))
