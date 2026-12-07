"""Cola de retroalimentación: qué entregas la reciben y cómo se genera."""

import os
from datetime import timedelta

from sqlalchemy import func, select

from ia import proveedor
from ia.contexto import VERSION

from .analisis_estatico import limpiar
from .modelos import (
    Entrega, Evaluacion, Observacion, Retroalimentacion, Usuario, ahora,
)
from .permisos import grupo_en_el_curso


def corresponde(bd, entrega, evaluacion):
    """El grupo de control no recibe retroalimentación de la IA."""
    if evaluacion.estado not in ("evaluada", "no_compila"):
        return False
    usuario = bd.get(Usuario, entrega.usuario_id)
    if usuario.rol != "estudiante":
        return False
    # La condición es la del paralelo del estudiante en el curso de la práctica.
    grupo = grupo_en_el_curso(bd, usuario.id, entrega.practica.curso_id)
    return grupo is None or grupo.tipo != "control"


def enunciado_completo(practica):
    partes = [practica.enunciado]
    if practica.formato_entrada:
        partes.append(f"Entrada:\n{practica.formato_entrada}")
    if practica.formato_salida:
        partes.append(f"Salida:\n{practica.formato_salida}")
    return "\n\n".join(partes)


def datos_para_ia(entrega, evaluacion):
    """Solo lo necesario. De los casos ocultos van el nombre y el veredicto."""
    casos = []
    for resultado in evaluacion.resultados:
        caso = resultado.caso
        datos = {"nombre": caso.nombre, "veredicto": resultado.veredicto,
                 "oculto": caso.oculto}
        if not caso.oculto:
            datos.update(
                entrada=caso.entrada[:2000], salida_esperada=caso.salida[:2000],
                salida_obtenida=resultado.salida_obtenida[:2000],
                errores=resultado.errores[:2000],
            )
        casos.append(datos)
    analisis = evaluacion.analisis
    return {
        "enunciado": enunciado_completo(entrega.practica),
        "lenguaje": entrega.lenguaje,
        "codigo": entrega.codigo,
        "estado": evaluacion.estado,
        "casos": casos,
        "mensajes_compilacion": evaluacion.mensajes_compilacion[:6000],
        "analisis": None if not analisis or analisis.estado != "completo" else {
            "complejidad_maxima": analisis.complejidad_maxima,
            "duplicacion_porcentaje": analisis.duplicacion,
            "alertas": [
                {"linea": h.linea, "regla": h.regla, "mensaje": h.mensaje}
                for h in analisis.hallazgos[:30]
            ],
        },
    }


def limite_alcanzado(bd):
    limite = int(os.environ.get("IA_LIMITE_DIARIO") or 100)
    usadas = bd.scalar(
        select(func.count()).select_from(Retroalimentacion)
        .where(Retroalimentacion.intentada >= ahora() - timedelta(days=1))
    )
    return usadas >= limite


def tomar_pendiente(bd):
    retro = bd.scalar(
        select(Retroalimentacion)
        .where(Retroalimentacion.estado == "pendiente")
        .order_by(Retroalimentacion.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if retro:
        retro.estado = "generando"
        bd.commit()
    return retro


def generar(bd, retro):
    """Si el fallo es temporal, la devuelve a la cola y propaga el error."""
    evaluacion = bd.get(Evaluacion, retro.evaluacion_id)
    entrega = bd.get(Entrega, evaluacion.entrega_id)
    try:
        respuesta = proveedor.generar(datos_para_ia(entrega, evaluacion))
    except proveedor.ErrorTemporal:
        retro.estado = "pendiente"
        bd.commit()
        raise
    except Exception as error:
        retro.estado = "fallo"
        retro.fallo = limpiar(f"{type(error).__name__}: {error}")
        retro.intentada = ahora()
        bd.commit()
        return retro

    informe = respuesta["informe"]
    retro.estado = "borrador"
    retro.fallo = ""
    retro.intentada = ahora()
    retro.version_instrucciones = VERSION
    retro.informe_ia = informe
    retro.resumen = limpiar(informe["resumen"])
    retro.fortalezas = limpiar(informe["fortalezas"])
    for campo in ("modelo", "tokens_entrada", "tokens_salida", "segundos"):
        setattr(retro, campo, respuesta[campo])
    retro.observaciones = [
        Observacion(
            origen="ia", tipo=o["tipo"], linea=max(o["linea"], 0),
            explicacion=limpiar(o["explicacion"]),
            sugerencia=limpiar(o["sugerencia"]),
            explicacion_ia=limpiar(o["explicacion"]),
            sugerencia_ia=limpiar(o["sugerencia"]),
        )
        for o in informe["observaciones"]
    ]
    bd.commit()
    return retro
