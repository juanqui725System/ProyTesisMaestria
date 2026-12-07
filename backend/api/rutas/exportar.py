"""Exportación de datos para el análisis (SPSS, Excel, R). Solo para docentes.

Los archivos son anónimos: usan el código del estudiante y nunca incluyen
nombres, apellidos, apodo ni correo. Cada docente exporta solo lo que ve.
"""

import csv
import io
from collections import defaultdict

from typing import Literal

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select, true
from sqlalchemy.orm import Session

from ..base_datos import obtener_bd
from ..modelos import Grupo, Matricula, Usuario
from ..nota import VERSION as NOTA_VERSION, calcular as calcular_nota
from ..permisos import alcance_del_docente, exigir_curso, grupos_del_docente
from ..seguridad import solo_docente
from ..tiempo import ZONA, en_utc
from .panel import consultar

router = APIRouter(
    prefix="/exportar", tags=["exportar"], dependencies=[Depends(solo_docente)]
)

COLUMNAS_ENTREGAS = (
    "estudiante", "paralelo", "condicion", "condicion_cod", "practica_id",
    "practica", "lenguaje", "intento", "enviada", "estado_entrega", "compila",
    "casos_superados", "casos_totales", "porcentaje_casos",
    "segundos_evaluacion", "ejecuciones", "fallos_sistema", "alertas",
    "lineas_codigo", "complejidad_maxima", "duplicacion_porcentaje",
    "retro_estado", "retro_modelo", "tokens_entrada", "tokens_salida",
    "obs_ia", "obs_ia_correctas", "obs_ia_incorrectas", "obs_ia_sin_valorar",
    "obs_docente", "horas_hasta_publicacion", "nota_sistema", "nota_docente",
    "nota_version",
)

COLUMNAS_ESTUDIANTES = (
    "estudiante", "paralelo", "condicion", "condicion_cod", "matricula_activa",
    "entregas", "practicas_intentadas", "practicas_resueltas",
    "intentos_promedio", "porcentaje_casos_promedio", "alertas_promedio",
    "retro_publicadas", "obs_ia_correctas", "obs_ia_incorrectas",
)


def texto(valor):
    """Evita que una hoja de cálculo trate un texto como fórmula."""
    valor = "" if valor is None else str(valor)
    return "'" + valor if valor[:1] in ("=", "+", "-", "@") else valor


def redondear(valor, decimales=2):
    return "" if valor is None else round(valor, decimales)


def promedio(valores):
    valores = [v for v in valores if v is not None]
    return sum(valores) / len(valores) if valores else None


Formato = Literal["excel", "estandar"]


def archivo(nombre, columnas, filas, formato):
    """CSV en UTF-8 con marca de orden de bytes para que Excel lea los acentos.
    `estandar`: separador coma y decimales con punto (SPSS, R). `excel`:
    separador punto y coma y decimales con coma, como espera Excel en español.
    Vacío = dato no disponible."""
    excel = formato == "excel"
    salida = io.StringIO()
    escritor = csv.writer(
        salida, lineterminator="\r\n", delimiter=";" if excel else ",")
    escritor.writerow(columnas)
    for fila in filas:
        valores = (fila[c] for c in columnas)
        escritor.writerow(
            str(v).replace(".", ",") if excel and isinstance(v, float) else v
            for v in valores)
    return Response(
        content="﻿" + salida.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


def condicion(grupo):
    return grupo.tipo if grupo else "", (
        "" if not grupo else 1 if grupo.tipo == "experimental" else 0)


def paralelos_del_curso(bd, curso_id):
    """Número de estudiante -> (paralelo, matrícula activa)."""
    filas = bd.execute(
        select(Matricula.usuario_id, Grupo, Matricula.activa)
        .join(Grupo, Grupo.id == Matricula.grupo_id)
        .where(Grupo.curso_id == curso_id))
    return {usuario: (grupo, activa) for usuario, grupo, activa in filas}


def ultima_valida(entrega):
    """La última evaluación que midió algo; las fallas del sistema no cuentan."""
    ultima = entrega.evaluaciones[-1] if entrega.evaluaciones else None
    if ultima and ultima.estado in ("evaluada", "no_compila"):
        return ultima
    return None


def porcentaje_casos(evaluacion):
    if not evaluacion or not evaluacion.casos_totales:
        return None
    return 100 * evaluacion.casos_superados / evaluacion.casos_totales


def analisis_completo(evaluacion):
    if evaluacion and evaluacion.analisis and evaluacion.analisis.estado == "completo":
        return evaluacion.analisis
    return None


def contar_observaciones(retro):
    """Observaciones de la IA según la valoración del docente, y las del docente."""
    ia = [o for o in retro.observaciones if o.origen == "ia"] if retro else []
    return {
        "obs_ia": len(ia) if retro else "",
        "obs_ia_correctas": sum(o.valoracion == "correcta" for o in ia),
        "obs_ia_incorrectas": sum(o.valoracion == "incorrecta" for o in ia),
        "obs_ia_sin_valorar": sum(o.valoracion is None for o in ia),
        "obs_docente": sum(o.origen == "docente" for o in retro.observaciones)
        if retro else "",
    }


@router.get("/entregas")
def exportar_entregas(
    curso_id: int,
    formato: Formato = "estandar",
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    """Una fila por entrega de estudiantes del curso."""
    curso = exigir_curso(bd, docente, curso_id)
    paralelos = paralelos_del_curso(bd, curso_id)
    entregas = consultar(
        bd, alcance_del_docente(bd, docente), {curso_id}, None, None, None, None)
    filas = []
    for e in entregas:
        grupo, _ = paralelos.get(e.usuario_id, (None, None))
        nombre_condicion, codigo_condicion = condicion(grupo)
        valida = ultima_valida(e)
        analisis = analisis_completo(valida)
        nota = calcular_nota(valida)
        retro = valida.retroalimentacion if valida else None
        horas = None
        if retro and retro.publicada:
            horas = (en_utc(retro.publicada) - en_utc(e.enviada)).total_seconds() / 3600
        fila = {
            "estudiante": e.usuario.codigo,
            "paralelo": texto(grupo.nombre if grupo else ""),
            "condicion": nombre_condicion, "condicion_cod": codigo_condicion,
            "practica_id": e.practica_id, "practica": texto(e.practica.titulo), "lenguaje": e.lenguaje,
            "intento": e.intento,
            "enviada": en_utc(e.enviada).astimezone(ZONA).strftime("%Y-%m-%d %H:%M:%S"),
            "estado_entrega": e.estado,
            "compila": "" if not valida else int(valida.estado == "evaluada"),
            "casos_superados": valida.casos_superados if valida else "",
            "casos_totales": valida.casos_totales if valida else "",
            "porcentaje_casos": redondear(porcentaje_casos(valida), 1),
            "segundos_evaluacion": redondear(valida.segundos, 3) if valida else "",
            "ejecuciones": len(e.evaluaciones),
            "fallos_sistema": sum(v.estado == "error_sistema" for v in e.evaluaciones),
            "alertas": analisis.total_alertas if analisis else "",
            "lineas_codigo": analisis.lineas_codigo if analisis else "",
            "complejidad_maxima": analisis.complejidad_maxima if analisis else "",
            "duplicacion_porcentaje": redondear(analisis.duplicacion, 1) if analisis else "",
            "retro_estado": retro.estado if retro else "",
            "retro_modelo": retro.modelo if retro and retro.estado == "publicada" else "",
            "tokens_entrada": retro.tokens_entrada if retro and retro.tokens_entrada else "",
            "tokens_salida": retro.tokens_salida if retro and retro.tokens_salida else "",
            "horas_hasta_publicacion": redondear(horas, 2),
            "nota_sistema": redondear(nota["total"], 1) if nota else "",
            "nota_docente": redondear(e.nota_docente, 1),
            "nota_version": NOTA_VERSION,
        }
        fila.update(contar_observaciones(retro))
        filas.append(fila)
    return archivo(
        f"entregas-{curso.id}.csv", COLUMNAS_ENTREGAS, filas, formato)


@router.get("/estudiantes")
def exportar_estudiantes(
    curso_id: int,
    formato: Formato = "estandar",
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    """Una fila por estudiante del curso, aunque no haya entregado."""
    curso = exigir_curso(bd, docente, curso_id)
    permitidos = grupos_del_docente(bd, docente, curso_id)
    entregas = consultar(
        bd, alcance_del_docente(bd, docente), {curso_id}, None, None, None, None)
    por_estudiante = defaultdict(list)
    for e in entregas:
        por_estudiante[e.usuario_id].append(e)

    inscritos = bd.execute(
        select(Usuario, Grupo, Matricula.activa)
        .join(Matricula, Matricula.usuario_id == Usuario.id)
        .join(Grupo, Grupo.id == Matricula.grupo_id)
        .where(Grupo.curso_id == curso_id, Usuario.rol == "estudiante",
               true() if permitidos is None else Grupo.id.in_(permitidos))
        .order_by(Usuario.codigo))
    filas = []
    for usuario, grupo, activa in inscritos:
        propias = por_estudiante.get(usuario.id, [])
        por_practica = defaultdict(list)
        for e in propias:
            por_practica[e.practica_id].append(e)
        # De cada práctica cuenta su última entrega con resultado.
        finales = []
        for lista in por_practica.values():
            validas = [ultima_valida(e) for e in lista if ultima_valida(e)]
            if validas:
                finales.append(validas[-1])
        resueltas = sum(
            v.casos_totales > 0 and v.casos_superados == v.casos_totales
            for v in finales)
        retros = [
            ultima_valida(e).retroalimentacion for e in propias
            if ultima_valida(e) and ultima_valida(e).retroalimentacion
            and ultima_valida(e).retroalimentacion.estado == "publicada"]
        valoraciones = [
            o.valoracion for r in retros for o in r.observaciones
            if o.origen == "ia"]
        nombre_condicion, codigo_condicion = condicion(grupo)
        filas.append({
            "estudiante": usuario.codigo, "paralelo": texto(grupo.nombre),
            "condicion": nombre_condicion, "condicion_cod": codigo_condicion,
            "matricula_activa": int(activa),
            "entregas": len(propias),
            "practicas_intentadas": len(por_practica),
            "practicas_resueltas": resueltas,
            "intentos_promedio": redondear(
                len(propias) / len(por_practica) if por_practica else None, 2),
            "porcentaje_casos_promedio": redondear(
                promedio([porcentaje_casos(v) for v in finales]), 1),
            "alertas_promedio": redondear(promedio([
                analisis_completo(ultima_valida(e)).total_alertas
                for e in propias if analisis_completo(ultima_valida(e))]), 2),
            "retro_publicadas": len(retros),
            "obs_ia_correctas": valoraciones.count("correcta"),
            "obs_ia_incorrectas": valoraciones.count("incorrecta"),
        })
    return archivo(
        f"estudiantes-{curso.id}.csv", COLUMNAS_ESTUDIANTES, filas, formato)
