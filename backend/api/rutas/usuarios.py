"""Grupos y usuarios. Solo para docentes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from .. import esquemas
from ..base_datos import obtener_bd
from ..modelos import (
    CodigoInscripcion, Entrega, Grupo, Identidad, SesionAcceso, Usuario,
)
from ..seguridad import proteger_clave, solo_docente
from .comun import guardar

router = APIRouter(tags=["usuarios"], dependencies=[Depends(solo_docente)])


def exigir_grupo(bd, grupo_id):
    if grupo_id is not None and not bd.get(Grupo, grupo_id):
        raise HTTPException(404, "El grupo no existe.")


def conteos_del_grupo(bd, grupo_id):
    """Estudiantes del grupo, códigos de inscripción y si ya hay entregas."""
    estudiantes = bd.scalar(
        select(func.count()).select_from(Usuario)
        .where(Usuario.grupo_id == grupo_id))
    codigos = bd.scalar(
        select(func.count()).select_from(CodigoInscripcion)
        .where(CodigoInscripcion.grupo_id == grupo_id))
    con_entregas = bd.scalar(
        select(Entrega.id).join(Usuario, Entrega.usuario_id == Usuario.id)
        .where(Usuario.grupo_id == grupo_id).limit(1)) is not None
    return estudiantes, codigos, con_entregas


@router.get("/grupos")
def listar_grupos(bd: Session = Depends(obtener_bd)):
    filas = []
    for g in bd.scalars(select(Grupo).order_by(Grupo.id)):
        estudiantes, codigos, con_entregas = conteos_del_grupo(bd, g.id)
        filas.append({
            "id": g.id, "nombre": g.nombre, "tipo": g.tipo,
            "estudiantes": estudiantes, "codigos": codigos,
            "con_entregas": con_entregas,
        })
    return filas


@router.post("/grupos", status_code=201)
def crear_grupo(datos: esquemas.GrupoNuevo, bd: Session = Depends(obtener_bd)):
    grupo = guardar(bd, Grupo(**datos.model_dump()), "Ese grupo ya existe.")
    return {"id": grupo.id}


@router.patch("/grupos/{grupo_id}", status_code=204)
def cambiar_grupo(
    grupo_id: int,
    datos: esquemas.GrupoCambio,
    bd: Session = Depends(obtener_bd),
):
    """El nombre se corrige siempre. El tipo no cambia si ya hay entregas."""
    grupo = bd.get(Grupo, grupo_id)
    if not grupo:
        raise HTTPException(404, "El grupo no existe.")
    if datos.tipo is not None and datos.tipo != grupo.tipo:
        if conteos_del_grupo(bd, grupo_id)[2]:
            raise HTTPException(
                409, "Los estudiantes de este grupo ya enviaron entregas. "
                     "Cambiar su tipo alteraría la comparación entre grupos: "
                     "crea otro grupo.")
        grupo.tipo = datos.tipo
    if datos.nombre is not None:
        grupo.nombre = datos.nombre.strip()
    try:
        bd.commit()
    except IntegrityError:
        bd.rollback()
        raise HTTPException(409, "Ese grupo ya existe.")


@router.delete("/grupos/{grupo_id}", status_code=204)
def eliminar_grupo(grupo_id: int, bd: Session = Depends(obtener_bd)):
    """Solo un grupo vacío: sin estudiantes ni códigos de inscripción."""
    grupo = bd.get(Grupo, grupo_id)
    if not grupo:
        raise HTTPException(404, "El grupo no existe.")
    estudiantes, codigos, _ = conteos_del_grupo(bd, grupo_id)
    if estudiantes or codigos:
        raise HTTPException(
            409, "El grupo tiene estudiantes o códigos de inscripción. Mueve a "
                 "los estudiantes a otro grupo y elimina sus códigos primero.")
    bd.delete(grupo)
    bd.commit()


@router.get("/usuarios")
def listar_usuarios(bd: Session = Depends(obtener_bd)):
    consulta = (
        select(Usuario).options(selectinload(Usuario.identidad))
        .order_by(Usuario.codigo)
    )
    return [
        {"id": u.id, "codigo": u.codigo, "rol": u.rol, "grupo_id": u.grupo_id,
         "activo": u.activo,
         "correo": u.identidad.correo if u.identidad else None,
         "creado": u.creado}
        for u in bd.scalars(consulta)
    ]


@router.post("/usuarios", status_code=201)
def crear_usuario(datos: esquemas.UsuarioNuevo, bd: Session = Depends(obtener_bd)):
    exigir_grupo(bd, datos.grupo_id)
    usuario = Usuario(**datos.model_dump(exclude={"clave"}),
                      clave=proteger_clave(datos.clave))
    guardar(bd, usuario, "Ese código ya existe.")
    return {"id": usuario.id}


@router.patch("/usuarios/{usuario_id}", status_code=204)
def cambiar_usuario(
    usuario_id: int,
    datos: esquemas.UsuarioCambio,
    bd: Session = Depends(obtener_bd),
):
    """Cambia solo los campos enviados: código, correo, grupo, clave o bloqueo.

    Las entregas se asocian al estudiante por su número interno, así que cambiar
    el código o el correo no altera su historial.
    """
    usuario = bd.get(Usuario, usuario_id)
    if not usuario or usuario.rol != "estudiante":
        raise HTTPException(404, "El estudiante no existe.")
    if datos.codigo is not None:
        nuevo = datos.codigo.strip()
        if nuevo != usuario.codigo and bd.scalar(
                select(Usuario.id).where(Usuario.codigo == nuevo)):
            raise HTTPException(409, "Ese código ya existe.")
        usuario.codigo = nuevo
    if datos.correo is not None:
        if not usuario.identidad:
            raise HTTPException(
                409, "Esta cuenta se creó manualmente y no tiene correo.")
        if datos.correo != usuario.identidad.correo and bd.scalar(
                select(Identidad.id).where(Identidad.correo == datos.correo)):
            raise HTTPException(409, "Ese correo ya está registrado.")
        usuario.identidad.correo = datos.correo
    if "grupo_id" in datos.model_fields_set:
        exigir_grupo(bd, datos.grupo_id)
        usuario.grupo_id = datos.grupo_id
    if datos.activo is not None:
        usuario.activo = datos.activo
    if datos.clave is not None:
        usuario.clave = proteger_clave(datos.clave)
    if datos.clave is not None or datos.activo is False:
        # Una clave nueva o un bloqueo cierran las sesiones abiertas.
        bd.execute(delete(SesionAcceso).where(
            SesionAcceso.usuario_id == usuario.id
        ))
    try:
        bd.commit()
    except IntegrityError:
        bd.rollback()
        raise HTTPException(409, "Ese código ya existe.")
