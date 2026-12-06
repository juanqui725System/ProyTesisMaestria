"""Revisión docente de la retroalimentación."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import esquemas, retro
from ..base_datos import obtener_bd
from ..modelos import (
    Entrega, Evaluacion, Observacion, Retroalimentacion, Usuario, ahora,
)
from ..seguridad import solo_docente
from .comun import guardar
from .entregas import puede_ver

router = APIRouter(tags=["retroalimentacion"])


@router.post("/entregas/{entrega_id}/retroalimentacion", status_code=202)
def pedir(
    entrega_id: int,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    """Para una entrega sin retroalimentación o cuya generación falló."""
    entrega = bd.get(Entrega, entrega_id)
    if (not entrega or not entrega.evaluaciones
            or not puede_ver(bd, docente, entrega)):
        raise HTTPException(404, "La entrega no existe o no está evaluada.")
    evaluacion = entrega.evaluaciones[-1]
    if not retro.corresponde(bd, entrega, evaluacion):
        raise HTTPException(
            409, "Esta entrega no recibe retroalimentación de la IA: es del "
                 "grupo de control, de un docente o no se pudo evaluar.")
    actual = evaluacion.retroalimentacion
    if actual is None:
        evaluacion.retroalimentacion = Retroalimentacion()
    elif actual.estado == "fallo":
        actual.estado, actual.fallo = "pendiente", ""
    else:
        raise HTTPException(409, "La entrega ya tiene una retroalimentación.")
    guardar(bd, evaluacion, "La retroalimentación ya se está generando.")
    return {"estado": "pendiente"}


@router.put("/retroalimentaciones/{retro_id}", status_code=204)
def revisar(
    retro_id: int,
    datos: esquemas.Revision,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    """Guarda la revisión y, si se pide, la publica. Lo publicado no cambia."""
    # El bloqueo evita que dos revisiones simultáneas publiquen dos veces.
    actual = bd.scalar(
        select(Retroalimentacion)
        .where(Retroalimentacion.id == retro_id)
        .with_for_update()
    )
    evaluacion = bd.get(Evaluacion, actual.evaluacion_id) if actual else None
    entrega = bd.get(Entrega, evaluacion.entrega_id) if evaluacion else None
    if not entrega or not puede_ver(bd, docente, entrega):
        raise HTTPException(404, "La retroalimentación no existe.")
    if actual.estado not in ("borrador", "fallo"):
        raise HTTPException(
            409, "Solo se revisa un borrador. Lo publicado ya no se modifica.")

    de_ia = {o.id: o for o in actual.observaciones if o.origen == "ia"}
    revisadas = {o.id: o for o in datos.observaciones if o.id in de_ia}
    if set(revisadas) != set(de_ia):
        raise HTTPException(
            409, "El borrador cambió. Vuelve a cargar la página.")
    if datos.publicar:
        if any(o.valoracion is None for o in revisadas.values()):
            raise HTTPException(
                422, "Marca cada observación de la IA como correcta o "
                     "incorrecta antes de publicar.")
        if not datos.resumen.strip():
            raise HTTPException(422, "Escribe un resumen antes de publicar.")

    for numero, observacion in de_ia.items():
        cambios = revisadas[numero]
        for campo in ("explicacion", "sugerencia", "valoracion"):
            setattr(observacion, campo, getattr(cambios, campo))
    # Las del docente se reemplazan por las que llegan sin identificador de IA.
    propias = [
        Observacion(origen="docente",
                    **o.model_dump(exclude={"id", "valoracion"}))
        for o in datos.observaciones if o.id not in de_ia
    ]
    actual.observaciones = list(de_ia.values()) + propias
    actual.resumen, actual.fortalezas = datos.resumen, datos.fortalezas
    actual.revisor_id = docente.id
    if datos.publicar:
        actual.estado, actual.publicada = "publicada", ahora()
    bd.commit()
