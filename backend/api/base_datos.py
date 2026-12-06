"""Conexión con la base de datos."""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

URL = os.environ.get(
    "URL_BD",
    "postgresql+psycopg://evaluador:evaluador_local@127.0.0.1:5433/evaluador",
)

motor = create_engine(URL, pool_pre_ping=True)
Sesion = sessionmaker(motor, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def obtener_bd():
    with Sesion() as bd:
        yield bd
