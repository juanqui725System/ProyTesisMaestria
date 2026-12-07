"""Evalúa las entregas pendientes. Inicio: python -m api.trabajador

Pensado para ejecutar un solo trabajador a la vez.
"""

import tempfile
import threading
import time
from pathlib import Path

from sqlalchemy import select, update

from evaluador.adaptadores import ADAPTADORES
from evaluador.evaluacion import evaluar_practica
from ia import proveedor

from . import retro
from .analisis_estatico import crear_analisis, limpiar
from .base_datos import Sesion, motor
from .migraciones import preparar_base
from .configuracion import cargar_entorno
from .modelos import (
    Entrega, Evaluacion, ResultadoCaso, Retroalimentacion, ahora,
)


def tomar_pendiente(bd):
    entrega = bd.scalar(
        select(Entrega)
        .where(Entrega.estado == "pendiente")
        .order_by(Entrega.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if entrega:
        entrega.estado = "en_proceso"
        bd.commit()
    return entrega


def evaluar_entrega(bd, entrega):
    practica = entrega.practica
    casos = list(practica.casos)
    datos = {
        "titulo": practica.titulo,
        "lenguaje": entrega.lenguaje,
        "limite_segundos": practica.limite_segundos,
        "limite_memoria_mb": practica.limite_memoria_mb,
        "casos": [
            {"nombre": c.nombre, "entrada": c.entrada, "salida": c.salida}
            for c in casos
        ],
    }
    evaluacion = Evaluacion(
        entrega_id=entrega.id, casos_totales=len(casos), iniciada=ahora()
    )
    inicio = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix="entrega-") as carpeta:
            fuente = Path(carpeta, ADAPTADORES[entrega.lenguaje].archivo_fuente)
            fuente.write_bytes(entrega.codigo.encode("utf-8"))
            informe = evaluar_practica(datos, fuente)
    except Exception as error:  # se registra el fallo y se sigue con las demás
        evaluacion.estado = "error_sistema"
        evaluacion.fallo_sistema = limpiar(f"{type(error).__name__}: {error}")
        evaluacion.segundos = round(time.monotonic() - inicio, 3)
    else:
        evaluacion.estado = informe["estado"]
        evaluacion.mensajes_compilacion = limpiar(informe["compilacion"]["mensajes"])
        evaluacion.casos_superados = informe["casos_superados"]
        evaluacion.segundos = informe["segundos_totales"]
        evaluacion.resultados = [
            ResultadoCaso(
                caso_id=caso.id,
                veredicto=resultado["veredicto"],
                salida_obtenida=limpiar(resultado["salida_obtenida"]),
                errores=limpiar(resultado["errores"]),
                segundos=resultado["segundos"],
            )
            for caso, resultado in zip(casos, informe["casos"])
        ]
        # Solo se mide código que compila, para que las medidas sean comparables.
        if evaluacion.estado == "evaluada":
            evaluacion.analisis = crear_analisis(entrega)
    entrega.estado = evaluacion.estado
    bd.add(evaluacion)
    if retro.corresponde(bd, entrega, evaluacion):
        evaluacion.retroalimentacion = Retroalimentacion()
    bd.commit()
    return evaluacion


def generar_retroalimentaciones():
    """Corre en otro hilo: esperar al modelo no debe frenar las evaluaciones."""
    avisado = False
    while True:
        pausa = 2
        try:
            with Sesion() as bd:
                if retro.limite_alcanzado(bd):
                    if not avisado:
                        print("IA: se alcanzó el límite diario.", flush=True)
                        avisado = True
                    pausa = 60
                else:
                    avisado = False
                    pendiente = retro.tomar_pendiente(bd)
                    if pendiente:
                        retro.generar(bd, pendiente)
                        print(f"Retroalimentación {pendiente.id}: "
                              f"{pendiente.estado}", flush=True)
                        pausa = 0
        except Exception as error:
            print(f"IA: {error}\nSe reintentará en un minuto.", flush=True)
            pausa = 60
        time.sleep(pausa)


def main():
    cargar_entorno()
    preparar_base(motor)
    with Sesion() as bd:
        # Recupera lo que quedó a medias si el trabajador se detuvo.
        bd.execute(
            update(Entrega)
            .where(Entrega.estado == "en_proceso")
            .values(estado="pendiente")
        )
        bd.execute(
            update(Retroalimentacion)
            .where(Retroalimentacion.estado == "generando")
            .values(estado="pendiente")
        )
        bd.commit()
    if proveedor.configurada():
        print(f"IA activa con el modelo {proveedor.modelo()}.", flush=True)
        threading.Thread(target=generar_retroalimentaciones, daemon=True).start()
    else:
        print("IA sin clave (backend/.env): las retroalimentaciones quedan "
              "pendientes.", flush=True)
    print("Trabajador en espera de entregas. Ctrl+C para detener.", flush=True)
    while True:
        try:
            with Sesion() as bd:
                entrega = tomar_pendiente(bd)
                if entrega:
                    evaluacion = evaluar_entrega(bd, entrega)
                    print(f"Entrega {entrega.id}: {evaluacion.estado}", flush=True)
                    continue
        except KeyboardInterrupt:
            raise
        except Exception as error:
            print(f"Error del trabajador: {error}", flush=True)
            time.sleep(5)
        time.sleep(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
