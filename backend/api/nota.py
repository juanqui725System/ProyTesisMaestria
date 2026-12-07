"""Nota del sistema (indicador 1.3.2): una rúbrica fija, calculada con reglas.

No usa IA: con los mismos resultados da siempre la misma nota, y no sustituye
la calificación del docente; se compara con ella para medir la concordancia.
La rúbrica debe aprobarla el director y no cambiar durante la validación. Si se
modifica, cambia VERSION: cada exportación la registra.
"""

VERSION = "1"

# Puntos de cada criterio; suman 100.
PUNTOS = {
    "compila": 10,
    "casos": 60,
    "alertas": 15,
    "complejidad": 10,
    "duplicacion": 5,
}

ALERTAS_PARA_CERO = 5            # con 5 o más alertas no se suma este criterio
COMPLEJIDAD_SIN_PENALIZAR = 10   # hasta 10 conserva el puntaje completo
COMPLEJIDAD_PARA_CERO = 20       # desde 20 no suma
DUPLICACION_SIN_PENALIZAR = 5.0  # porcentaje
DUPLICACION_PARA_CERO = 30.0

DESCRIPCION = {
    "compila": "El código compila.",
    "casos": "Proporción de casos de prueba superados.",
    "alertas": f"Sin alertas de análisis estático; 0 con {ALERTAS_PARA_CERO} o más.",
    "complejidad": (
        f"Complejidad máxima de {COMPLEJIDAD_SIN_PENALIZAR} o menos; baja "
        f"hasta 0 en {COMPLEJIDAD_PARA_CERO}."
    ),
    "duplicacion": (
        f"Código repetido de {DUPLICACION_SIN_PENALIZAR:g} % o menos; baja "
        f"hasta 0 en {DUPLICACION_PARA_CERO:g} %."
    ),
}


def _descenso(valor, sin_penalizar, para_cero):
    """1 hasta `sin_penalizar`, 0 desde `para_cero`, y lineal en medio."""
    if valor <= sin_penalizar:
        return 1.0
    if valor >= para_cero:
        return 0.0
    return (para_cero - valor) / (para_cero - sin_penalizar)


def calcular(evaluacion):
    """Nota de 0 a 100 de una evaluación, o None si no midió nada (en proceso o
    con falla del sistema). Un código que no compila obtiene 0. Si el análisis
    estático falló, la nota se calcula con los criterios medidos y se lleva a
    100: la falta de una herramienta no penaliza al estudiante."""
    if evaluacion is None or evaluacion.estado not in ("evaluada", "no_compila"):
        return None
    if evaluacion.estado == "no_compila":
        return {
            "total": 0.0, "completa": True,
            "criterios": {c: {"puntos": 0.0, "maximo": m, "medido": True}
                          for c, m in PUNTOS.items()},
        }

    obtenido = {"compila": float(PUNTOS["compila"])}
    obtenido["casos"] = (
        PUNTOS["casos"] * evaluacion.casos_superados / evaluacion.casos_totales
        if evaluacion.casos_totales else 0.0)
    analisis = evaluacion.analisis
    if analisis and analisis.estado == "completo":
        # Un criterio sin dato no se mide, en vez de contar como cero.
        for criterio, valor, sin_penalizar, para_cero in (
            ("alertas", analisis.total_alertas, 0, ALERTAS_PARA_CERO),
            ("complejidad", analisis.complejidad_maxima,
             COMPLEJIDAD_SIN_PENALIZAR, COMPLEJIDAD_PARA_CERO),
            ("duplicacion", analisis.duplicacion,
             DUPLICACION_SIN_PENALIZAR, DUPLICACION_PARA_CERO),
        ):
            if valor is not None:
                obtenido[criterio] = PUNTOS[criterio] * _descenso(
                    valor, sin_penalizar, para_cero)

    posibles = sum(PUNTOS[c] for c in obtenido)
    return {
        "total": round(100 * sum(obtenido.values()) / posibles, 1),
        "completa": len(obtenido) == len(PUNTOS),
        "criterios": {
            c: {"puntos": round(obtenido.get(c, 0.0), 1), "maximo": m,
                "medido": c in obtenido}
            for c, m in PUNTOS.items()
        },
    }
