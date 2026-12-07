"""Indicadores del panel docente. Solo cuentan las entregas de estudiantes."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from statistics import StatisticsError, correlation, mean, median

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, defer, joinedload, selectinload

from ..base_datos import obtener_bd
from ..modelos import (
    Analisis, Entrega, Evaluacion, Matricula, Practica, Retroalimentacion,
    Usuario, ahora,
)
from ..nota import calcular as calcular_nota
from ..permisos import alcance_del_docente, condicion_entregas
from ..seguridad import solo_docente
from ..tiempo import ZONA, en_utc, inicio_del_dia
from .entregas import nombre_visible

router = APIRouter(tags=["panel"], dependencies=[Depends(solo_docente)])

MAXIMO = 8


def promedio(valores, decimales=1):
    return round(mean(valores), decimales) if valores else None


def porcentaje(parte, total):
    return round(100 * parte / total, 1) if total else None


def consultar(bd, alcance, cursos, practica_id, grupo_id, desde, hasta):
    consulta = (
        select(Entrega)
        .join(Usuario, Entrega.usuario_id == Usuario.id)
        .where(Usuario.rol == "estudiante",
               condicion_entregas(alcance, cursos))
        .options(
            defer(Entrega.codigo),
            joinedload(Entrega.usuario).joinedload(Usuario.identidad),
            joinedload(Entrega.practica).joinedload(Practica.curso),
            selectinload(Entrega.evaluaciones)
            .selectinload(Evaluacion.resultados),
            selectinload(Entrega.evaluaciones)
            .selectinload(Evaluacion.analisis)
            .selectinload(Analisis.hallazgos),
            selectinload(Entrega.evaluaciones)
            .selectinload(Evaluacion.retroalimentacion)
            .selectinload(Retroalimentacion.observaciones),
        )
        .order_by(Entrega.id)
    )
    if practica_id is not None:
        consulta = consulta.where(Entrega.practica_id == practica_id)
    if grupo_id is not None:
        consulta = consulta.where(
            Usuario.matriculas.any(Matricula.grupo_id == grupo_id))
    if desde is not None:
        consulta = consulta.where(Entrega.enviada >= inicio_del_dia(desde))
    if hasta is not None:  # incluye todo el último día
        consulta = consulta.where(
            Entrega.enviada < inicio_del_dia(hasta + timedelta(days=1)))
    return bd.scalars(consulta).all()


def concordancia(calificadas):
    """Indicador 1.3.2: la nota del sistema frente a la del docente, en las
    entregas que el docente calificó. El kappa o el CCI se calculan en SPSS con
    la exportación; aquí solo un resumen."""
    pares = []
    for entrega, ultima in calificadas:
        sistema = calcular_nota(ultima)
        if entrega.nota_docente is not None and sistema:
            pares.append((sistema["total"], entrega.nota_docente))
    if not pares:
        return {"pares": 0}
    diferencias = [s - d for s, d in pares]
    try:
        correlacion = round(correlation(*zip(*pares)), 2) if len(pares) >= 3 \
            else None
    except StatisticsError:  # todas las notas iguales
        correlacion = None
    return {
        "pares": len(pares),
        "diferencia_media": round(mean(abs(x) for x in diferencias), 1),
        "sesgo": round(mean(diferencias), 1),
        "porcentaje_dentro_de_10": porcentaje(
            sum(abs(x) <= 10 for x in diferencias), len(pares)),
        "correlacion": correlacion,
    }


def errores(entregas):
    """Cuenta entregas y estudiantes afectados por cada error."""
    afectados = {"veredicto": defaultdict(list), "regla": defaultdict(list)}
    for entrega, ultima in entregas:
        veredictos = {r.veredicto for r in ultima.resultados} - {"correcto"}
        if ultima.estado == "no_compila":
            veredictos.add("no_compila")
        reglas = set()
        if ultima.analisis:
            reglas = {h.regla for h in ultima.analisis.hallazgos}
        for tipo, claves in (("veredicto", veredictos), ("regla", reglas)):
            for clave in claves:
                afectados[tipo][clave].append(entrega.usuario_id)

    def ordenar(datos):
        filas = [
            {"clave": clave, "entregas": len(usuarios),
             "estudiantes": len(set(usuarios))}
            for clave, usuarios in datos.items()
        ]
        filas.sort(key=lambda f: (-f["entregas"], f["clave"]))
        return filas[:MAXIMO]

    return {
        "veredictos": ordenar(afectados["veredicto"]),
        "reglas": ordenar(afectados["regla"]),
    }


def por_practica(entregas):
    grupos = defaultdict(list)
    for entrega, ultima in entregas:
        grupos[entrega.practica].append((entrega, ultima))
    filas = []
    for practica, propias in sorted(grupos.items(), key=lambda g: g[0].id):
        estudiantes = {e.usuario_id for e, _ in propias}
        resolvieron = {
            e.usuario_id for e, u in propias
            if u.estado == "evaluada" and u.casos_totales
            and u.casos_superados == u.casos_totales
        }
        filas.append({
            "id": practica.id, "titulo": practica.titulo,
            "estudiantes": len(estudiantes), "resolvieron": len(resolvieron),
            "porcentaje": porcentaje(len(resolvieron), len(estudiantes)),
            "intentos_promedio": round(len(propias) / len(estudiantes), 1),
        })
    return filas


@router.get("/panel")
def panel(
    curso_id: int | None = None,
    practica_id: int | None = None,
    grupo_id: int | None = None,
    desde: date | None = None,
    hasta: date | None = None,
    docente: Usuario = Depends(solo_docente),
    bd: Session = Depends(obtener_bd),
):
    if desde and hasta and desde > hasta:
        raise HTTPException(422, "La fecha inicial es posterior a la final.")
    entregas = consultar(
        bd, alcance_del_docente(bd, docente),
        {curso_id} if curso_id is not None else None,
        practica_id, grupo_id, desde, hasta)
    hoy = inicio_del_dia(ahora().astimezone(ZONA).date())

    # Todas las ejecuciones, incluidas las que luego se repitieron.
    ejecuciones = [ev for e in entregas for ev in e.evaluaciones]
    fallos = sum(ev.estado == "error_sistema" for ev in ejecuciones)
    # De cada entrega, su última evaluación válida.
    calificadas = [
        (e, e.evaluaciones[-1]) for e in entregas
        if e.evaluaciones
        and e.evaluaciones[-1].estado in ("evaluada", "no_compila")
    ]
    alertas = [
        u.analisis.total_alertas for _, u in calificadas
        if u.analisis and u.analisis.estado == "completo"
    ]
    retros = [
        (e, u.retroalimentacion) for e, u in calificadas if u.retroalimentacion
    ]
    publicadas = [(e, r) for e, r in retros if r.estado == "publicada"]
    horas = [
        (en_utc(r.publicada) - en_utc(e.enviada)).total_seconds() / 3600
        for e, r in publicadas
    ]
    # Solo lo publicado: la valoración de un borrador puede cambiar.
    valoraciones = Counter(
        o.valoracion for _, r in publicadas for o in r.observaciones
        if o.origen == "ia"
    )
    juzgadas = valoraciones["correcta"] + valoraciones["incorrecta"]
    pendientes = sorted(
        ((e, r) for e, r in retros if r.estado == "borrador"),
        key=lambda par: par[0].id,
    )
    estados = Counter(r.estado for _, r in retros)

    return {
        "concordancia": concordancia(calificadas),
        "entregas": len(entregas),
        "entregas_hoy": sum(en_utc(e.enviada) >= hoy for e in entregas),
        "estudiantes": len({e.usuario_id for e in entregas}),
        "ejecuciones": len(ejecuciones),
        "fallos_sistema": fallos,
        "porcentaje_sin_fallos": porcentaje(
            len(ejecuciones) - fallos, len(ejecuciones)),
        "porcentaje_casos": promedio([
            100 * u.casos_superados / u.casos_totales
            for _, u in calificadas if u.casos_totales
        ]),
        "alertas_promedio": promedio(alertas),
        "analizadas": len(alertas),
        "por_revisar": estados["borrador"],
        "retro_fallidas": estados["fallo"],
        "retro_en_cola": estados["pendiente"] + estados["generando"],
        "publicadas": len(publicadas),
        "horas_promedio": promedio(horas),
        "horas_mediana": round(median(horas), 1) if horas else None,
        "observaciones_valoradas": juzgadas,
        "porcentaje_correctas": porcentaje(valoraciones["correcta"], juzgadas),
        "practicas": por_practica(calificadas),
        "errores": errores(calificadas),
        "pendientes": [
            {"entrega": e.id, "estudiante": e.usuario.codigo,
             "nombre": nombre_visible(e),
             "practica": e.practica.titulo, "intento": e.intento,
             "enviada": e.enviada}
            for e, _ in pendientes[:5]
        ],
    }
