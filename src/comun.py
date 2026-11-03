"""Utilidades comunes: configuración YAML y hashes."""
from __future__ import annotations

import hashlib
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]


def cargar_config(nombre: str) -> dict:
    """Lee configs/<nombre>.yaml."""
    with open(RAIZ / "configs" / f"{nombre}.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def ruta(rel: str | Path) -> Path:
    """Resuelve una ruta relativa a la raíz del repositorio."""
    p = Path(rel)
    return p if p.is_absolute() else RAIZ / p


def sha256_archivo(path: Path, bloque: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(bloque):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()
