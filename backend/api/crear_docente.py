"""Crea una cuenta docente: python -m api.crear_docente <codigo> [--admin]

La primera cuenta docente es administradora. Con --admin se puede crear otra.
Los demás docentes los crea un administrador desde la web.
"""

import sys
from getpass import getpass

from sqlalchemy import select

from .base_datos import Sesion, motor
from .migraciones import preparar_base
from .modelos import Usuario
from .seguridad import proteger_clave


def main():
    argumentos = [a for a in sys.argv[1:] if a != "--admin"]
    if len(argumentos) != 1:
        sys.exit(__doc__)
    codigo = argumentos[0]
    clave = getpass("Clave (mínimo 8 caracteres): ")
    if len(clave) < 8:
        sys.exit("La clave es demasiado corta.")
    preparar_base(motor)
    with Sesion() as bd:
        if bd.scalar(select(Usuario).where(Usuario.codigo == codigo)):
            sys.exit("Ese código ya existe.")
        hay_administrador = bd.scalar(
            select(Usuario.id).where(Usuario.administrador).limit(1))
        administrador = "--admin" in sys.argv or not hay_administrador
        bd.add(Usuario(codigo=codigo, clave=proteger_clave(clave), rol="docente",
                       administrador=administrador))
        bd.commit()
    print("Cuenta docente creada" + (" (administrador)." if administrador else "."))


if __name__ == "__main__":
    main()
