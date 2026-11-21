"""Paso 5.1: desidentificación de metadatos DICOM con bitácora de cambios.

- Elimina o reemplaza los identificadores directos de la lista configurada (`configs/datos.yaml`,
  `dicom.desidentificacion`), sustituye PatientID por el código de estudio y elimina todas las
  etiquetas privadas y las secuencias de otros pacientes.
- Registra cada cambio (etiqueta, acción). **Nunca** registra el valor original.
- No detecta texto incrustado en los píxeles: marca `BurnedInAnnotation` y toda imagen sin esa
  etiqueta como `revision_visual = pendiente`. La revisión visual la hace el personal autorizado
  del hospital (Cap. III, consideraciones éticas).

Este código se ejecuta solo en el entorno que autorice el protocolo aprobado. En este repositorio
solo se prueba con los archivos de ejemplo de `pydicom.data`.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pydicom

ELIMINAR = [
    "PatientName", "PatientBirthDate", "PatientBirthTime", "PatientAddress", "PatientTelephoneNumbers",
    "OtherPatientIDs", "OtherPatientNames", "OtherPatientIDsSequence", "PatientMotherBirthName",
    "MilitaryRank", "MedicalRecordLocator", "EthnicGroup", "PatientComments", "ReferringPhysicianName",
    "ReferringPhysicianAddress", "ReferringPhysicianTelephoneNumbers", "PerformingPhysicianName",
    "OperatorsName", "PhysiciansOfRecord", "NameOfPhysiciansReadingStudy", "RequestingPhysician",
    "InstitutionName", "InstitutionAddress", "InstitutionalDepartmentName", "StationName",
    "AccessionNumber", "StudyID", "IssuerOfPatientID", "DeviceSerialNumber", "RequestAttributesSequence",
]
REEMPLAZAR_UID = ["StudyInstanceUID", "SeriesInstanceUID", "SOPInstanceUID", "FrameOfReferenceUID"]


@dataclass
class Bitacora:
    codigo_estudio: str
    cambios: list[tuple[str, str]] = field(default_factory=list)
    revision_visual: str = "pendiente"


def desidentificar(ds: pydicom.Dataset, codigo_estudio: str, sal_uid: str) -> Bitacora:
    """Modifica `ds` en el sitio y devuelve la bitácora."""
    b = Bitacora(codigo_estudio)
    for kw in ELIMINAR:
        if kw in ds:
            delattr(ds, kw)
            b.cambios.append((kw, "eliminado"))
    ds.PatientID = codigo_estudio
    b.cambios.append(("PatientID", "reemplazado por código de estudio"))
    for kw in REEMPLAZAR_UID:
        if kw in ds:
            nuevo = pydicom.uid.generate_uid(entropy_srcs=[sal_uid, codigo_estudio, kw, str(ds.get(kw))])
            setattr(ds, kw, nuevo)
            if kw == "SOPInstanceUID" and hasattr(ds, "file_meta"):
                ds.file_meta.MediaStorageSOPInstanceUID = nuevo
            b.cambios.append((kw, "reemplazado por UID derivado"))
    n_priv = sum(1 for e in ds if e.tag.is_private)
    if n_priv:
        ds.remove_private_tags()
        b.cambios.append(("etiquetas_privadas", f"eliminadas ({n_priv})"))
    ds.PatientIdentityRemoved = "YES"
    ds.DeidentificationMethod = "tesis-tb-validacion-externa/desidentificacion.py"
    b.revision_visual = "pendiente"      # texto incrustado: siempre requiere revisión visual
    return b
