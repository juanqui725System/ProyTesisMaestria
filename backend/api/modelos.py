"""Tablas de la base de datos."""

from datetime import datetime, timezone

from sqlalchemy import (
    JSON, DateTime, ForeignKey, Index, String, Text, UniqueConstraint, false,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base_datos import Base


def ahora():
    return datetime.now(timezone.utc)


def columna_fecha():
    return mapped_column(DateTime(timezone=True), default=ahora)


class Curso(Base):
    """Una materia en una gestión, por ejemplo Programación I 1/2027."""

    __tablename__ = "cursos"
    __table_args__ = (UniqueConstraint("nombre", "gestion"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    gestion: Mapped[str] = mapped_column(String(20))
    # Un curso archivado deja de aparecer, pero conserva sus datos.
    activo: Mapped[bool] = mapped_column(default=True, server_default=true())
    # Si es falso, el docente ve solo códigos anónimos en la revisión.
    mostrar_nombres: Mapped[bool] = mapped_column(
        default=False, server_default=false()
    )
    creado: Mapped[datetime] = columna_fecha()


class CursoDocente(Base):
    """Qué docentes dictan cada curso."""

    __tablename__ = "curso_docentes"

    curso_id: Mapped[int] = mapped_column(
        ForeignKey("cursos.id"), primary_key=True
    )
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id"), primary_key=True
    )
    # Si es falso, solo ve los paralelos de `grupo_docentes`.
    todos_los_paralelos: Mapped[bool] = mapped_column(
        default=True, server_default=true()
    )


class GrupoDocente(Base):
    """Qué paralelos dicta un docente que no dicta todos los de su curso."""

    __tablename__ = "grupo_docentes"

    grupo_id: Mapped[int] = mapped_column(
        ForeignKey("grupos.id"), primary_key=True
    )
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id"), primary_key=True
    )


class Grupo(Base):
    """Un paralelo de un curso. Su tipo es la condición del estudio: el
    experimental recibe retroalimentación de la IA y el de control no."""

    __tablename__ = "grupos"
    __table_args__ = (
        Index("uq_grupos_curso_nombre", "curso_id", "nombre", unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    curso_id: Mapped[int] = mapped_column(ForeignKey("cursos.id"))
    nombre: Mapped[str] = mapped_column(String(80))
    tipo: Mapped[str] = mapped_column(String(20))  # experimental | control

    curso: Mapped[Curso] = relationship()


class Usuario(Base):
    """Cuenta de un estudiante o un docente. Sin datos personales: estos están
    en `Identidad`. El estudiante se identifica con un código anónimo."""

    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(40), unique=True)
    clave: Mapped[str] = mapped_column(String(200))  # derivada con scrypt
    rol: Mapped[str] = mapped_column(String(20))  # estudiante | docente
    # Un docente administrador crea docentes y ve todos los cursos.
    administrador: Mapped[bool] = mapped_column(
        default=False, server_default=false()
    )
    # Una cuenta bloqueada no puede ingresar, pero conserva su historial.
    activo: Mapped[bool] = mapped_column(default=True, server_default=true())
    creado: Mapped[datetime] = columna_fecha()

    identidad: Mapped["Identidad | None"] = relationship()
    matriculas: Mapped[list["Matricula"]] = relationship()


class Matricula(Base):
    """En qué paralelo está un estudiante. Puede estar en varios cursos."""

    __tablename__ = "matriculas"
    __table_args__ = (UniqueConstraint("usuario_id", "grupo_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id"), index=True
    )
    grupo_id: Mapped[int] = mapped_column(ForeignKey("grupos.id"), index=True)
    # Retirado del paralelo: ya no ve ni entrega las prácticas del curso.
    activa: Mapped[bool] = mapped_column(default=True, server_default=true())
    # Con qué código de inscripción entró, si fue así.
    codigo_inscripcion_id: Mapped[int | None] = mapped_column(
        ForeignKey("codigos_inscripcion.id")
    )
    creada: Mapped[datetime] = columna_fecha()

    grupo: Mapped[Grupo] = relationship()

class CodigoInscripcion(Base):
    """Código que el docente comunica en clase para que los estudiantes se
    registren. Decide a qué grupo entran."""

    __tablename__ = "codigos_inscripcion"

    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True)
    grupo_id: Mapped[int] = mapped_column(ForeignKey("grupos.id"))
    activo: Mapped[bool] = mapped_column(default=True)
    vence: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    creado: Mapped[datetime] = columna_fecha()

    grupo: Mapped[Grupo] = relationship()


class Identidad(Base):
    """Datos personales, separados de los de la investigación: solo sirven para
    ingresar y para que el docente sepa quién es cada código. No se exportan."""

    __tablename__ = "identidades"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id"), unique=True
    )
    correo: Mapped[str] = mapped_column(String(120), unique=True)
    nombres: Mapped[str] = mapped_column(String(120), default="", server_default="")
    apellidos: Mapped[str] = mapped_column(String(120), default="", server_default="")
    # Nombre que ve el propio estudiante; opcional.
    apodo: Mapped[str] = mapped_column(String(40), default="", server_default="")
    codigo_inscripcion_id: Mapped[int | None] = mapped_column(
        ForeignKey("codigos_inscripcion.id")
    )
    consentimiento_version: Mapped[str] = mapped_column(String(20))
    consentimiento_fecha: Mapped[datetime] = columna_fecha()
    creada: Mapped[datetime] = columna_fecha()


class SesionAcceso(Base):
    __tablename__ = "sesiones"

    huella: Mapped[str] = mapped_column(String(64), primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    vence: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Practica(Base):
    __tablename__ = "practicas"

    id: Mapped[int] = mapped_column(primary_key=True)
    curso_id: Mapped[int] = mapped_column(ForeignKey("cursos.id"), index=True)
    titulo: Mapped[str] = mapped_column(String(200))
    # Agrupa ejercicios de una misma práctica (ej. «Práctica 1»); vacío = suelta.
    grupo: Mapped[str] = mapped_column(String(120), default="", server_default="")
    enunciado: Mapped[str] = mapped_column(Text)
    formato_entrada: Mapped[str] = mapped_column(
        Text, default="", server_default=""
    )
    formato_salida: Mapped[str] = mapped_column(
        Text, default="", server_default=""
    )
    lenguaje: Mapped[str] = mapped_column(String(20))
    limite_segundos: Mapped[int]
    limite_memoria_mb: Mapped[int]
    publicada: Mapped[bool] = mapped_column(default=False)
    # Pasada esta fecha ya no se reciben entregas; None = sin plazo.
    fecha_limite: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    creada: Mapped[datetime] = columna_fecha()

    curso: Mapped[Curso] = relationship()
    casos: Mapped[list["CasoPrueba"]] = relationship(
        order_by="CasoPrueba.id", cascade="all, delete-orphan"
    )


class CasoPrueba(Base):
    __tablename__ = "casos_prueba"

    id: Mapped[int] = mapped_column(primary_key=True)
    practica_id: Mapped[int] = mapped_column(ForeignKey("practicas.id"))
    nombre: Mapped[str] = mapped_column(String(100))
    entrada: Mapped[str] = mapped_column(Text)
    salida: Mapped[str] = mapped_column(Text)
    oculto: Mapped[bool] = mapped_column(default=False)


class Entrega(Base):
    __tablename__ = "entregas"
    __table_args__ = (UniqueConstraint("usuario_id", "practica_id", "intento"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    practica_id: Mapped[int] = mapped_column(ForeignKey("practicas.id"))
    lenguaje: Mapped[str] = mapped_column(String(20))
    codigo: Mapped[str] = mapped_column(Text)
    intento: Mapped[int]
    # pendiente | en_proceso | evaluada | no_compila | error_sistema
    estado: Mapped[str] = mapped_column(String(20), default="pendiente", index=True)
    enviada: Mapped[datetime] = columna_fecha()
    # Nota de 0 a 100 que pone el docente; se compara con la del sistema.
    nota_docente: Mapped[float | None]
    nota_docente_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True))
    nota_docente_por: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id"))

    practica: Mapped[Practica] = relationship()
    usuario: Mapped[Usuario] = relationship(foreign_keys=[usuario_id])
    evaluaciones: Mapped[list["Evaluacion"]] = relationship(order_by="Evaluacion.id")


class Evaluacion(Base):
    """Cada ejecución del evaluador, también las que fallan por el sistema."""

    __tablename__ = "evaluaciones"

    id: Mapped[int] = mapped_column(primary_key=True)
    entrega_id: Mapped[int] = mapped_column(ForeignKey("entregas.id"), index=True)
    estado: Mapped[str] = mapped_column(String(20))
    mensajes_compilacion: Mapped[str] = mapped_column(Text, default="")
    fallo_sistema: Mapped[str] = mapped_column(Text, default="")
    casos_superados: Mapped[int] = mapped_column(default=0)
    casos_totales: Mapped[int] = mapped_column(default=0)
    segundos: Mapped[float] = mapped_column(default=0)
    iniciada: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    terminada: Mapped[datetime] = columna_fecha()

    resultados: Mapped[list["ResultadoCaso"]] = relationship(
        order_by="ResultadoCaso.id"
    )
    analisis: Mapped["Analisis | None"] = relationship(
        cascade="all, delete-orphan"
    )
    retroalimentacion: Mapped["Retroalimentacion | None"] = relationship()


class Retroalimentacion(Base):
    """Borrador de la IA y su revisión. El estudiante solo ve lo publicado."""

    __tablename__ = "retroalimentaciones"

    id: Mapped[int] = mapped_column(primary_key=True)
    evaluacion_id: Mapped[int] = mapped_column(
        ForeignKey("evaluaciones.id"), unique=True
    )
    # pendiente | generando | borrador | fallo | publicada
    estado: Mapped[str] = mapped_column(
        String(20), default="pendiente", index=True
    )
    modelo: Mapped[str] = mapped_column(String(80), default="")
    version_instrucciones: Mapped[str] = mapped_column(String(20), default="")
    informe_ia: Mapped[dict | None] = mapped_column(JSON)  # original, intacto
    resumen: Mapped[str] = mapped_column(Text, default="")
    fortalezas: Mapped[str] = mapped_column(Text, default="")
    tokens_entrada: Mapped[int | None]
    tokens_salida: Mapped[int | None]
    segundos: Mapped[float | None]
    fallo: Mapped[str] = mapped_column(Text, default="")
    creada: Mapped[datetime] = columna_fecha()
    intentada: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revisor_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    publicada: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    observaciones: Mapped[list["Observacion"]] = relationship(
        order_by="Observacion.id", cascade="all, delete-orphan"
    )


class Observacion(Base):
    __tablename__ = "observaciones"

    id: Mapped[int] = mapped_column(primary_key=True)
    retroalimentacion_id: Mapped[int] = mapped_column(
        ForeignKey("retroalimentaciones.id"), index=True
    )
    origen: Mapped[str] = mapped_column(String(10))  # ia | docente
    tipo: Mapped[str] = mapped_column(String(30))
    linea: Mapped[int]
    explicacion: Mapped[str] = mapped_column(Text)
    sugerencia: Mapped[str] = mapped_column(Text)
    # Texto que propuso la IA, para medir cuánto corrige el docente.
    explicacion_ia: Mapped[str | None] = mapped_column(Text)
    sugerencia_ia: Mapped[str | None] = mapped_column(Text)
    # correcta | incorrecta, según el docente. Solo para las de la IA.
    valoracion: Mapped[str | None] = mapped_column(String(20))


class Analisis(Base):
    """Análisis estático de una evaluación cuyo código compiló."""

    __tablename__ = "analisis"

    id: Mapped[int] = mapped_column(primary_key=True)
    evaluacion_id: Mapped[int] = mapped_column(
        ForeignKey("evaluaciones.id"), unique=True
    )
    estado: Mapped[str] = mapped_column(String(20))  # completo | fallo
    fallo: Mapped[str] = mapped_column(Text, default="")
    herramientas: Mapped[str] = mapped_column(String(100), default="")
    # Las medidas quedan vacías si el análisis falló: no equivalen a cero.
    segundos: Mapped[float | None]
    total_alertas: Mapped[int | None]
    lineas_codigo: Mapped[int | None]
    total_funciones: Mapped[int | None]
    complejidad_maxima: Mapped[int | None]
    complejidad_promedio: Mapped[float | None]
    duplicacion: Mapped[float | None]  # porcentaje
    funciones: Mapped[list | None] = mapped_column(JSON)
    creado: Mapped[datetime] = columna_fecha()

    hallazgos: Mapped[list["Hallazgo"]] = relationship(
        order_by="Hallazgo.id", cascade="all, delete-orphan"
    )


class Hallazgo(Base):
    __tablename__ = "hallazgos"

    id: Mapped[int] = mapped_column(primary_key=True)
    analisis_id: Mapped[int] = mapped_column(
        ForeignKey("analisis.id"), index=True
    )
    linea: Mapped[int]
    columna: Mapped[int]
    severidad: Mapped[str] = mapped_column(String(20))
    regla: Mapped[str] = mapped_column(String(80), index=True)
    mensaje: Mapped[str] = mapped_column(Text)


class ResultadoCaso(Base):
    __tablename__ = "resultados_caso"

    id: Mapped[int] = mapped_column(primary_key=True)
    evaluacion_id: Mapped[int] = mapped_column(
        ForeignKey("evaluaciones.id"), index=True
    )
    caso_id: Mapped[int] = mapped_column(ForeignKey("casos_prueba.id"))
    veredicto: Mapped[str] = mapped_column(String(30))
    salida_obtenida: Mapped[str] = mapped_column(Text)
    errores: Mapped[str] = mapped_column(Text)
    segundos: Mapped[float]

    caso: Mapped[CasoPrueba] = relationship()
