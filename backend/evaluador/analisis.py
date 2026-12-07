"""Análisis estático de una entrega, dentro de un contenedor aislado."""

import json
import shutil
import tempfile
from pathlib import Path

from . import contenedor
from .adaptadores import ADAPTADORES

IMAGEN = "evaluador-analisis:2"
# Pascal no tiene análisis estático: Lizard no lo admite.
LENGUAJES = ("cpp", "python", "java", "csharp")


def analizar(lenguaje, ruta_codigo):
    """Devuelve alertas y métricas. El código se lee, nunca se ejecuta."""
    if lenguaje not in LENGUAJES:
        raise contenedor.ErrorDelSistema(
            f"No hay análisis estático para: {lenguaje}")
    try:
        contenedor.verificar_imagen(IMAGEN)
    except contenedor.ErrorDelSistema as error:
        raise contenedor.ErrorDelSistema(
            f"No se puede usar la imagen '{IMAGEN}'. Comprueba que Docker esté "
            f"abierto y constrúyela desde backend con: "
            f"docker build -t {IMAGEN} analisis"
        ) from error

    archivo = ADAPTADORES[lenguaje].archivo_fuente
    with tempfile.TemporaryDirectory(prefix="analisis-") as carpeta:
        shutil.copyfile(ruta_codigo, Path(carpeta, archivo))
        resultado = contenedor.ejecutar(
            IMAGEN,
            ("python3", "/opt/analizar.py", f"/src/{archivo}"),
            [(carpeta, "/src", True)],
            segundos=30,
            memoria_mb=512,
        )
    if resultado.tiempo_agotado:
        raise contenedor.ErrorDelSistema("El análisis superó el tiempo límite.")
    if resultado.salida_excedida or resultado.codigo != 0:
        raise contenedor.ErrorDelSistema(
            f"El análisis falló (código {resultado.codigo}): "
            f"{resultado.errores.strip()[-500:]}")
    return {**json.loads(resultado.salida), "segundos": resultado.segundos}
