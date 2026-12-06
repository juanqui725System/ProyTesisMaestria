"""Una base de la estructura anterior pasa a cursos y paralelos sin perder datos."""

import unittest

try:
    from sqlalchemy import create_engine, inspect, text
    from sqlalchemy.pool import StaticPool

    from api.migraciones import preparar_base
except ImportError:
    preparar_base = None


@unittest.skipIf(preparar_base is None, "Faltan dependencias")
class PruebasMigraciones(unittest.TestCase):
    def antigua(self):
        """Una base como la de antes de los cursos, con datos."""
        motor = create_engine("sqlite://", poolclass=StaticPool)
        self.addCleanup(motor.dispose)
        with motor.begin() as c:
            for sentencia in (
                "CREATE TABLE grupos (id INTEGER PRIMARY KEY, nombre "
                "VARCHAR(80) NOT NULL UNIQUE, tipo VARCHAR(20) NOT NULL)",
                "CREATE TABLE practicas (id INTEGER PRIMARY KEY, titulo "
                "VARCHAR(200) NOT NULL, enunciado TEXT NOT NULL, lenguaje "
                "VARCHAR(20) NOT NULL, limite_segundos INTEGER NOT NULL, "
                "limite_memoria_mb INTEGER NOT NULL, publicada BOOLEAN NOT "
                "NULL, creada DATETIME)",
                "CREATE TABLE usuarios (id INTEGER PRIMARY KEY, codigo "
                "VARCHAR(40) NOT NULL UNIQUE, clave VARCHAR(200) NOT NULL, "
                "rol VARCHAR(20) NOT NULL, activo BOOLEAN NOT NULL DEFAULT 1, "
                "creado DATETIME)",
                "INSERT INTO grupos (nombre, tipo) VALUES ('Paralelo A', "
                "'control')",
                "INSERT INTO practicas (titulo, enunciado, lenguaje, "
                "limite_segundos, limite_memoria_mb, publicada, creada) "
                "VALUES ('Antigua', 'e', 'cpp', 2, 256, 1, '2026-01-01')",
            ):
                c.execute(text(sentencia))
            for codigo, rol in (("docente", "docente"), ("otro", "docente"),
                                ("est-001", "estudiante"),
                                ("est-002", "estudiante")):
                c.execute(text(
                    "INSERT INTO usuarios (codigo, clave, rol, creado) "
                    f"VALUES ('{codigo}', 'x', '{rol}', '2026-01-01')"))
        return motor
    def test_pasa_todo_a_un_curso_y_conserva_las_filas(self):
        motor = self.antigua()
        preparar_base(motor)
        preparar_base(motor)  # repetirlo no cambia nada

        with motor.connect() as c:
            curso = c.execute(text("SELECT id, nombre FROM cursos")).one()
            self.assertEqual(curso[1], "Programación I")
            self.assertEqual(c.execute(text("SELECT count(*) FROM cursos")).scalar(), 1)
            # La práctica y el paralelo existentes quedan dentro del curso.
            practica = c.execute(text(
                "SELECT titulo, formato_entrada, curso_id FROM practicas")).one()
            self.assertEqual(tuple(practica), ("Antigua", "", curso[0]))
            grupos = c.execute(text(
                "SELECT nombre, tipo, curso_id FROM grupos ORDER BY id")).all()
            self.assertEqual(tuple(grupos[0]), ("Paralelo A", "control", curso[0]))
            # Los estudiantes sin grupo entran a un paralelo general.
            self.assertEqual(grupos[1][0], "General")
            matriculas = c.execute(text("SELECT count(*) FROM matriculas")).scalar()
            self.assertEqual(matriculas, 2)
            # Todos los docentes dictan el curso, y el más antiguo administra.
            docentes = c.execute(text(
                "SELECT count(*) FROM curso_docentes")).scalar()
            self.assertEqual(docentes, 2)
            admins = c.execute(text(
                "SELECT codigo FROM usuarios WHERE administrador")).scalars().all()
            self.assertEqual(admins, ["docente"])

    def test_una_base_vacia_no_inventa_cursos(self):
        motor = create_engine("sqlite://", poolclass=StaticPool)
        self.addCleanup(motor.dispose)
        preparar_base(motor)
        with motor.connect() as c:
            self.assertEqual(c.execute(text("SELECT count(*) FROM cursos")).scalar(), 0)

    def test_columnas_nuevas(self):
        motor = self.antigua()
        preparar_base(motor)
        for tabla, columna in (("identidades", "apodo"), ("usuarios", "administrador"),
                               ("grupos", "curso_id")):
            columnas = {c["name"] for c in inspect(motor).get_columns(tabla)}
            self.assertIn(columna, columnas)


if __name__ == "__main__":
    unittest.main()
