"""Una base anterior recibe las columnas nuevas sin perder datos."""

import unittest

try:
    from sqlalchemy import create_engine, inspect, text
    from sqlalchemy.pool import StaticPool

    from api.migraciones import preparar_base
except ImportError:
    preparar_base = None


@unittest.skipIf(preparar_base is None, "Faltan dependencias")
class PruebasMigraciones(unittest.TestCase):
    def test_agrega_columnas_y_conserva_las_filas(self):
        motor = create_engine("sqlite://", poolclass=StaticPool)
        self.addCleanup(motor.dispose)
        preparar_base(motor)
        with motor.begin() as c:
            for columna in ("formato_entrada", "formato_salida"):
                c.execute(text(f"ALTER TABLE practicas DROP COLUMN {columna}"))
            c.execute(text(
                "INSERT INTO practicas (titulo, enunciado, lenguaje, "
                "limite_segundos, limite_memoria_mb, publicada, creada) "
                "VALUES ('Antigua', 'e', 'cpp', 2, 256, 1, '2026-01-01')"))

            # Una cuenta de antes del registro con correo.
            c.execute(text("ALTER TABLE usuarios DROP COLUMN activo"))
            c.execute(text(
                "INSERT INTO usuarios (codigo, clave, rol, creado) "
                "VALUES ('est-001', 'x', 'estudiante', '2026-01-01')"))

        preparar_base(motor)
        preparar_base(motor)  # repetirlo no falla

        columnas = {c["name"] for c in inspect(motor).get_columns("practicas")}
        self.assertIn("formato_salida", columnas)
        with motor.connect() as c:
            fila = c.execute(text(
                "SELECT titulo, formato_entrada FROM practicas")).one()
            cuenta = c.execute(text(
                "SELECT codigo, activo FROM usuarios")).one()
        self.assertEqual(tuple(fila), ("Antigua", ""))
        # Las cuentas existentes quedan activas.
        self.assertEqual(tuple(cuenta), ("est-001", 1))


if __name__ == "__main__":
    unittest.main()
