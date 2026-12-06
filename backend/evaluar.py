"""Uso: python evaluar.py <practica.json> <codigo.cpp>"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from evaluador.contenedor import ErrorDelSistema
from evaluador.evaluacion import evaluar

RESULTADOS = Path(__file__).parent / "resultados"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Evalúa una entrega de programación.")
    parser.add_argument("practica", help="archivo practica.json")
    parser.add_argument("codigo", help="código del estudiante")
    args = parser.parse_args()

    try:
        informe = evaluar(args.practica, args.codigo)
    except (ErrorDelSistema, OSError, ValueError, KeyError) as error:
        print(f"No se pudo evaluar: {error}", file=sys.stderr)
        return 2

    RESULTADOS.mkdir(exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    destino = RESULTADOS / f"{marca}-{Path(args.codigo).stem}.json"
    destino.write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Práctica: {informe['practica']}")
    print(f"Entrega:  {informe['entrega']}")
    if informe["estado"] == "no_compila":
        print("Resultado: NO COMPILA\n")
        print(informe["compilacion"]["mensajes"])
    else:
        for caso in informe["casos"]:
            print(f"  {caso['nombre']}: {caso['veredicto']}")
        print(f"Casos superados: {informe['casos_superados']} de {informe['casos_totales']}")
    print(f"Tiempo total: {informe['segundos_totales']} s")
    print(f"Informe guardado en: {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
