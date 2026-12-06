"""Carga un estudiante de prueba y la práctica de ejemplo: python -m api.datos_ejemplo

Sirve mientras no existan las pantallas del docente.
"""

import json
from getpass import getpass
from pathlib import Path

from sqlalchemy import select

from .base_datos import Sesion, motor
from .migraciones import preparar_base
from .modelos import CasoPrueba, Practica, Usuario
from .seguridad import proteger_clave

EJEMPLO = Path(__file__).resolve().parent.parent / "practicas/suma/practica.json"
CODIGO = "est-001"


def main():
    preparar_base(motor)
    datos = json.loads(EJEMPLO.read_text(encoding="utf-8"))
    with Sesion() as bd:
        if bd.scalar(select(Usuario).where(Usuario.codigo == CODIGO)):
            print(f"El estudiante {CODIGO} ya existe.")
        else:
            clave = getpass(f"Clave para {CODIGO} (mínimo 8 caracteres): ")
            if len(clave) < 8:
                raise SystemExit("La clave es demasiado corta.")
            bd.add(Usuario(codigo=CODIGO, clave=proteger_clave(clave),
                           rol="estudiante"))
            print(f"Estudiante {CODIGO} creado.")

        if bd.scalar(select(Practica).where(Practica.titulo == datos["titulo"])):
            print("La práctica de ejemplo ya existe.")
        else:
            casos = [CasoPrueba(**caso) for caso in datos.pop("casos")]
            casos[-1].oculto = True  # para ver cómo se muestra un caso oculto
            bd.add(Practica(**datos, publicada=True, casos=casos))
            print("Práctica de ejemplo publicada.")
        bd.commit()


if __name__ == "__main__":
    main()
