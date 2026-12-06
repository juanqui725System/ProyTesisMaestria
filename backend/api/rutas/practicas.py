"""Prácticas y sus casos de prueba."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from .. import esquemas
from ..base_datos import obtener_bd
from ..modelos import CasoPrueba, Entrega, Practica, Usuario
from ..permisos import cursos_del_docente, cursos_del_estudiante, exigir_curso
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
        "curso_id": practica.curso_id, "curso": practica.curso.nombre,
        "enunciado": practica.enunciado, "lenguaje": practica.lenguaje,
        "formato_entrada": practica.formato_entrada,
        "formato_salida": practica.formato_salida,
        "limite_segundos": practica.limite_segundos,
        "limite_memoria_mb": practica.limite_memoria_mb,
        "publicada": practica.publicada, "casos": casos,
    }


def buscar_practica(bd, practica_id, usuario):
    """Un docente accede a las prácticas de sus cursos; un estudiante, a las
    publicadas de los cursos en que está inscrito. Lo demás no existe."""
    practica = bd.get(Practica, practica_id)
    if practica:
        if usuario.rol == "docente":
            visible = practica.curso_id in cursos_del_docente(bd, usuario)
        else:
            visible = practica.publicada and (
                practica.curso_id in cursos_del_estudiante(bd, usuario))
        if visible:
            return practica
    raise HTTPException(404, "La práctica no existe.")


@router.get("")
def listar_practicas(
    curso_id: int | None = None,
    usuario: Usuario = Depends(usuario_actual),
    bd: Session = Depends(obtener_bd),
):
    if usuario.rol == "docente":
        cursos = cursos_del_docente(bd, usuario)
    else:
        cursos = cursos_del_estudiante(bd, usuario)
    if curso_id is not None:
        cursos = cursos & {curso_id}
    consulta = (
        select(Practica).where(Practica.curso_id.in_(cursos))
        .options(joinedload(Practica.curso)).order_by(Practica.id))
    if usuario.rol != "docente":
        consulta = consulta.where(Practica.publicada)
    return [
        {"id": p.id, "titulo": p.titulo, "lenguaje": p.lenguaje,
         "publicada": p.publicada, "curso_id": p.curso_id,
         "curso": p.curso.nombre}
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


@router.post("", status_code=201)
def crear_practica(
    datos: esquemas.PracticaNueva,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    exigir_curso(bd, docente, datos.curso_id)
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
    # Una práctica no cambia de curso: sus entregas pertenecen a él.
    for campo, valor in datos.model_dump(exclude={"casos", "curso_id"}).items():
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
