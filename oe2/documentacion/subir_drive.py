"""Sube el plan y el informe actualizados a Google Drive, convertidos en Google Docs (control de cambios -> sugerencias)."""
import json
import os
from pathlib import Path

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

TOK = Path(os.environ["LOCALAPPDATA"]) / "hermes" / "google_token.json"
PADRE = "1KLO708DEb3fx3cuF61DXbchx5xihw3og"   # Tesis TB - respaldos
R = Path(r"C:\Users\USUARIO\Documents\pfc2\tesis-tb-validacion-externa")
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
import sys
ARCH_LIMPIAS = [
    (R / "oe2/documentacion/limpias/Plan_de_Trabajo_TB_HNERM_limpio.docx",
     "Plan de Trabajo de Investigación TB-HNERM – versión limpia (cambios aceptados, 01-12-2026)"),
    (R / "oe2/documentacion/limpias/Informe_de_Tesis_TB_HNERM_OE2_limpio.docx",
     "Informe de Tesis TB-HNERM – versión limpia con OE2 y Grad-CAM (cambios aceptados, 01-12-2026)"),
]
ARCH = [
    (R / "auditoria_pre_oe2/documentos/Plan_de_Trabajo_TB_HNERM_corregido_auditoria_pre_OE2.docx",
     "Plan de Trabajo de Investigación TB-HNERM – corregido (auditoría pre-OE2, 01-12-2026)"),
    (R / "oe2/documentacion/Informe_de_Tesis_TB_HNERM_OE2.docx",
     "Informe de Tesis TB-HNERM – actualizado con OE2 y Grad-CAM (01-12-2026)"),
]

info = json.loads(TOK.read_text(encoding="utf-8"))
cred = Credentials.from_authorized_user_info(info)
if not cred.valid:
    cred.refresh(Request())
drive = build("drive", "v3", credentials=cred)
q = f"name='Entrega 01-12-2026 (auditoría pre-OE2 y OE2)' and '{PADRE}' in parents and trashed=false"
ex = drive.files().list(q=q, fields="files(id)").execute()["files"]
carpeta = ex[0]["id"] if ex else drive.files().create(body={"name": "Entrega 01-12-2026 (auditoría pre-OE2 y OE2)", "parents": [PADRE],
                                                             "mimeType": "application/vnd.google-apps.folder"}, fields="id").execute()["id"]
out = {"carpeta": f"https://drive.google.com/drive/folders/{carpeta}"}
lista = ARCH_LIMPIAS if "--limpias" in sys.argv else ARCH
for ruta, nombre in lista:
    for nom, conv in (((nombre, True),) if "--limpias" in sys.argv else ((nombre, True), (nombre + ".docx", False))):
        body = {"name": nom, "parents": [carpeta]}
        if conv:
            body["mimeType"] = "application/vnd.google-apps.document"
        f = drive.files().create(body=body, media_body=MediaFileUpload(str(ruta), mimetype=DOCX, resumable=True),
                                 fields="id,name,webViewLink,mimeType").execute()
        out[nom] = f["webViewLink"]
print(json.dumps(out, ensure_ascii=False, indent=1))
