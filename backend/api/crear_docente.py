"""Crea la primera cuenta docente: python -m api.crear_docente <codigo>"""

import sys
from getpass import getpass

from sqlalchemy import select

from .base_datos import Sesion, motor
from .migraciones import preparar_base
from .modelos import Usuario
from .seguridad import proteger_clave


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    codigo = sys.argv[1]
    clave = getpass("Clave (mínimo 8 caracteres): ")
    if len(clave) < 8:
        sys.exit("La clave es demasiado corta.")
    preparar_base(motor)
    with Sesion() as bd:
        if bd.scalar(select(Usuario).where(Usuario.codigo == codigo)):
            sys.exit("Ese código ya existe.")
        bd.add(Usuario(codigo=codigo, clave=proteger_clave(clave), rol="docente"))
        bd.commit()
    print("Cuenta docente creada.")


if __name__ == "__main__":
    main()
