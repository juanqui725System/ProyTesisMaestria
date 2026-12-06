"""Cursos y los docentes que los dictan."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from .. import esquemas
from ..base_datos import obtener_bd
from ..modelos import (
    Curso, CursoDocente, Grupo, GrupoDocente, Identidad, Matricula, Practica,
    Usuario,
)
from ..permisos import (
    cursos_del_docente, exigir_curso, exigir_todos_los_paralelos,
)
from ..seguridad import solo_docente
from .comun import guardar

router = APIRouter(tags=["cursos"], dependencies=[Depends(solo_docente)])


def nombre_completo(usuario):
    identidad = usuario.identidad
    if identidad and (identidad.nombres or identidad.apellidos):
        return f"{identidad.nombres} {identidad.apellidos}".strip()
    return usuario.codigo


def ver_docente(usuario, grupos=None):
    """`grupos` es None si dicta todos los paralelos, o la lista de los suyos."""
    return {
        "id": usuario.id, "codigo": usuario.codigo,
        "correo": usuario.identidad.correo if usuario.identidad else None,
        "nombre": nombre_completo(usuario),
        "grupos": grupos,
    }


def ver_curso(bd, curso):
    docentes = bd.execute(
        select(Usuario, CursoDocente.todos_los_paralelos)
        .join(CursoDocente, CursoDocente.usuario_id == Usuario.id)
        .where(CursoDocente.curso_id == curso.id)
        .options(selectinload(Usuario.identidad)).order_by(Usuario.id)).all()
    asignados = {}
    for usuario_id, grupo_id in bd.execute(
            select(GrupoDocente.usuario_id, GrupoDocente.grupo_id)
            .join(Grupo, Grupo.id == GrupoDocente.grupo_id)
            .where(Grupo.curso_id == curso.id).order_by(GrupoDocente.grupo_id)):
        asignados.setdefault(usuario_id, []).append(grupo_id)
    return {
        "id": curso.id, "nombre": curso.nombre, "gestion": curso.gestion,
        "activo": curso.activo, "mostrar_nombres": curso.mostrar_nombres,
        "docentes": [
            ver_docente(d, None if todos else asignados.get(d.id, []))
            for d, todos in docentes],
        "paralelos": bd.scalar(select(func.count()).select_from(Grupo)
                               .where(Grupo.curso_id == curso.id)),
        "lista_paralelos": [
            {"id": g.id, "nombre": g.nombre} for g in bd.scalars(
                select(Grupo).where(Grupo.curso_id == curso.id)
                .order_by(Grupo.id))],
        "estudiantes": bd.scalar(
            select(func.count(func.distinct(Matricula.usuario_id)))
            .join(Grupo, Grupo.id == Matricula.grupo_id)
            .where(Grupo.curso_id == curso.id, Matricula.activa)),
        "practicas": bd.scalar(select(func.count()).select_from(Practica)
                               .where(Practica.curso_id == curso.id)),
    }


@router.get("/cursos")
def listar_cursos(
    docente: Usuario = Depends(solo_docente), bd: Session = Depends(obtener_bd)
):
    """Los cursos del docente; el administrador ve todos."""
    mios = cursos_del_docente(bd, docente)
    cursos = bd.scalars(
        select(Curso).where(Curso.id.in_(mios)).order_by(Curso.id.desc()))
    return [ver_curso(bd, c) for c in cursos]


@router.post("/cursos", status_code=201)
def crear_curso(
    datos: esquemas.CursoNuevo,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    curso = Curso(nombre=datos.nombre, gestion=datos.gestion)
    bd.add(curso)
    try:
        bd.flush()
    except IntegrityError:
        bd.rollback()
        raise HTTPException(
            409, "Ya existe un curso con ese nombre y esa gestión.")
    # Quien lo crea queda como su docente, y el curso nace en la misma operación.
    bd.add(CursoDocente(curso_id=curso.id, usuario_id=docente.id))
    bd.commit()
    return ver_curso(bd, curso)


@router.patch("/cursos/{curso_id}", status_code=204)
def cambiar_curso(
    curso_id: int,
    datos: esquemas.CursoCambio,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    curso = exigir_curso(bd, docente, curso_id)
    for campo, valor in datos.model_dump(exclude_none=True).items():
        setattr(curso, campo, valor)
    guardar(bd, curso, "Ya existe un curso con ese nombre y esa gestión.")


def buscar_docente(bd, texto):
    texto = texto.strip()
    if "@" in texto:
        consulta = select(Usuario).join(Identidad).where(
            Identidad.correo == texto.lower())
    else:
        consulta = select(Usuario).where(Usuario.codigo == texto)
    usuario = bd.scalar(consulta.where(Usuario.rol == "docente"))
    if not usuario or not usuario.activo:
        raise HTTPException(404, "No hay un docente con ese correo o código.")
    return usuario


def asignar_paralelos(bd, curso, usuario_id, grupos):
    """Deja a un docente del curso con todos los paralelos (None) o solo con
    los indicados. Valida que sean paralelos de este curso."""
    miembro = bd.get(CursoDocente, (curso.id, usuario_id))
    bd.execute(delete(GrupoDocente).where(
        GrupoDocente.usuario_id == usuario_id,
        GrupoDocente.grupo_id.in_(
            select(Grupo.id).where(Grupo.curso_id == curso.id))))
    if grupos is None:
        miembro.todos_los_paralelos = True
        return
    validos = set(bd.scalars(
        select(Grupo.id).where(Grupo.curso_id == curso.id,
                               Grupo.id.in_(set(grupos)))))
    if not grupos or validos != set(grupos):
        raise HTTPException(
            422, "Elige al menos un paralelo, y que sean de este curso.")
    miembro.todos_los_paralelos = False
    for grupo_id in validos:
        bd.add(GrupoDocente(grupo_id=grupo_id, usuario_id=usuario_id))


@router.post("/cursos/{curso_id}/docentes", status_code=204)
def agregar_docente(
    curso_id: int,
    datos: esquemas.MiembroCurso,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    exigir_todos_los_paralelos(bd, docente, curso_id)
    curso = bd.get(Curso, curso_id)
    nuevo = buscar_docente(bd, datos.usuario)
    if bd.get(CursoDocente, (curso.id, nuevo.id)):
        raise HTTPException(409, "Ese docente ya dicta este curso.")
    bd.add(CursoDocente(curso_id=curso.id, usuario_id=nuevo.id))
    bd.flush()
    try:
        asignar_paralelos(bd, curso, nuevo.id, datos.grupos)
    except HTTPException:
        bd.rollback()
        raise
    bd.commit()


@router.put("/cursos/{curso_id}/docentes/{usuario_id}", status_code=204)
def cambiar_paralelos_docente(
    curso_id: int,
    usuario_id: int,
    datos: esquemas.AlcanceDocente,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    """Cambia qué paralelos dicta un docente del curso."""
    exigir_todos_los_paralelos(bd, docente, curso_id)
    curso = bd.get(Curso, curso_id)
    if not bd.get(CursoDocente, (curso.id, usuario_id)):
        raise HTTPException(404, "Ese docente no dicta este curso.")
    try:
        asignar_paralelos(bd, curso, usuario_id, datos.grupos)
    except HTTPException:
        bd.rollback()
        raise
    bd.commit()


@router.delete("/cursos/{curso_id}/docentes/{usuario_id}", status_code=204)
def quitar_docente(
    curso_id: int,
    usuario_id: int,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    exigir_todos_los_paralelos(bd, docente, curso_id)
    curso = bd.get(Curso, curso_id)
    miembro = bd.get(CursoDocente, (curso.id, usuario_id))
    if not miembro:
        raise HTTPException(404, "Ese docente no dicta este curso.")
    total = bd.scalar(select(func.count()).select_from(CursoDocente)
                      .where(CursoDocente.curso_id == curso.id))
    if total <= 1:
        raise HTTPException(
            409, "Un curso debe tener al menos un docente. Agrega otro antes.")
    asignar_paralelos(bd, curso, usuario_id, None)
    bd.delete(miembro)
    bd.commit()
