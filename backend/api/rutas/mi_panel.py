"""Resumen del propio estudiante. No incluye datos ni comparaciones con otros."""

from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, defer, joinedload, selectinload

from ..base_datos import obtener_bd
from ..modelos import Analisis, Entrega, Evaluacion, Practica, Usuario
from ..permisos import cursos_del_estudiante
from ..seguridad import usuario_actual

router = APIRouter(tags=["panel"])

RECIENTES = 5
MAXIMO_ERRORES = 5


def resuelta(evaluacion):
    return bool(
        evaluacion and evaluacion.estado == "evaluada"
        and evaluacion.casos_totales
        and evaluacion.casos_superados == evaluacion.casos_totales
    )


def mas_frecuentes(cuenta):
    filas = sorted(cuenta.items(), key=lambda par: (-par[1], par[0]))
    return [{"clave": c, "entregas": n} for c, n in filas[:MAXIMO_ERRORES]]


@router.get("/mi-panel")
def mi_panel(
    usuario: Usuario = Depends(usuario_actual), bd: Session = Depends(obtener_bd)
):
    # Solo prácticas publicadas de los cursos en que está inscrito: las demás
    # no se pueden abrir.
    practicas = bd.scalars(
        select(Practica)
        .where(Practica.publicada,
               Practica.curso_id.in_(cursos_del_estudiante(bd, usuario)))
        .options(joinedload(Practica.curso))
        .order_by(Practica.id)
    ).all()
    titulos = {p.id: p.titulo for p in practicas}
    entregas = bd.scalars(
        select(Entrega)
        .where(
            Entrega.usuario_id == usuario.id,
            Entrega.practica_id.in_(titulos),
        )
        .options(
            defer(Entrega.codigo),
            selectinload(Entrega.evaluaciones)
            .selectinload(Evaluacion.resultados),
            selectinload(Entrega.evaluaciones)
            .selectinload(Evaluacion.analisis)
            .selectinload(Analisis.hallazgos),
            selectinload(Entrega.evaluaciones)
            .selectinload(Evaluacion.retroalimentacion),
        )
        .order_by(Entrega.id)
    ).all()
    ultimas = {
        e.id: e.evaluaciones[-1] if e.evaluaciones else None for e in entregas
    }

    filas = []
    for practica in practicas:
        propias = [e for e in entregas if e.practica_id == practica.id]
        evaluadas = [
            ultimas[e.id] for e in propias
            if ultimas[e.id] and ultimas[e.id].estado == "evaluada"
        ]
        if any(resuelta(u) for u in evaluadas):
            estado = "resuelta"
        else:
            estado = "en_curso" if propias else "sin_enviar"
        filas.append({
            "id": practica.id, "titulo": practica.titulo, "estado": estado,
            "curso": practica.curso.nombre,
            "intentos": len(propias),
            "mejor": max((u.casos_superados for u in evaluadas), default=None),
            "casos": len(practica.casos),
        })

    veredictos, reglas = Counter(), Counter()
    retros = []
    for entrega in entregas:
        ultima = ultimas[entrega.id]
        if not ultima:
            continue
        propios = {r.veredicto for r in ultima.resultados} - {"correcto"}
        if ultima.estado == "no_compila":
            propios.add("no_compila")
        veredictos.update(propios)
        if ultima.analisis:
            reglas.update({h.regla for h in ultima.analisis.hallazgos})
        retro = ultima.retroalimentacion
        if retro and retro.estado == "publicada":
            retros.append((entrega, retro))
    retros.sort(key=lambda par: par[1].publicada, reverse=True)

    def referencia(entrega):
        return {
            "entrega": entrega.id, "practica_id": entrega.practica_id,
            "practica": titulos[entrega.practica_id], "intento": entrega.intento,
        }

    return {
        "publicadas": len(practicas),
        "resueltas": sum(f["estado"] == "resuelta" for f in filas),
        "entregas": len(entregas),
        "practicas": filas,
        "retroalimentaciones": [
            {**referencia(e), "resumen": r.resumen, "publicada": r.publicada}
            for e, r in retros[:RECIENTES]
        ],
        "recientes": [
            {
                **referencia(e), "estado": e.estado, "enviada": e.enviada,
                "superados": ultimas[e.id].casos_superados
                if ultimas[e.id] else None,
                "totales": ultimas[e.id].casos_totales
                if ultimas[e.id] else None,
            }
            for e in reversed(entregas[-RECIENTES:])
        ],
        "errores": {
            "veredictos": mas_frecuentes(veredictos),
            "reglas": mas_frecuentes(reglas),
        },
    }
