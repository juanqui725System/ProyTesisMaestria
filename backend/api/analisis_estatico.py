"""Convierte el análisis estático en registros de la base de datos."""

import tempfile
from pathlib import Path

from evaluador.adaptadores import ADAPTADORES
from evaluador.analisis import LENGUAJES as LENGUAJES_ANALIZADOS, analizar

from .modelos import Analisis, Hallazgo

MEDIDAS = (
    "segundos", "total_alertas", "lineas_codigo", "total_funciones",
    "complejidad_maxima", "complejidad_promedio", "duplicacion",
)


def limpiar(texto):
    """PostgreSQL no admite el carácter nulo."""
    return texto.replace("\x00", "�")


def crear_analisis(entrega):
    """Un fallo del análisis se registra, pero no anula la evaluación. Si el
    lenguaje no tiene análisis estático (Pascal), no se crea registro: quedan
    sin medir, no en cero."""
    if entrega.lenguaje not in LENGUAJES_ANALIZADOS:
        return None
    try:
        with tempfile.TemporaryDirectory(prefix="entrega-") as carpeta:
            fuente = Path(carpeta, ADAPTADORES[entrega.lenguaje].archivo_fuente)
            fuente.write_bytes(entrega.codigo.encode("utf-8"))
            informe = analizar(entrega.lenguaje, fuente)
        return Analisis(
            estado="completo",
            herramientas=informe["herramientas"][:100],
            funciones=informe["funciones"],
            hallazgos=[
                Hallazgo(
                    linea=h["linea"], columna=h["columna"],
                    severidad=h["severidad"][:20], regla=h["regla"][:80],
                    mensaje=limpiar(h["mensaje"]),
                )
                for h in informe["hallazgos"]
            ],
            **{medida: informe[medida] for medida in MEDIDAS},
        )
    except Exception as error:
        return Analisis(
            estado="fallo",
            fallo=limpiar(f"{type(error).__name__}: {error}"),
        )
