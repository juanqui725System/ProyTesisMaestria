"""Se ejecuta dentro del contenedor: analiza un archivo sin ejecutarlo.

Uso: python3 analizar.py <archivo>   (escribe un JSON en la salida estándar)

El lenguaje se deduce de la extensión. Alertas: Cppcheck para C++ y Ruff para
Python. Java y C# solo tienen métricas (Lizard): `total_alertas` queda en null,
que significa «no medido», no cero.
"""

import json
import subprocess
import sys
from pathlib import Path

import lizard

MAXIMO_HALLAZGOS = 80
MAXIMO_FUNCIONES = 40
MINIMO_TOKENS_DUPLICADOS = 70


def alertas(archivo):
    """Alertas de Cppcheck, ordenadas por línea."""
    proceso = subprocess.run(
        [
            "cppcheck", "--language=c++", "--std=c++17", "--quiet",
            "--enable=warning,style,performance,portability",
            "--max-configs=4", "--error-exitcode=0",
            "--suppress=missingInclude", "--suppress=missingIncludeSystem",
            "--suppress=checkersReport", "--suppress=normalCheckLevelMaxBranches",
            "--template={line}|{column}|{severity}|{id}|{message}",
            "--template-location=",
            archivo,
        ],
        capture_output=True, text=True, errors="replace",
    )
    if proceso.returncode != 0:
        raise RuntimeError(f"Cppcheck falló: {proceso.stderr[:500]}")
    hallazgos = set()
    for linea in proceso.stderr.splitlines():
        partes = linea.split("|", 4)
        if len(partes) != 5 or not partes[0].isdigit():
            continue
        numero, columna, severidad, regla, mensaje = partes
        if severidad == "information":  # avisos de la herramienta, no del código
            continue
        hallazgos.add((int(numero), int(columna), severidad, regla, mensaje[:300]))
    return sorted(hallazgos)


# Reglas de Ruff elegidas para un curso inicial: errores probables, no estilo.
REGLAS_RUFF = "F,E711,E712,E713,E714,E721,E731,E741,E9"
ERRORES_RUFF = ("F821", "F822", "F823", "F63", "F70", "F72", "E9")


def alertas_python(archivo):
    """Alertas de Ruff, ordenadas por línea."""
    proceso = subprocess.run(
        ["ruff", "check", "--isolated", "--no-cache", "--select", REGLAS_RUFF,
         "--output-format", "json", archivo],
        capture_output=True, text=True, errors="replace",
    )
    if proceso.returncode not in (0, 1):  # 1 = encontró alertas
        raise RuntimeError(f"Ruff falló: {proceso.stderr[:500]}")
    hallazgos = set()
    for h in json.loads(proceso.stdout or "[]"):
        regla = h.get("code") or "ruff"
        severidad = "error" if regla.startswith(ERRORES_RUFF) else (
            "warning" if regla.startswith("F") else "style")
        hallazgos.add((
            h["location"]["row"], h["location"]["column"], severidad, regla,
            h["message"][:300]))
    return sorted(hallazgos)


def version_ruff():
    proceso = subprocess.run(
        ["ruff", "--version"], capture_output=True, text=True, check=True)
    return proceso.stdout.strip()


def metricas(archivo):
    """Complejidad ciclomática, tamaño y duplicación, medidos con Lizard."""
    extensiones = lizard.get_extensions(["duplicate"])
    archivos = list(lizard.analyze([archivo], exts=extensiones))
    duplicados = extensiones[-1]
    list(duplicados.cross_file_process(archivos))
    list(duplicados.get_duplicates(MINIMO_TOKENS_DUPLICADOS))
    funciones = [
        {
            "nombre": f.name[:100],
            "linea": f.start_line,
            "complejidad": f.cyclomatic_complexity,
            "lineas": f.nloc,
            "parametros": len(f.parameters),
        }
        for f in archivos[0].function_list
    ]
    complejidades = [f["complejidad"] for f in funciones]
    return {
        "lineas_codigo": archivos[0].nloc,
        "total_funciones": len(funciones),
        "complejidad_maxima": max(complejidades, default=0),
        "complejidad_promedio": round(
            sum(complejidades) / len(complejidades), 2) if complejidades else 0,
        # Porcentaje de fragmentos repetidos (ignora nombres de variables).
        "duplicacion": round(min(duplicados.duplicate_rate() or 0, 1) * 100, 2),
        "funciones": funciones[:MAXIMO_FUNCIONES],
    }


def version_cppcheck():
    proceso = subprocess.run(
        ["cppcheck", "--version"], capture_output=True, text=True, check=True)
    return proceso.stdout.strip()


def main():
    archivo = sys.argv[1]
    extension = Path(archivo).suffix.lower()
    if extension == ".py":
        encontrados, herramienta = alertas_python(archivo), version_ruff()
    elif extension == ".cpp":
        encontrados, herramienta = alertas(archivo), version_cppcheck()
    else:
        encontrados, herramienta = None, "sin alertas para este lenguaje"
    informe = {
        "herramientas": f"{herramienta}; Lizard {lizard.version}",
        "total_alertas": None if encontrados is None else len(encontrados),
        "hallazgos": [
            dict(zip(("linea", "columna", "severidad", "regla", "mensaje"), h))
            for h in (encontrados or [])[:MAXIMO_HALLAZGOS]
        ],
        **metricas(archivo),
    }
    print(json.dumps(informe))  # solo ASCII: no depende de la codificación


if __name__ == "__main__":
    main()
