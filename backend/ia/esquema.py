"""Forma de la respuesta que debe devolver el modelo."""

from typing import Literal

from pydantic import BaseModel, Field

TipoObservacion = Literal[
    "compilacion", "error_logico", "ejecucion", "calidad", "buena_practica"
]


class ObservacionIA(BaseModel):
    tipo: TipoObservacion
    linea: int = Field(description="Línea del código; 0 si es general.")
    explicacion: str = Field(description="Qué ocurre y por qué.")
    sugerencia: str = Field(description="Cómo avanzar, sin dar la solución.")


class Informe(BaseModel):
    resumen: str = Field(description="Valoración general en dos o tres frases.")
    fortalezas: str = Field(description="Qué hizo bien; vacío si no hay nada.")
    observaciones: list[ObservacionIA]
