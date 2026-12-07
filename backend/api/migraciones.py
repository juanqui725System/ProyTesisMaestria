"""Prepara la base al iniciar: crea las tablas, agrega las columnas nuevas y
mueve los datos antiguos a la estructura actual.

`create_all` no modifica tablas existentes. Cada columna que se agregue a una
tabla ya creada debe anotarse en COLUMNAS_NUEVAS. Todo es repetible: si ya se
aplicó, no hace nada. Antes de cambios grandes, haz una copia de seguridad.
"""

from datetime import date

from sqlalchemy import inspect, text
from sqlalchemy.exc import DBAPIError

from . import modelos  # noqa: F401  (registra las tablas)
from .base_datos import Base

COLUMNAS_NUEVAS = (
    ("practicas", "grupo", "VARCHAR(120) NOT NULL DEFAULT ''"),
    ("practicas", "fecha_limite", "TIMESTAMP WITH TIME ZONE"),
    ("practicas", "formato_entrada", "TEXT NOT NULL DEFAULT ''"),
    ("practicas", "formato_salida", "TEXT NOT NULL DEFAULT ''"),
    ("usuarios", "activo", "BOOLEAN NOT NULL DEFAULT TRUE"),
    ("usuarios", "administrador", "BOOLEAN NOT NULL DEFAULT FALSE"),
    ("identidades", "nombres", "VARCHAR(120) NOT NULL DEFAULT ''"),
    ("identidades", "apellidos", "VARCHAR(120) NOT NULL DEFAULT ''"),
    ("identidades", "apodo", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("grupos", "curso_id", "INTEGER REFERENCES cursos(id)"),
    ("practicas", "curso_id", "INTEGER REFERENCES cursos(id)"),
    ("entregas", "nota_docente", "DOUBLE PRECISION"),
    ("entregas", "nota_docente_en", "TIMESTAMP WITH TIME ZONE"),
    ("entregas", "nota_docente_por", "INTEGER REFERENCES usuarios(id)"),
    ("curso_docentes", "todos_los_paralelos", "BOOLEAN NOT NULL DEFAULT TRUE"),
    ("matriculas", "codigo_inscripcion_id",
     "INTEGER REFERENCES codigos_inscripcion(id)"),
)


def _existe(motor, tabla, columna):
    return any(c["name"] == columna for c in inspect(motor).get_columns(tabla))


def _agregar_columnas(motor):
    for tabla, columna, definicion in COLUMNAS_NUEVAS:
        if _existe(motor, tabla, columna):
            continue
        try:
            with motor.begin() as conexion:
                conexion.execute(text(
                    f"ALTER TABLE {tabla} ADD COLUMN {columna} {definicion}"))
        except DBAPIError:
            # La API y el trabajador pueden arrancar a la vez.
            if not _existe(motor, tabla, columna):
                raise


def _gestion_actual():
    hoy = date.today()
    return f"{1 if hoy.month <= 6 else 2}/{hoy.year}"


def _migrar_datos(motor):
    """Pasa la estructura de un solo curso a la de varios cursos y docentes."""
    with motor.begin() as c:
        if motor.dialect.name == "postgresql":
            # La API y el trabajador pueden arrancar a la vez: uno espera al otro.
            c.execute(text("SELECT pg_advisory_xact_lock(7243001)"))
        cursos = c.execute(text("SELECT count(*) FROM cursos")).scalar()
        hay_datos = c.execute(text(
            "SELECT (SELECT count(*) FROM grupos) + (SELECT count(*) FROM "
            "practicas) + (SELECT count(*) FROM usuarios WHERE rol = "
            "'estudiante')")).scalar()
        if not cursos and hay_datos:
            curso = c.execute(
                text("INSERT INTO cursos (nombre, gestion, activo, "
                     "mostrar_nombres, creado) VALUES (:n, :g, TRUE, FALSE, "
                     "CURRENT_TIMESTAMP) RETURNING id"),
                {"n": "Programación I", "g": _gestion_actual()}).scalar()
            c.execute(text(
                "INSERT INTO curso_docentes (curso_id, usuario_id) "
                "SELECT :c, id FROM usuarios WHERE rol = 'docente'"),
                {"c": curso})
            for tabla in ("grupos", "practicas"):
                c.execute(text(
                    f"UPDATE {tabla} SET curso_id = :c WHERE curso_id IS NULL"),
                    {"c": curso})
            _matricular_estudiantes(c, curso)

        # Siempre debe haber un administrador: el docente más antiguo.
        if not c.execute(text(
                "SELECT count(*) FROM usuarios WHERE administrador")).scalar():
            c.execute(text(
                "UPDATE usuarios SET administrador = TRUE WHERE id = "
                "(SELECT min(id) FROM usuarios WHERE rol = 'docente')"))

        if motor.dialect.name == "postgresql":
            # Antes el nombre del grupo era único en todo el sistema; ahora lo
            # es dentro de cada curso (índice uq_grupos_curso_nombre).
            c.execute(text(
                "ALTER TABLE grupos DROP CONSTRAINT IF EXISTS grupos_nombre_key"))
            c.execute(text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_grupos_curso_nombre "
                "ON grupos (curso_id, nombre)"))
            c.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_practicas_curso_id "
                "ON practicas (curso_id)"))


def _matricular_estudiantes(c, curso):
    """El grupo que tenía cada estudiante pasa a ser su matrícula."""
    hay_columna = c.execute(text(
        "SELECT count(*) FROM information_schema.columns WHERE table_name = "
        "'usuarios' AND column_name = 'grupo_id'")).scalar() \
        if c.dialect.name == "postgresql" else 0
    if hay_columna:
        c.execute(text(
            "INSERT INTO matriculas (usuario_id, grupo_id, activa, creada) "
            "SELECT id, grupo_id, TRUE, CURRENT_TIMESTAMP FROM usuarios "
            "WHERE grupo_id IS NOT NULL AND rol = 'estudiante'"))
    # Los estudiantes sin grupo entran a un paralelo general para no perder
    # el acceso a las prácticas.
    sin_grupo = c.execute(text(
        "SELECT id FROM usuarios WHERE rol = 'estudiante' AND id NOT IN "
        "(SELECT usuario_id FROM matriculas)")).scalars().all()
    if sin_grupo:
        general = c.execute(
            text("INSERT INTO grupos (curso_id, nombre, tipo) VALUES (:c, "
                 "'General', 'experimental') RETURNING id"),
            {"c": curso}).scalar()
        for usuario in sin_grupo:
            c.execute(text(
                "INSERT INTO matriculas (usuario_id, grupo_id, activa, creada) "
                "VALUES (:u, :g, TRUE, CURRENT_TIMESTAMP)"),
                {"u": usuario, "g": general})
    if hay_columna:
        # Ya está en `matriculas`; la columna antigua dejaría de usarse.
        c.execute(text("ALTER TABLE usuarios DROP COLUMN grupo_id"))


def preparar_base(motor):
    Base.metadata.create_all(motor)
    _agregar_columnas(motor)
    _migrar_datos(motor)
