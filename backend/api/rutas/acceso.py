"""Ingreso, registro y salida."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import consentimiento, esquemas, limitador
from ..base_datos import obtener_bd
from ..modelos import (
    CodigoInscripcion, Identidad, Matricula, SesionAcceso, Usuario, ahora,
)
from ..permisos import grupo_en_el_curso
from ..seguridad import (
    abrir_sesion, clave_correcta, huella, portador, proteger_clave,
    usuario_actual,
)
from ..tiempo import en_utc

router = APIRouter(tags=["acceso"])

CODIGO_NO_VALIDO = "El código de inscripción no es válido o ya venció."


def respuesta_de_ingreso(bd, usuario):
    identidad = usuario.identidad
    nombre = f"{identidad.nombres} {identidad.apellidos}".strip() \
        if identidad else ""
    return {
        "ficha": abrir_sesion(bd, usuario), "rol": usuario.rol,
        "administrador": usuario.administrador,
        "codigo": usuario.codigo,
        "correo": identidad.correo if identidad else None,
        "nombre": nombre or None,
        "apodo": (identidad.apodo or None) if identidad else None,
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


def buscar_inscripcion(bd, texto):
    """El código debe existir, estar activo, no haber vencido y ser de un curso
    activo. Los errores se cuentan para frenar a quien los adivine."""
    limitador.inscripciones.comprobar("codigos")
    inscripcion = bd.scalar(select(CodigoInscripcion).where(
        CodigoInscripcion.codigo == texto.strip().upper()))
    if (not inscripcion or not inscripcion.activo
            or not inscripcion.grupo.curso.activo or (
                inscripcion.vence and en_utc(inscripcion.vence) <= ahora())):
        limitador.inscripciones.fallo("codigos")
        raise HTTPException(422, CODIGO_NO_VALIDO)
    return inscripcion


@router.post("/registro", status_code=201)
def registrarse(datos: esquemas.Registro, bd: Session = Depends(obtener_bd)):
    """Registro de un estudiante con el código de inscripción de su paralelo."""
    if not datos.consentimiento or (
            datos.version_consentimiento != consentimiento.VERSION):
        raise HTTPException(
            422, "Debes aceptar el consentimiento para registrarte.")
    inscripcion = buscar_inscripcion(bd, datos.codigo_inscripcion)
    ya_existe = ("Ese correo ya tiene una cuenta. Ingresa y usa «Unirme a otro "
                 "curso» con este código.")
    # Solo con un código válido se informa si el correo ya existe.
    if bd.scalar(select(Identidad.id).where(Identidad.correo == datos.correo)):
        raise HTTPException(409, ya_existe)

    for _ in range(5):  # otro registro simultáneo podría tomar el mismo código
        usuario = Usuario(
            codigo=siguiente_codigo(bd), clave=proteger_clave(datos.clave),
            rol="estudiante")
        usuario.identidad = Identidad(
            correo=datos.correo, nombres=datos.nombres,
            apellidos=datos.apellidos, apodo=datos.apodo,
            codigo_inscripcion_id=inscripcion.id,
            consentimiento_version=consentimiento.VERSION)
        usuario.matriculas = [Matricula(
            grupo_id=inscripcion.grupo_id, codigo_inscripcion_id=inscripcion.id)]
        bd.add(usuario)
        try:
            bd.commit()
            return respuesta_de_ingreso(bd, usuario)
        except IntegrityError:
            bd.rollback()
            if bd.scalar(select(Identidad.id).where(
                    Identidad.correo == datos.correo)):
                raise HTTPException(409, ya_existe)
    raise HTTPException(503, "No se pudo completar el registro. Inténtalo otra vez.")


@router.post("/unirse", status_code=201)
def unirse_a_otro_curso(
    datos: esquemas.Unirse,
    usuario: Usuario = Depends(usuario_actual),
    bd: Session = Depends(obtener_bd),
):
    """Un estudiante con cuenta se inscribe en otro curso con su código."""
    if usuario.rol != "estudiante":
        raise HTTPException(403, "Solo para estudiantes.")
    inscripcion = buscar_inscripcion(bd, datos.codigo_inscripcion)
    curso = inscripcion.grupo.curso
    actual = grupo_en_el_curso(bd, usuario.id, curso.id)
    if actual:
        retirado = not any(
            m.activa for m in usuario.matriculas if m.grupo_id == actual.id)
        raise HTTPException(
            409, "Tu docente te retiró de este curso. Consúltale."
            if retirado else "Ya estás inscrito en este curso.")
    bd.add(Matricula(usuario_id=usuario.id, grupo_id=inscripcion.grupo_id,
                     codigo_inscripcion_id=inscripcion.id))
    try:
        bd.commit()
    except IntegrityError:
        bd.rollback()
        raise HTTPException(409, "Ya estás inscrito en este curso.")
    return {"curso": curso.nombre, "gestion": curso.gestion,
            "paralelo": inscripcion.grupo.nombre}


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
