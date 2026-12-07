"""Compila una entrega y la compara con los casos de prueba de una práctica."""

import json
import shutil
import tempfile
import time
from datetime import datetime
from pathlib import Path

from . import contenedor
from .adaptadores import ADAPTADORES


def normalizar(texto):
    """Ignora espacios al final de cada línea y líneas vacías al final."""
    lineas = [linea.rstrip() for linea in texto.replace("\r\n", "\n").split("\n")]
    while lineas and not lineas[-1]:
        lineas.pop()
    return "\n".join(lineas)


def clasificar(resultado, esperada):
    if resultado.salida_excedida:
        return "salida_excesiva"
    if resultado.tiempo_agotado:
        return "tiempo_agotado"
    if resultado.codigo != 0:
        return "error_de_ejecucion"
    if normalizar(resultado.salida) != normalizar(esperada):
        return "salida_incorrecta"
    return "correcto"


def cargar_practica(ruta):
    practica = json.loads(Path(ruta).read_text(encoding="utf-8"))
    if practica.get("lenguaje") not in ADAPTADORES:
        raise ValueError(f"Lenguaje no disponible: {practica.get('lenguaje')}")
    if not practica.get("casos"):
        raise ValueError("La práctica no tiene casos de prueba.")
    return practica


def evaluar(ruta_practica, ruta_codigo):
    return evaluar_practica(cargar_practica(ruta_practica), ruta_codigo)


def evaluar_practica(practica, ruta_codigo):
    """Evalúa una entrega contra una práctica ya cargada en memoria."""
    adaptador = ADAPTADORES[practica["lenguaje"]]
    segundos = practica.get("limite_segundos", 2)
    memoria = practica.get("limite_memoria_mb", 256)
    inicio = time.monotonic()
    informe = {
        "practica": practica["titulo"],
        "entrega": Path(ruta_codigo).name,
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
        "estado": "evaluada",
        "compilacion": None,
        "casos": [],
        "casos_superados": 0,
        "casos_totales": len(practica["casos"]),
    }

    contenedor.verificar_imagen(adaptador.imagen)

    with tempfile.TemporaryDirectory(prefix="evaluador-") as temporal:
        fuente = Path(temporal, "src")
        trabajo = Path(temporal, "work")
        fuente.mkdir()
        trabajo.mkdir()
        shutil.copyfile(ruta_codigo, fuente / adaptador.archivo_fuente)
        for nombre, contenido in adaptador.archivos_extra:
            (fuente / nombre).write_text(contenido, encoding="utf-8")

        compilacion = contenedor.ejecutar(
            adaptador.imagen,
            adaptador.compilar,
            [(fuente, "/src", True), (trabajo, "/work", False)],
            segundos=adaptador.segundos_compilacion,
            memoria_mb=adaptador.memoria_compilacion_mb,
            procesos=adaptador.procesos,
            archivo_mb=adaptador.archivo_compilacion_mb,
            tmp_mb=adaptador.tmp_compilacion_mb,
        )
        correcta = compilacion.codigo == 0
        mensajes = compilacion.errores
        if adaptador.mensajes_en_salida:
            mensajes = compilacion.salida + compilacion.errores
        if adaptador.ignorar_lineas:
            mensajes = "\n".join(
                linea for linea in mensajes.splitlines()
                if not linea.startswith(adaptador.ignorar_lineas))
        informe["compilacion"] = {
            "correcta": correcta,
            "mensajes": mensajes[-20000:],
        }

        if not correcta:
            informe["estado"] = "no_compila"
        else:
            for caso in practica["casos"]:
                resultado = contenedor.ejecutar(
                    adaptador.imagen,
                    adaptador.ejecutar,
                    [(trabajo, "/work", True)],
                    entrada=caso["entrada"],
                    segundos=segundos + adaptador.margen_segundos,
                    memoria_mb=memoria,
                    procesos=adaptador.procesos,
                )
                veredicto = clasificar(resultado, caso["salida"])
                informe["casos"].append({
                    "nombre": caso["nombre"],
                    "veredicto": veredicto,
                    "entrada": caso["entrada"],
                    "salida_esperada": caso["salida"],
                    "salida_obtenida": resultado.salida,
                    "errores": resultado.errores,
                    "segundos": resultado.segundos,
                })
                if veredicto == "correcto":
                    informe["casos_superados"] += 1

    informe["segundos_totales"] = round(time.monotonic() - inicio, 3)
    return informe
