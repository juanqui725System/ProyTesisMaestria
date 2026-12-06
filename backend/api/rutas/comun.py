"""Utilidades compartidas por las rutas."""

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError


def guardar(bd, objeto, conflicto):
    bd.add(objeto)
    try:
        bd.commit()
    except IntegrityError:
        bd.rollback()
        raise HTTPException(409, conflicto)
    return objeto
