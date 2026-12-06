"""Paralelos (grupos) y estudiantes de un curso. Solo para docentes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select, true
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from .. import esquemas
from ..base_datos import obtener_bd
from ..modelos import (
    CodigoInscripcion, Entrega, Grupo, GrupoDocente, Identidad, Matricula,
    Practica, SesionAcceso, Usuario,
)
from ..permisos import (
    alcance_del_docente, condicion_matricula, exigir_curso, exigir_grupo,
    exigir_todos_los_paralelos, grupos_del_docente,
)
from ..seguridad import proteger_clave, solo_docente
from .comun import guardar

router = APIRouter(tags=["estudiantes"], dependencies=[Depends(solo_docente)])


def conteos_del_grupo(bd, grupo):
    """Estudiantes, códigos de inscripción y si ya hay entregas en el curso."""
    estudiantes = bd.scalar(
        select(func.count()).select_from(Matricula)
        .where(Matricula.grupo_id == grupo.id))
    codigos = bd.scalar(
        select(func.count()).select_from(CodigoInscripcion)
        .where(CodigoInscripcion.grupo_id == grupo.id))
    con_entregas = bd.scalar(
        select(Entrega.id)
        .join(Practica, Practica.id == Entrega.practica_id)
        .join(Matricula, Matricula.usuario_id == Entrega.usuario_id)
        .where(Matricula.grupo_id == grupo.id, Practica.curso_id == grupo.curso_id)
        .limit(1)) is not None
    return estudiantes, codigos, con_entregas


@router.get("/grupos")
def listar_grupos(
    curso_id: int,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    exigir_curso(bd, docente, curso_id)
    permitidos = grupos_del_docente(bd, docente, curso_id)
    consulta = select(Grupo).where(Grupo.curso_id == curso_id).order_by(Grupo.id)
    if permitidos is not None:
        consulta = consulta.where(Grupo.id.in_(permitidos))
    filas = []
    for g in bd.scalars(consulta):
        estudiantes, codigos, con_entregas = conteos_del_grupo(bd, g)
        filas.append({
            "id": g.id, "curso_id": g.curso_id, "nombre": g.nombre,
            "tipo": g.tipo, "estudiantes": estudiantes, "codigos": codigos,
            "con_entregas": con_entregas,
        })
    return filas


@router.post("/grupos", status_code=201)
def crear_grupo(
    datos: esquemas.GrupoNuevo,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    exigir_todos_los_paralelos(bd, docente, datos.curso_id)
    grupo = guardar(
        bd, Grupo(curso_id=datos.curso_id, nombre=datos.nombre.strip(),
                  tipo=datos.tipo),
        "Ya hay un paralelo con ese nombre en este curso.")
    return {"id": grupo.id}


@router.patch("/grupos/{grupo_id}", status_code=204)
def cambiar_grupo(
    grupo_id: int,
    datos: esquemas.GrupoCambio,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    """El nombre se corrige siempre. El tipo no cambia si ya hay entregas."""
    grupo = exigir_grupo(bd, docente, grupo_id)
    if datos.tipo is not None and datos.tipo != grupo.tipo:
        if conteos_del_grupo(bd, grupo)[2]:
            raise HTTPException(
                409, "Los estudiantes de este paralelo ya enviaron entregas. "
                     "Cambiar su tipo alteraría la comparación entre grupos: "
                     "crea otro paralelo.")
        grupo.tipo = datos.tipo
    if datos.nombre is not None:
        grupo.nombre = datos.nombre.strip()
    try:
        bd.commit()
    except IntegrityError:
        bd.rollback()
        raise HTTPException(
            409, "Ya hay un paralelo con ese nombre en este curso.")


@router.delete("/grupos/{grupo_id}", status_code=204)
def eliminar_grupo(
    grupo_id: int,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    """Solo un paralelo vacío: sin estudiantes ni códigos de inscripción."""
    grupo = exigir_grupo(bd, docente, grupo_id)
    estudiantes, codigos, _ = conteos_del_grupo(bd, grupo)
    if estudiantes or codigos:
        raise HTTPException(
            409, "El paralelo tiene estudiantes o códigos de inscripción. Mueve "
                 "a los estudiantes a otro paralelo y elimina sus códigos.")
    bd.execute(delete(GrupoDocente).where(GrupoDocente.grupo_id == grupo.id))
    bd.delete(grupo)
    bd.commit()


def ver_estudiante(usuario, matricula):
    identidad = usuario.identidad
    return {
        "id": usuario.id, "codigo": usuario.codigo,
        "correo": identidad.correo if identidad else None,
        "nombres": identidad.nombres if identidad else "",
        "apellidos": identidad.apellidos if identidad else "",
        "apodo": identidad.apodo if identidad else "",
        "grupo_id": matricula.grupo_id, "matricula_activa": matricula.activa,
        "creado": usuario.creado,
    }


@router.get("/estudiantes")
def listar_estudiantes(
    curso_id: int,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    """Los estudiantes inscritos en el curso, con su paralelo en él."""
    exigir_curso(bd, docente, curso_id)
    permitidos = grupos_del_docente(bd, docente, curso_id)
    filas = bd.execute(
        select(Usuario, Matricula)
        .join(Matricula, Matricula.usuario_id == Usuario.id)
        .join(Grupo, Grupo.id == Matricula.grupo_id)
        .where(Grupo.curso_id == curso_id, Usuario.rol == "estudiante",
               true() if permitidos is None else Grupo.id.in_(permitidos))
        .options(selectinload(Usuario.identidad))
        .order_by(Usuario.codigo))
    return [ver_estudiante(u, m) for u, m in filas]


@router.post("/estudiantes", status_code=201)
def crear_estudiante(
    datos: esquemas.EstudianteNuevo,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    exigir_grupo(bd, docente, datos.grupo_id)
    usuario = Usuario(codigo=datos.codigo.strip(),
                      clave=proteger_clave(datos.clave), rol="estudiante")
    usuario.matriculas = [Matricula(grupo_id=datos.grupo_id)]
    guardar(bd, usuario, "Ese código ya existe.")
    return {"id": usuario.id}


def estudiante_de_mis_cursos(bd, docente, usuario_id):
    """El estudiante debe estar en algún curso del docente."""
    usuario = bd.get(Usuario, usuario_id)
    if usuario and usuario.rol == "estudiante":
        if bd.scalar(
                select(Matricula.id)
                .join(Grupo, Grupo.id == Matricula.grupo_id)
                .where(Matricula.usuario_id == usuario.id,
                       condicion_matricula(alcance_del_docente(bd, docente)))
                .limit(1)) is not None:
            return usuario
    raise HTTPException(404, "El estudiante no existe.")


@router.patch("/estudiantes/{usuario_id}", status_code=204)
def cambiar_estudiante(
    usuario_id: int,
    datos: esquemas.EstudianteCambio,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    """Corrige los datos de la cuenta; el historial no cambia porque las
    entregas se asocian al número interno del estudiante."""
    usuario = estudiante_de_mis_cursos(bd, docente, usuario_id)
    if datos.codigo is not None:
        nuevo = datos.codigo.strip()
        if nuevo != usuario.codigo and bd.scalar(
                select(Usuario.id).where(Usuario.codigo == nuevo)):
            raise HTTPException(409, "Ese código ya existe.")
        usuario.codigo = nuevo
    personales = ("correo", "nombres", "apellidos", "apodo")
    if any(getattr(datos, c) is not None for c in personales):
        if not usuario.identidad:
            raise HTTPException(
                409, "Esta cuenta se creó manualmente y no tiene datos personales.")
        if datos.correo is not None:
            if datos.correo != usuario.identidad.correo and bd.scalar(
                    select(Identidad.id).where(Identidad.correo == datos.correo)):
                raise HTTPException(409, "Ese correo ya está registrado.")
            usuario.identidad.correo = datos.correo
        for campo in ("nombres", "apellidos", "apodo"):
            if getattr(datos, campo) is not None:
                setattr(usuario.identidad, campo, getattr(datos, campo))
    if datos.clave is not None:
        usuario.clave = proteger_clave(datos.clave)
        # Una clave nueva cierra las sesiones abiertas con la anterior.
        bd.execute(delete(SesionAcceso).where(
            SesionAcceso.usuario_id == usuario.id))
    try:
        bd.commit()
    except IntegrityError:
        bd.rollback()
        raise HTTPException(409, "Ese código o correo ya existe.")


@router.put("/cursos/{curso_id}/estudiantes/{usuario_id}", status_code=204)
def cambiar_matricula(
    curso_id: int,
    usuario_id: int,
    datos: esquemas.MatriculaCambio,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    """Mueve al estudiante de paralelo o lo retira o reincorpora al curso."""
    exigir_curso(bd, docente, curso_id)
    permitidos = grupos_del_docente(bd, docente, curso_id)
    matricula = bd.scalar(
        select(Matricula).join(Grupo, Grupo.id == Matricula.grupo_id)
        .where(Matricula.usuario_id == usuario_id, Grupo.curso_id == curso_id,
               true() if permitidos is None else Grupo.id.in_(permitidos)))
    if not matricula:
        raise HTTPException(404, "El estudiante no está en este curso.")
    if datos.grupo_id is not None and datos.grupo_id != matricula.grupo_id:
        destino = exigir_grupo(bd, docente, datos.grupo_id)
        if destino.curso_id != curso_id:
            raise HTTPException(409, "Ese paralelo es de otro curso.")
        matricula.grupo_id = destino.id
    if datos.activa is not None:
        matricula.activa = datos.activa
    bd.commit()
