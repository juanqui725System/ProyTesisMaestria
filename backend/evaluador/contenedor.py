"""Ejecuta un comando dentro de un contenedor Docker aislado."""

import subprocess
import threading
import time
import uuid
from dataclasses import dataclass

LIMITE_SALIDA = 64 * 1024  # bytes que se conservan de cada salida


class ErrorDelSistema(Exception):
    """Fallo de Docker o del evaluador, no del código del estudiante."""


@dataclass
class Resultado:
    codigo: int
    salida: str
    errores: str
    segundos: float
    tiempo_agotado: bool
    salida_excedida: bool


def argumentos_docker(
    nombre, imagen, comando, montajes, memoria_mb, segundos, procesos=64,
    archivo_mb=50, tmp_mb=64,
):
    """Construye la orden `docker run` con todas las restricciones."""
    args = [
        "docker", "run", "--rm", "-i",
        "--name", nombre,
        "--pull", "never",
        "--network", "none",
        "--memory", f"{memoria_mb}m",
        "--memory-swap", f"{memoria_mb}m",
        "--cpus", "1",
        "--pids-limit", str(procesos),
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--read-only",
        "--tmpfs", f"/tmp:rw,size={tmp_mb}m",
        "--ulimit", f"fsize={archivo_mb * 1024 * 1024}",
        "--user", "65534:65534",
        "--log-driver", "none",
    ]
    for origen, destino, solo_lectura in montajes:
        opcion = f"type=bind,source={origen},target={destino}"
        if solo_lectura:
            opcion += ",readonly"
        args += ["--mount", opcion]
    # `timeout` corta el proceso dentro del contenedor.
    args += [imagen, "timeout", "--signal=KILL", f"{segundos}s", *comando]
    return args


def verificar_imagen(imagen):
    try:
        proceso = subprocess.run(
            ["docker", "image", "inspect", imagen],
            capture_output=True, timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ErrorDelSistema(f"Docker no responde: {error}") from error
    if proceso.returncode != 0:
        detalle = proceso.stderr.decode("utf-8", "replace").strip()
        raise ErrorDelSistema(
            f"No se puede usar la imagen '{imagen}'. "
            f"Comprueba que Docker esté abierto y descárgala con: "
            f"docker pull {imagen}\n{detalle}"
        )


def _leer(flujo, destino, excedido, detener):
    total = 0
    while True:
        bloque = flujo.read1(4096)
        if not bloque:
            return
        if total < LIMITE_SALIDA:
            destino.append(bloque[: LIMITE_SALIDA - total])
        total += len(bloque)
        if total > LIMITE_SALIDA and not excedido.is_set():
            excedido.set()
            # En otro hilo: hay que seguir leyendo, o `docker kill` se bloquea
            # porque nadie vacía la salida del contenedor.
            threading.Thread(target=detener, daemon=True).start()


def _eliminar(nombre):
    """Elimina el contenedor, esté en marcha o no."""
    try:
        subprocess.run(["docker", "rm", "-f", nombre], capture_output=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        pass


def _escribir(flujo, datos):
    try:
        flujo.write(datos)
        flujo.close()
    except OSError:
        pass  # el programa terminó sin leer toda la entrada


def ejecutar(
    imagen, comando, montajes, entrada="", segundos=2, memoria_mb=256,
    procesos=64, archivo_mb=50, tmp_mb=64,
):
    nombre = f"evaluador-{uuid.uuid4().hex[:12]}"
    args = argumentos_docker(
        nombre, imagen, comando, montajes, memoria_mb, segundos, procesos,
        archivo_mb, tmp_mb,
    )

    def detener():
        _eliminar(nombre)

    inicio = time.monotonic()
    try:
        proceso = subprocess.Popen(
            args, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
    except OSError as error:
        raise ErrorDelSistema(f"No se pudo iniciar Docker: {error}") from error

    salida, errores = [], []
    excedido = threading.Event()
    hilos = [
        threading.Thread(target=_leer, args=(proceso.stdout, salida, excedido, detener)),
        threading.Thread(target=_leer, args=(proceso.stderr, errores, excedido, detener)),
        threading.Thread(target=_escribir, args=(proceso.stdin, entrada.encode("utf-8"))),
    ]
    for hilo in hilos:
        hilo.daemon = True
        hilo.start()

    try:
        # Margen amplio: incluye el arranque del contenedor.
        proceso.wait(timeout=segundos + 30)
    except subprocess.TimeoutExpired as error:
        proceso.kill()
        detener()
        raise ErrorDelSistema("El contenedor no terminó a tiempo.") from error

    for hilo in hilos:
        hilo.join(timeout=5)
    for hilo, flujo in zip(hilos, (proceso.stdout, proceso.stderr)):
        if not hilo.is_alive():
            flujo.close()
    duracion = time.monotonic() - inicio
    texto_errores = b"".join(errores).decode("utf-8", "replace")

    if proceso.returncode == 125:
        raise ErrorDelSistema(f"Docker rechazó la ejecución: {texto_errores.strip()}")

    # 137 = proceso eliminado; si además se cumplió el plazo, fue por tiempo.
    tiempo_agotado = (
        proceso.returncode in (124, 137)
        and duracion >= segundos
        and not excedido.is_set()
    )
    return Resultado(
        codigo=proceso.returncode,
        salida=b"".join(salida).decode("utf-8", "replace"),
        errores=texto_errores,
        segundos=round(duracion, 3),
        tiempo_agotado=tiempo_agotado,
        salida_excedida=excedido.is_set(),
    )
