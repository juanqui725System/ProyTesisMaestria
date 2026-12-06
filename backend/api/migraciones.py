"""Prepara la base al iniciar: crea las tablas y agrega las columnas nuevas.

`create_all` no modifica tablas existentes. Cada columna que se agregue a una
tabla ya creada debe anotarse aquí. No borra ni cambia datos.
"""

from sqlalchemy import inspect, text
from sqlalchemy.exc import DBAPIError

from . import modelos  # noqa: F401  (registra las tablas)
from .base_datos import Base

COLUMNAS_NUEVAS = (
    ("practicas", "formato_entrada", "TEXT NOT NULL DEFAULT ''"),
    ("practicas", "formato_salida", "TEXT NOT NULL DEFAULT ''"),
    ("usuarios", "activo", "BOOLEAN NOT NULL DEFAULT TRUE"),
)


def _existe(motor, tabla, columna):
    return any(c["name"] == columna for c in inspect(motor).get_columns(tabla))


def preparar_base(motor):
    Base.metadata.create_all(motor)
    for tabla, columna, definicion in COLUMNAS_NUEVAS:
        if _existe(motor, tabla, columna):
            continue
        try:
            with motor.begin() as conexion:
                conexion.execute(text(
                    f"ALTER TABLE {tabla} ADD COLUMN {columna} {definicion}"))
        except DBAPIError:
            # La API y el trabajador pueden arrancar a la vez.
            if not _existe(motor, tabla, columna):
                raise
