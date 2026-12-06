"""Lee `backend/.env`. Las variables ya definidas en el sistema tienen prioridad."""

import os
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent.parent / ".env"


def cargar_entorno(archivo=ARCHIVO):
    if not archivo.is_file():
        return
    # utf-8-sig: el Bloc de notas puede agregar una marca al inicio.
    for linea in archivo.read_text(encoding="utf-8-sig").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        nombre, valor = linea.split("=", 1)
        valor = valor.strip().strip("\"'")
        if valor:
            os.environ.setdefault(nombre.strip(), valor)
