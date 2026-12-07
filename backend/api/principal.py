"""Aplicación web. Inicio: uvicorn api.principal:app --reload"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from .base_datos import motor
from .migraciones import preparar_base
from .rutas import (
    acceso, cursos, docentes, entregas, exportar, inscripciones, mi_panel,
    panel, practicas, retroalimentaciones, usuarios,
)


@asynccontextmanager
async def ciclo_de_vida(app):
    preparar_base(motor)
    yield


app = FastAPI(title="Evaluador de prácticas", lifespan=ciclo_de_vida)
for modulo in (
    acceso, usuarios, practicas, entregas, retroalimentaciones, panel,
    mi_panel, inscripciones, cursos, docentes, exportar,
):
    app.include_router(modulo.router)
