"""Contraseñas y sesiones de acceso."""

import hashlib
import hmac
import secrets
from datetime import timedelta, timezone

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .base_datos import obtener_bd
from .modelos import SesionAcceso, Usuario, ahora

DURACION = timedelta(hours=12)
portador = HTTPBearer(auto_error=False)


def _derivar(clave, sal):
    return hashlib.scrypt(clave.encode("utf-8"), salt=sal, n=2**14, r=8, p=1)


def proteger_clave(clave):
    sal = secrets.token_bytes(16)
    return f"{sal.hex()}:{_derivar(clave, sal).hex()}"


def clave_correcta(clave, guardada):
    sal, derivada = guardada.split(":")
    return hmac.compare_digest(_derivar(clave, bytes.fromhex(sal)).hex(), derivada)


def huella(ficha):
    return hashlib.sha256(ficha.encode("utf-8")).hexdigest()


def abrir_sesion(bd, usuario):
    """Devuelve la ficha de acceso. En la base solo se guarda su huella."""
    ficha = secrets.token_urlsafe(32)
    bd.add(SesionAcceso(
        huella=huella(ficha), usuario_id=usuario.id, vence=ahora() + DURACION
    ))
    bd.commit()
    return ficha


def usuario_actual(
    credenciales: HTTPAuthorizationCredentials | None = Depends(portador),
    bd: Session = Depends(obtener_bd),
):
    if credenciales:
        sesion = bd.get(SesionAcceso, huella(credenciales.credentials))
        if sesion:
            vence = sesion.vence
            if vence.tzinfo is None:  # SQLite no conserva la zona horaria
                vence = vence.replace(tzinfo=timezone.utc)
            if vence > ahora():
                usuario = bd.get(Usuario, sesion.usuario_id)
                if usuario and usuario.activo:
                    return usuario
    raise HTTPException(401, "Inicia sesión.")


def solo_docente(usuario: Usuario = Depends(usuario_actual)):
    if usuario.rol != "docente":
        raise HTTPException(403, "Solo para docentes.")
    return usuario
