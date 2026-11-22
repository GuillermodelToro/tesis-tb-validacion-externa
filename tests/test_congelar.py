"""Paso 3.3: copia en solo lectura y detección de cambios en los pesos congelados."""
import os

from src.comun import sha256_archivo
from src.modelos.congelar import copiar_solo_lectura


def test_copia_solo_lectura_y_sha(tmp_path):
    origen = tmp_path / "mejor.pt"
    origen.write_bytes(b"pesos")
    destino = tmp_path / "congelado" / "principal.pt"
    copiar_solo_lectura(origen, destino)
    assert sha256_archivo(destino) == sha256_archivo(origen)
    assert not os.access(destino, os.W_OK)
    copiar_solo_lectura(origen, destino)          # recongelar el mismo archivo no falla
    assert not os.access(destino, os.W_OK)
