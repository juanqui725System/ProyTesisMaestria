"""Ingreso, registro y salida."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import consentimiento, esquemas, limitador
from ..base_datos import obtener_bd
from ..modelos import (
    CodigoInscripcion, Identidad, SesionAcceso, Usuario, ahora,
)
from ..seguridad import (
    abrir_sesion, clave_correcta, huella, portador, proteger_clave,
)
from ..tiempo import en_utc

router = APIRouter(tags=["acceso"])


def respuesta_de_ingreso(bd, usuario):
    return {
        "ficha": abrir_sesion(bd, usuario), "rol": usuario.rol,
        "codigo": usuario.codigo,
        "correo": usuario.identidad.correo if usuario.identidad else None,
    }


@router.post("/acceso")
def acceder(datos: esquemas.Acceso, bd: Session = Depends(obtener_bd)):
    """Se ingresa con el correo o con el código anónimo."""
    entrada = datos.codigo.strip()
    clave = entrada.lower()
    limitador.ingresos.comprobar(clave)
    if "@" in entrada:
        usuario = bd.scalar(
            select(Usuario).join(Identidad).where(Identidad.correo == clave))
    else:
        usuario = bd.scalar(select(Usuario).where(Usuario.codigo == entrada))
    if not usuario or not usuario.activo or not clave_correcta(
            datos.clave, usuario.clave):
        limitador.ingresos.fallo(clave)
        raise HTTPException(401, "Correo o clave incorrectos.")
    limitador.ingresos.acierto(clave)
    return respuesta_de_ingreso(bd, usuario)


@router.get("/consentimiento")
def ver_consentimiento():
    return {"version": consentimiento.VERSION, "texto": consentimiento.TEXTO}


def siguiente_codigo(bd):
    """Código anónimo para la investigación: est-001, est-002..."""
    mayor = 0
    for codigo in bd.scalars(
            select(Usuario.codigo).where(Usuario.codigo.like("est-%"))):
        numero = codigo[4:]
        if numero.isdigit():
            mayor = max(mayor, int(numero))
    return f"est-{mayor + 1:03d}"


@router.post("/registro", status_code=201)
def registrarse(datos: esquemas.Registro, bd: Session = Depends(obtener_bd)):
    """Registro de un estudiante con el código de inscripción de su paralelo."""
    if not datos.consentimiento or (
            datos.version_consentimiento != consentimiento.VERSION):
        raise HTTPException(
            422, "Debes aceptar el consentimiento para registrarte.")
    limitador.inscripciones.comprobar("codigos")
    inscripcion = bd.scalar(select(CodigoInscripcion).where(
        CodigoInscripcion.codigo == datos.codigo_inscripcion.strip().upper()))
    if (not inscripcion or not inscripcion.activo or (
            inscripcion.vence and en_utc(inscripcion.vence) <= ahora())):
        limitador.inscripciones.fallo("codigos")
        raise HTTPException(
            422, "El código de inscripción no es válido o ya venció.")
    # Solo con un código válido se informa si el correo ya existe.
    if bd.scalar(select(Identidad.id).where(Identidad.correo == datos.correo)):
        raise HTTPException(409, "Ese correo ya está registrado. Ingresa.")

    for _ in range(5):  # otro registro simultáneo podría tomar el mismo código
        usuario = Usuario(
            codigo=siguiente_codigo(bd), clave=proteger_clave(datos.clave),
            rol="estudiante", grupo_id=inscripcion.grupo_id)
        usuario.identidad = Identidad(
            correo=datos.correo, codigo_inscripcion_id=inscripcion.id,
            consentimiento_version=consentimiento.VERSION)
        bd.add(usuario)
        try:
            bd.commit()
            return respuesta_de_ingreso(bd, usuario)
        except IntegrityError:
            bd.rollback()
            if bd.scalar(select(Identidad.id).where(
                    Identidad.correo == datos.correo)):
                raise HTTPException(
                    409, "Ese correo ya está registrado. Ingresa.")
    raise HTTPException(503, "No se pudo completar el registro. Inténtalo otra vez.")


@router.post("/salir", status_code=204)
def salir(
    credenciales: HTTPAuthorizationCredentials | None = Depends(portador),
    bd: Session = Depends(obtener_bd),
):
    if credenciales:
        bd.execute(delete(SesionAcceso).where(
            SesionAcceso.huella == huella(credenciales.credentials)
        ))
        bd.commit()
