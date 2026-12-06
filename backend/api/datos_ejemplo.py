"""Carga un curso de ejemplo con un estudiante y la práctica de ejemplo:
python -m api.datos_ejemplo
"""

import json
from getpass import getpass
from pathlib import Path

from sqlalchemy import select

from .base_datos import Sesion, motor
from .migraciones import preparar_base
from .modelos import (
    CasoPrueba, Curso, CursoDocente, Grupo, Matricula, Practica, Usuario,
)
from .seguridad import proteger_clave

EJEMPLO = Path(__file__).resolve().parent.parent / "practicas/suma/practica.json"
CODIGO = "est-001"
CURSO = ("Curso de ejemplo", "1/2027")


def main():
    preparar_base(motor)
    datos = json.loads(EJEMPLO.read_text(encoding="utf-8"))
    with Sesion() as bd:
        curso = bd.scalar(select(Curso).where(
            Curso.nombre == CURSO[0], Curso.gestion == CURSO[1]))
        if curso:
            print("El curso de ejemplo ya existe.")
        else:
            curso = Curso(nombre=CURSO[0], gestion=CURSO[1])
            bd.add(curso)
            bd.flush()
            for docente in bd.scalars(select(Usuario).where(
                    Usuario.rol == "docente")):
                bd.add(CursoDocente(curso_id=curso.id, usuario_id=docente.id))
            bd.add(Grupo(curso_id=curso.id, nombre="A", tipo="experimental"))
            bd.flush()
            print("Curso de ejemplo creado, con el paralelo A.")

        paralelo = bd.scalar(select(Grupo).where(Grupo.curso_id == curso.id))
        if bd.scalar(select(Usuario).where(Usuario.codigo == CODIGO)):
            print(f"El estudiante {CODIGO} ya existe.")
        else:
            clave = getpass(f"Clave para {CODIGO} (mínimo 8 caracteres): ")
            if len(clave) < 8:
                raise SystemExit("La clave es demasiado corta.")
            usuario = Usuario(codigo=CODIGO, clave=proteger_clave(clave),
                              rol="estudiante")
            usuario.matriculas = [Matricula(grupo_id=paralelo.id)]
            bd.add(usuario)
            print(f"Estudiante {CODIGO} creado en el paralelo A.")

        if bd.scalar(select(Practica).where(
                Practica.titulo == datos["titulo"], Practica.curso_id == curso.id)):
            print("La práctica de ejemplo ya existe.")
        else:
            casos = [CasoPrueba(**caso) for caso in datos.pop("casos")]
            casos[-1].oculto = True  # para ver cómo se muestra un caso oculto
            bd.add(Practica(**datos, curso_id=curso.id, publicada=True,
                            casos=casos))
            print("Práctica de ejemplo publicada.")
        bd.commit()


if __name__ == "__main__":
    main()
