"""Qué puede ver y hacer cada usuario según sus cursos y paralelos."""

from fastapi import Depends, HTTPException
from sqlalchemy import and_, false, or_, select
from sqlalchemy.orm import Session

from .base_datos import obtener_bd
from .modelos import (
    Curso, CursoDocente, Entrega, Grupo, GrupoDocente, Matricula, Practica,
    Usuario,
)
from .seguridad import solo_docente


def solo_administrador(usuario: Usuario = Depends(solo_docente)):
    if not usuario.administrador:
        raise HTTPException(403, "Solo para administradores.")
    return usuario


def alcance_del_docente(bd, docente):
    """Curso por curso, qué paralelos puede ver: None si todos, o el conjunto
    de números de paralelo que dicta. El administrador ve todo."""
    if docente.administrador:
        return {c: None for c in bd.scalars(select(Curso.id))}
    alcance = {}
    asignados = {}
    for curso_id, grupo_id in bd.execute(
            select(Grupo.curso_id, GrupoDocente.grupo_id)
            .join(Grupo, Grupo.id == GrupoDocente.grupo_id)
            .where(GrupoDocente.usuario_id == docente.id)):
        asignados.setdefault(curso_id, set()).add(grupo_id)
    for fila in bd.scalars(
            select(CursoDocente).where(CursoDocente.usuario_id == docente.id)):
        alcance[fila.curso_id] = (
            None if fila.todos_los_paralelos
            else asignados.get(fila.curso_id, set()))
    return alcance


def cursos_del_docente(bd, docente):
    """Números de los cursos que dicta; el administrador ve todos."""
    return set(alcance_del_docente(bd, docente))


def grupos_del_docente(bd, docente, curso_id):
    """None si dicta todos los paralelos del curso; si no, los que dicta."""
    return alcance_del_docente(bd, docente).get(curso_id)


def exigir_curso(bd, docente, curso_id):
    """Un curso ajeno responde igual que uno inexistente."""
    curso = bd.get(Curso, curso_id) if curso_id is not None else None
    if not curso or curso.id not in cursos_del_docente(bd, docente):
        raise HTTPException(404, "El curso no existe.")
    return curso


def exigir_todos_los_paralelos(bd, docente, curso_id):
    """Para lo que afecta a todo el curso: crear paralelos o asignar docentes."""
    exigir_curso(bd, docente, curso_id)
    if grupos_del_docente(bd, docente, curso_id) is not None:
        raise HTTPException(
            403, "Solo un docente que dicta todos los paralelos puede hacerlo.")


def exigir_grupo(bd, docente, grupo_id):
    """Un paralelo que el docente no dicta responde como uno inexistente."""
    grupo = bd.get(Grupo, grupo_id) if grupo_id is not None else None
    if grupo:
        alcance = alcance_del_docente(bd, docente)
        if grupo.curso_id in alcance:
            permitidos = alcance[grupo.curso_id]
            if permitidos is None or grupo.id in permitidos:
                return grupo
    raise HTTPException(404, "El paralelo no existe.")


def condicion_matricula(alcance):
    """Condición sobre `Matricula` y `Grupo` (unidos) de lo que el docente ve."""
    partes = []
    for curso_id, permitidos in alcance.items():
        if permitidos is None:
            partes.append(Grupo.curso_id == curso_id)
        elif permitidos:
            partes.append(Grupo.id.in_(permitidos))
    return or_(*partes) if partes else false()


def condicion_entregas(alcance, cursos=None):
    """Entregas que el docente puede ver: las de sus cursos y, si no dicta
    todos los paralelos, solo las de estudiantes de los suyos."""
    partes = []
    for curso_id, permitidos in alcance.items():
        if cursos is not None and curso_id not in cursos:
            continue
        en_curso = Entrega.practica.has(Practica.curso_id == curso_id)
        if permitidos is None:
            partes.append(en_curso)
        elif permitidos:
            partes.append(and_(en_curso, Entrega.usuario.has(
                Usuario.matriculas.any(Matricula.grupo_id.in_(permitidos)))))
    return or_(*partes) if partes else false()


def cursos_del_estudiante(bd, estudiante):
    """Cursos activos en los que tiene una matrícula activa."""
    return set(bd.scalars(
        select(Grupo.curso_id)
        .join(Matricula, Matricula.grupo_id == Grupo.id)
        .join(Curso, Curso.id == Grupo.curso_id)
        .where(Matricula.usuario_id == estudiante.id, Matricula.activa,
               Curso.activo)))


def grupo_en_el_curso(bd, estudiante_id, curso_id):
    """El paralelo de un estudiante en un curso, o None."""
    return bd.scalar(
        select(Grupo)
        .join(Matricula, Matricula.grupo_id == Grupo.id)
        .where(Matricula.usuario_id == estudiante_id, Grupo.curso_id == curso_id))
