"""Cambia la clave de una cuenta: python -m api.cambiar_clave <codigo>"""

import sys
from getpass import getpass

from sqlalchemy import delete, select

from .base_datos import Sesion, motor
from .migraciones import preparar_base
from .modelos import SesionAcceso, Usuario
from .seguridad import proteger_clave


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    preparar_base(motor)
    with Sesion() as bd:
        usuario = bd.scalar(select(Usuario).where(Usuario.codigo == sys.argv[1]))
        if not usuario:
            sys.exit("Esa cuenta no existe.")
        clave = getpass("Clave nueva (mínimo 8 caracteres): ")
        if not 8 <= len(clave) <= 100:
            sys.exit("La clave debe tener entre 8 y 100 caracteres.")
        if getpass("Repite la clave: ") != clave:
            sys.exit("Las claves no coinciden.")
        usuario.clave = proteger_clave(clave)
        # Se cierran las sesiones abiertas con la clave anterior.
        bd.execute(delete(SesionAcceso).where(
            SesionAcceso.usuario_id == usuario.id
        ))
        bd.commit()
    print("Clave actualizada.")


if __name__ == "__main__":
    main()
