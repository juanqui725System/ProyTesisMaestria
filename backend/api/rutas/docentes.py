"""Cuentas de docentes. Solo para administradores."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from .. import consentimiento, esquemas
from ..base_datos import obtener_bd
from ..modelos import CursoDocente, Identidad, SesionAcceso, Usuario
from ..permisos import solo_administrador
from ..seguridad import proteger_clave
from .comun import guardar
from .cursos import nombre_completo

router = APIRouter(tags=["docentes"], dependencies=[Depends(solo_administrador)])


def siguiente_codigo(bd):
    mayor = 0
    for codigo in bd.scalars(
            select(Usuario.codigo).where(Usuario.codigo.like("doc-%"))):
        if codigo[4:].isdigit():
            mayor = max(mayor, int(codigo[4:]))
    return f"doc-{mayor + 1:03d}"


def ver(bd, usuario):
    return {
        "id": usuario.id, "codigo": usuario.codigo,
        "correo": usuario.identidad.correo if usuario.identidad else None,
        "nombre": nombre_completo(usuario), "activo": usuario.activo,
        "administrador": usuario.administrador,
        "cursos": bd.scalar(select(func.count()).select_from(CursoDocente)
                            .where(CursoDocente.usuario_id == usuario.id)),
    }


@router.get("/docentes")
def listar(bd: Session = Depends(obtener_bd)):
    docentes = bd.scalars(
        select(Usuario).where(Usuario.rol == "docente")
        .options(selectinload(Usuario.identidad)).order_by(Usuario.id))
    return [ver(bd, d) for d in docentes]


@router.post("/docentes", status_code=201)
def crear(datos: esquemas.DocenteNuevo, bd: Session = Depends(obtener_bd)):
    if bd.scalar(select(Identidad.id).where(Identidad.correo == datos.correo)):
        raise HTTPException(409, "Ese correo ya está registrado.")
    usuario = Usuario(
        codigo=siguiente_codigo(bd), clave=proteger_clave(datos.clave),
        rol="docente", administrador=datos.administrador)
    usuario.identidad = Identidad(
        correo=datos.correo, nombres=datos.nombres, apellidos=datos.apellidos,
        # Un docente no pasa por el registro de estudiantes.
        consentimiento_version="no aplica")
    guardar(bd, usuario, "No se pudo crear la cuenta. Inténtalo otra vez.")
    return ver(bd, usuario)


@router.patch("/docentes/{usuario_id}", status_code=204)
def cambiar(
    usuario_id: int,
    datos: esquemas.DocenteCambio,
    administrador: Usuario = Depends(solo_administrador),
    bd: Session = Depends(obtener_bd),
):
    usuario = bd.get(Usuario, usuario_id)
    if not usuario or usuario.rol != "docente":
        raise HTTPException(404, "El docente no existe.")
    quita_permiso = datos.administrador is False and usuario.administrador
    bloquea = datos.activo is False and usuario.activo
    if usuario.id == administrador.id and (quita_permiso or bloquea):
        raise HTTPException(
            409, "No puedes quitarte tus propios permisos ni bloquear tu cuenta.")
    if quita_permiso and bd.scalar(select(func.count()).select_from(Usuario)
                                   .where(Usuario.administrador)) <= 1:
        raise HTTPException(409, "Debe haber al menos un administrador.")
    if datos.administrador is not None:
        usuario.administrador = datos.administrador
    if datos.activo is not None:
        usuario.activo = datos.activo
    if datos.clave is not None:
        usuario.clave = proteger_clave(datos.clave)
    if datos.clave is not None or datos.activo is False:
        bd.execute(delete(SesionAcceso).where(
            SesionAcceso.usuario_id == usuario.id))
    bd.commit()
