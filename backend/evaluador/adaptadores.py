"""Un adaptador describe cómo compilar y ejecutar un lenguaje."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Adaptador:
    imagen: str
    archivo_fuente: str
    compilar: tuple
    ejecutar: tuple


ADAPTADORES = {
    "cpp": Adaptador(
        imagen="gcc:14",
        archivo_fuente="main.cpp",
        compilar=(
            "g++", "-std=c++17", "-O2", "-Wall", "-Wextra",
            "/src/main.cpp", "-o", "/work/programa",
        ),
        ejecutar=("/work/programa",),
    ),
}
