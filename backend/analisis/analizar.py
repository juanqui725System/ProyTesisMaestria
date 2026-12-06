"""Se ejecuta dentro del contenedor: analiza un archivo sin ejecutarlo.

Uso: python3 analizar.py <archivo>   (escribe un JSON en la salida estándar)
"""

import json
import subprocess
import sys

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
    encontrados = alertas(archivo)
    informe = {
        "herramientas": f"{version_cppcheck()}; Lizard {lizard.version}",
        "total_alertas": len(encontrados),
        "hallazgos": [
            dict(zip(("linea", "columna", "severidad", "regla", "mensaje"), h))
            for h in encontrados[:MAXIMO_HALLAZGOS]
        ],
        **metricas(archivo),
    }
    print(json.dumps(informe))  # solo ASCII: no depende de la codificación


if __name__ == "__main__":
    main()
