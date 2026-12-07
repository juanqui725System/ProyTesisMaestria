"""Entregas de los estudiantes y sus resultados."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from .. import esquemas
from ..base_datos import obtener_bd
from ..analisis_estatico import MEDIDAS
from ..modelos import (
    Entrega, Evaluacion, Matricula, Practica, Retroalimentacion, Usuario, ahora,
)
from ..nota import DESCRIPCION as DESCRIPCION_NOTA, VERSION as NOTA_VERSION
from ..nota import calcular as calcular_nota
from ..permisos import alcance_del_docente, condicion_entregas
from ..seguridad import solo_docente, usuario_actual
from .comun import guardar
from .practicas import buscar_practica, plazo_vencido

router = APIRouter(prefix="/entregas", tags=["entregas"])

Estado = Literal[
    "pendiente", "en_proceso", "evaluada", "no_compila", "error_sistema"
]
EstadoRetro = Literal[
    "pendiente", "generando", "borrador", "fallo", "publicada"
]


def nombre_visible(entrega):
    """El nombre real solo se muestra si el curso lo permite."""
    identidad = entrega.usuario.identidad
    if not entrega.practica.curso.mostrar_nombres or not identidad:
        return None
    return f"{identidad.nombres} {identidad.apellidos}".strip() or None


def resumen_entrega(entrega, usuario):
    datos = {
        "id": entrega.id, "practica_id": entrega.practica_id,
        "usuario_id": entrega.usuario_id, "lenguaje": entrega.lenguaje,
        "intento": entrega.intento, "estado": entrega.estado,
        "enviada": entrega.enviada,
    }
    if usuario.rol == "docente":
        ultima = entrega.evaluaciones[-1] if entrega.evaluaciones else None
        datos.update(
            estudiante=entrega.usuario.codigo,
            nombre=nombre_visible(entrega),
            practica=entrega.practica.titulo,
            casos_superados=ultima.casos_superados if ultima else None,
            casos_totales=ultima.casos_totales if ultima else None,
            alertas=ultima.analisis.total_alertas
            if ultima and ultima.analisis else None,
            retroalimentacion=ultima.retroalimentacion.estado
            if ultima and ultima.retroalimentacion else None,
        )
    return datos


def ver_retroalimentacion(retro, usuario):
    """Antes de publicarse, el estudiante solo sabe que está en revisión."""
    docente = usuario.rol == "docente"
    if not docente and retro.estado != "publicada":
        return {"estado": "en_revision"}
    observaciones = []
    for o in retro.observaciones:
        if not docente and o.valoracion == "incorrecta":
            continue
        datos = {"tipo": o.tipo, "linea": o.linea,
                 "explicacion": o.explicacion, "sugerencia": o.sugerencia}
        if docente:
            datos.update(id=o.id, origen=o.origen, valoracion=o.valoracion)
        observaciones.append(datos)
    datos = {
        "estado": retro.estado, "resumen": retro.resumen,
        "fortalezas": retro.fortalezas, "publicada": retro.publicada,
        "observaciones": observaciones,
    }
    if docente:
        datos.update(
            id=retro.id, modelo=retro.modelo, fallo=retro.fallo,
            tokens_entrada=retro.tokens_entrada,
            tokens_salida=retro.tokens_salida,
        )
    return datos


def ver_analisis(analisis, usuario):
    datos = {
        "estado": analisis.estado,
        "herramientas": analisis.herramientas,
        **{medida: getattr(analisis, medida) for medida in MEDIDAS},
        "funciones": analisis.funciones or [],
        "hallazgos": [
            {"linea": h.linea, "columna": h.columna, "severidad": h.severidad,
             "regla": h.regla, "mensaje": h.mensaje}
            for h in analisis.hallazgos
        ],
    }
    if usuario.rol == "docente":
        datos["fallo"] = analisis.fallo
    return datos


def ver_evaluacion(evaluacion, usuario):
    docente = usuario.rol == "docente"
    casos = []
    for resultado in evaluacion.resultados:
        caso = resultado.caso
        datos = {
            "nombre": caso.nombre, "veredicto": resultado.veredicto,
            "oculto": caso.oculto, "segundos": resultado.segundos,
        }
        # La salida y los errores de un caso oculto podrían revelar su entrada.
        if docente or not caso.oculto:
            datos.update(
                entrada=caso.entrada, salida_esperada=caso.salida,
                salida_obtenida=resultado.salida_obtenida,
                errores=resultado.errores,
            )
        casos.append(datos)
    datos = {
        "estado": evaluacion.estado,
        "mensajes_compilacion": evaluacion.mensajes_compilacion,
        "casos_superados": evaluacion.casos_superados,
        "casos_totales": evaluacion.casos_totales,
        "segundos": evaluacion.segundos,
        "terminada": evaluacion.terminada,
        "casos": casos,
        "analisis": ver_analisis(evaluacion.analisis, usuario)
        if evaluacion.analisis else None,
        "retroalimentacion": ver_retroalimentacion(
            evaluacion.retroalimentacion, usuario)
        if evaluacion.retroalimentacion else None,
    }
    if docente:
        datos["fallo_sistema"] = evaluacion.fallo_sistema
    return datos


def puede_ver(bd, usuario, entrega):
    """El estudiante, sus propias entregas; el docente, las de sus cursos."""
    if usuario.rol == "docente":
        alcance = alcance_del_docente(bd, usuario)
        curso_id = entrega.practica.curso_id
        if curso_id not in alcance:
            return False
        permitidos = alcance[curso_id]
        return permitidos is None or any(
            m.grupo_id in permitidos for m in entrega.usuario.matriculas)
    return entrega.usuario_id == usuario.id


@router.post("", status_code=202)
def enviar(
    datos: esquemas.EntregaNueva,
    usuario: Usuario = Depends(usuario_actual),
    bd: Session = Depends(obtener_bd),
):
    if usuario.rol != "estudiante":
        raise HTTPException(403, "Solo los estudiantes envían entregas.")
    practica = buscar_practica(bd, datos.practica_id, usuario)
    if plazo_vencido(practica):
        raise HTTPException(
            403, "El plazo de entrega de esta práctica ya terminó.")
    anteriores = bd.scalar(
        select(func.coalesce(func.max(Entrega.intento), 0)).where(
            Entrega.usuario_id == usuario.id, Entrega.practica_id == practica.id
        )
    )
    entrega = Entrega(
        usuario_id=usuario.id, practica_id=practica.id,
        lenguaje=practica.lenguaje, codigo=datos.codigo, intento=anteriores + 1,
    )
    guardar(bd, entrega, "Ya se está registrando otra entrega. Vuelve a enviar.")
    return resumen_entrega(entrega, usuario)


@router.get("")
def listar_entregas(
    curso_id: int | None = None,
    practica_id: int | None = None,
    usuario_id: int | None = None,
    grupo_id: int | None = None,
    estado: Estado | None = None,
    retroalimentacion: EstadoRetro | None = None,
    limite: int | None = Query(None, ge=1, le=500),
    desde: int = Query(0, ge=0),
    usuario: Usuario = Depends(usuario_actual),
    bd: Session = Depends(obtener_bd),
):
    consulta = select(Entrega).order_by(Entrega.id.desc()).offset(desde)
    if usuario.rol == "docente":
        cursos = {curso_id} if curso_id is not None else None
        consulta = consulta.where(
            condicion_entregas(alcance_del_docente(bd, usuario), cursos)
        ).options(
            joinedload(Entrega.usuario).joinedload(Usuario.identidad),
            joinedload(Entrega.practica).joinedload(Practica.curso),
            selectinload(Entrega.evaluaciones).selectinload(Evaluacion.analisis),
            selectinload(Entrega.evaluaciones)
            .selectinload(Evaluacion.retroalimentacion),
        )
        if retroalimentacion is not None:
            consulta = consulta.where(Entrega.evaluaciones.any(
                Evaluacion.retroalimentacion.has(
                    Retroalimentacion.estado == retroalimentacion)
            ))
    else:
        # El estudiante solo ve lo suyo, pida lo que pida.
        usuario_id, grupo_id = usuario.id, None
    if practica_id is not None:
        consulta = consulta.where(Entrega.practica_id == practica_id)
    if usuario_id is not None:
        consulta = consulta.where(Entrega.usuario_id == usuario_id)
    if grupo_id is not None:
        consulta = consulta.where(Entrega.usuario.has(
            Usuario.matriculas.any(Matricula.grupo_id == grupo_id)))
    if estado is not None:
        consulta = consulta.where(Entrega.estado == estado)
    if limite is not None:
        consulta = consulta.limit(limite)
    return [resumen_entrega(e, usuario) for e in bd.scalars(consulta)]


@router.get("/{entrega_id}")
def obtener_entrega(
    entrega_id: int,
    usuario: Usuario = Depends(usuario_actual),
    bd: Session = Depends(obtener_bd),
):
    entrega = bd.get(Entrega, entrega_id)
    if not entrega or not puede_ver(bd, usuario, entrega):
        raise HTTPException(404, "La entrega no existe.")
    ultima = entrega.evaluaciones[-1] if entrega.evaluaciones else None
    datos = {
        **resumen_entrega(entrega, usuario),
        "codigo": entrega.codigo,
        "evaluacion": ver_evaluacion(ultima, usuario) if ultima else None,
    }
    if usuario.rol == "docente":
        datos["nota"] = ver_nota(entrega, ultima)
    return datos


def ver_nota(entrega, evaluacion):
    """El docente ve la nota del sistema solo después de poner la suya, para que
    no influya en su calificación. El estudiante nunca recibe notas."""
    sistema = calcular_nota(evaluacion)
    registrada = entrega.nota_docente is not None
    return {
        "docente": entrega.nota_docente,
        "se_puede_calificar": sistema is not None,
        "sistema": sistema if registrada else None,
        "version": NOTA_VERSION,
        "descripcion": DESCRIPCION_NOTA,
    }


@router.put("/{entrega_id}/nota")
def poner_nota(
    entrega_id: int,
    datos: esquemas.NotaDocente,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    """Guarda la nota del docente (o la borra) y devuelve la nota completa."""
    entrega = bd.get(Entrega, entrega_id)
    if not entrega or not puede_ver(bd, docente, entrega) \
            or entrega.usuario.rol != "estudiante":
        raise HTTPException(404, "La entrega no existe.")
    ultima = entrega.evaluaciones[-1] if entrega.evaluaciones else None
    if datos.nota is not None and calcular_nota(ultima) is None:
        raise HTTPException(
            409, "La entrega todavía no tiene un resultado que calificar.")
    entrega.nota_docente = datos.nota
    entrega.nota_docente_en = ahora() if datos.nota is not None else None
    entrega.nota_docente_por = docente.id if datos.nota is not None else None
    bd.commit()
    return ver_nota(entrega, ultima)


@router.post("/{entrega_id}/reevaluar", status_code=202)
def reevaluar(
    entrega_id: int,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    """Solo para fallos del sistema. La evaluación fallida queda registrada."""
    entrega = bd.get(Entrega, entrega_id)
    if not entrega or not puede_ver(bd, docente, entrega):
        raise HTTPException(404, "La entrega no existe.")
    if entrega.estado != "error_sistema":
        raise HTTPException(
            409, "Solo se reevalúan las entregas con error del sistema.")
    entrega.estado = "pendiente"
    bd.commit()
    return {"estado": entrega.estado}
