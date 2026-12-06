"""Códigos de inscripción. Solo para docentes."""

import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from .. import esquemas
from ..base_datos import obtener_bd
from ..modelos import CodigoInscripcion, Grupo, Identidad, ahora
from ..seguridad import solo_docente
from ..tiempo import ZONA, en_utc, fin_del_dia
from .comun import guardar

router = APIRouter(tags=["inscripciones"], dependencies=[Depends(solo_docente)])

# Sin letras y números que se confunden (0/O, 1/I/L).
ALFABETO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def generar(bd):
    for _ in range(10):
        texto = "".join(secrets.choice(ALFABETO) for _ in range(8))
        texto = f"{texto[:4]}-{texto[4:]}"
        if not bd.scalar(
                select(CodigoInscripcion.id).where(CodigoInscripcion.codigo == texto)):
            return texto
    raise HTTPException(503, "No se pudo generar el código. Inténtalo otra vez.")


def fecha_de_vencimiento(vence):
    """El último día válido, en hora de Bolivia."""
    if vence is None:
        return None
    return (en_utc(vence).astimezone(ZONA) - timedelta(seconds=1)).date()


def ver(inscripcion, registrados):
    vence = inscripcion.vence
    vencido = vence is not None and en_utc(vence) <= ahora()
    return {
        "id": inscripcion.id, "codigo": inscripcion.codigo,
        "grupo_id": inscripcion.grupo_id, "grupo": inscripcion.grupo.nombre,
        "activo": inscripcion.activo,
        "vence": fecha_de_vencimiento(vence),
        "vigente": inscripcion.activo and not vencido,
        "registrados": registrados.get(inscripcion.id, 0),
    }


def contar_registrados(bd):
    filas = bd.execute(
        select(Identidad.codigo_inscripcion_id, func.count())
        .where(Identidad.codigo_inscripcion_id.is_not(None))
        .group_by(Identidad.codigo_inscripcion_id)
    )
    return dict(filas.all())


@router.get("/inscripciones")
def listar(bd: Session = Depends(obtener_bd)):
    registrados = contar_registrados(bd)
    consulta = (
        select(CodigoInscripcion)
        .options(selectinload(CodigoInscripcion.grupo))
        .order_by(CodigoInscripcion.id.desc())
    )
    return [ver(i, registrados) for i in bd.scalars(consulta)]


@router.post("/inscripciones", status_code=201)
def crear(datos: esquemas.InscripcionNueva, bd: Session = Depends(obtener_bd)):
    if not bd.get(Grupo, datos.grupo_id):
        raise HTTPException(404, "El grupo no existe.")
    if datos.vence and fin_del_dia(datos.vence) <= ahora():
        raise HTTPException(422, "La fecha de vencimiento ya pasó.")
    inscripcion = CodigoInscripcion(
        codigo=generar(bd), grupo_id=datos.grupo_id,
        vence=fin_del_dia(datos.vence) if datos.vence else None)
    guardar(bd, inscripcion, "No se pudo crear el código. Inténtalo otra vez.")
    return ver(inscripcion, {})


@router.patch("/inscripciones/{inscripcion_id}", status_code=204)
def cambiar(
    inscripcion_id: int,
    datos: esquemas.InscripcionCambio,
    bd: Session = Depends(obtener_bd),
):
    inscripcion = bd.get(CodigoInscripcion, inscripcion_id)
    if not inscripcion:
        raise HTTPException(404, "El código no existe.")
    if datos.activo is not None:
        inscripcion.activo = datos.activo
    if "vence" in datos.model_fields_set:
        if datos.vence and fin_del_dia(datos.vence) <= ahora():
            raise HTTPException(422, "La fecha de vencimiento ya pasó.")
        inscripcion.vence = fin_del_dia(datos.vence) if datos.vence else None
    bd.commit()


@router.delete("/inscripciones/{inscripcion_id}", status_code=204)
def eliminar(inscripcion_id: int, bd: Session = Depends(obtener_bd)):
    """Solo si nadie se registró con él; si no, se desactiva."""
    inscripcion = bd.get(CodigoInscripcion, inscripcion_id)
    if not inscripcion:
        raise HTTPException(404, "El código no existe.")
    if contar_registrados(bd).get(inscripcion_id, 0):
        raise HTTPException(
            409, "Ya hay estudiantes registrados con este código. "
                 "Puedes desactivarlo.")
    bd.delete(inscripcion)
    bd.commit()
