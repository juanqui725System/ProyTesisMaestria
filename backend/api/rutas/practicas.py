"""Prácticas y sus casos de prueba."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import esquemas
from ..base_datos import obtener_bd
from ..modelos import CasoPrueba, Entrega, Practica, Usuario
from ..seguridad import solo_docente, usuario_actual
from .comun import guardar

router = APIRouter(prefix="/practicas", tags=["practicas"])

# Con entregas registradas, estos campos cambiarían el sentido de los resultados.
FIJOS = ("lenguaje", "limite_segundos", "limite_memoria_mb")
CAMPOS_CASO = ("nombre", "entrada", "salida", "oculto")


def tiene_entregas(bd, practica_id):
    consulta = select(Entrega.id).where(Entrega.practica_id == practica_id)
    return bd.scalar(consulta.limit(1)) is not None


def ver_practica(practica, usuario):
    """El estudiante no recibe el contenido de los casos ocultos."""
    docente = usuario.rol == "docente"
    casos = []
    for caso in practica.casos:
        datos = {"nombre": caso.nombre, "oculto": caso.oculto}
        if docente or not caso.oculto:
            datos.update(entrada=caso.entrada, salida=caso.salida)
        casos.append(datos)
    return {
        "id": practica.id, "titulo": practica.titulo,
        "enunciado": practica.enunciado, "lenguaje": practica.lenguaje,
        "formato_entrada": practica.formato_entrada,
        "formato_salida": practica.formato_salida,
        "limite_segundos": practica.limite_segundos,
        "limite_memoria_mb": practica.limite_memoria_mb,
        "publicada": practica.publicada, "casos": casos,
    }


def buscar_practica(bd, practica_id, usuario):
    practica = bd.get(Practica, practica_id)
    if not practica or (usuario.rol != "docente" and not practica.publicada):
        raise HTTPException(404, "La práctica no existe.")
    return practica


@router.get("")
def listar_practicas(
    usuario: Usuario = Depends(usuario_actual), bd: Session = Depends(obtener_bd)
):
    consulta = select(Practica).order_by(Practica.id)
    if usuario.rol != "docente":
        consulta = consulta.where(Practica.publicada)
    return [
        {"id": p.id, "titulo": p.titulo, "lenguaje": p.lenguaje,
         "publicada": p.publicada}
        for p in bd.scalars(consulta)
    ]


@router.get("/{practica_id}")
def obtener_practica(
    practica_id: int,
    usuario: Usuario = Depends(usuario_actual),
    bd: Session = Depends(obtener_bd),
):
    datos = ver_practica(buscar_practica(bd, practica_id, usuario), usuario)
    if usuario.rol == "docente":
        datos["tiene_entregas"] = tiene_entregas(bd, practica_id)
    return datos


@router.post("", status_code=201, dependencies=[Depends(solo_docente)])
def crear_practica(datos: esquemas.PracticaNueva, bd: Session = Depends(obtener_bd)):
    practica = Practica(**datos.model_dump(exclude={"casos"}))
    practica.casos = [CasoPrueba(**caso.model_dump()) for caso in datos.casos]
    guardar(bd, practica, "No se pudo guardar la práctica.")
    return {"id": practica.id}


@router.put("/{practica_id}", status_code=204)
def cambiar_practica(
    practica_id: int,
    datos: esquemas.PracticaNueva,
    usuario: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    practica = buscar_practica(bd, practica_id, usuario)
    nuevos = [caso.model_dump() for caso in datos.casos]
    actuales = [
        {campo: getattr(caso, campo) for campo in CAMPOS_CASO}
        for caso in practica.casos
    ]
    cambian_casos = nuevos != actuales
    cambian_fijos = any(getattr(practica, c) != getattr(datos, c) for c in FIJOS)
    if (cambian_casos or cambian_fijos) and tiene_entregas(bd, practica_id):
        raise HTTPException(
            409, "La práctica ya tiene entregas: no se pueden cambiar sus casos "
                 "ni sus límites. Duplícala para crear una versión nueva.")
    for campo, valor in datos.model_dump(exclude={"casos"}).items():
        setattr(practica, campo, valor)
    if cambian_casos:
        practica.casos = [CasoPrueba(**caso) for caso in nuevos]
    guardar(bd, practica, "No se pudo guardar la práctica.")


@router.delete("/{practica_id}", status_code=204)
def eliminar_practica(
    practica_id: int,
    usuario: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    practica = buscar_practica(bd, practica_id, usuario)
    if tiene_entregas(bd, practica_id):
        raise HTTPException(
            409, "La práctica tiene entregas y no se puede eliminar. "
                 "Puedes ocultarla a los estudiantes.")
    bd.delete(practica)
    bd.commit()
