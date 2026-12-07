"""Datos que la API recibe."""

import re
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

from ia.esquema import TipoObservacion


def _sin_nulos(texto):
    # PostgreSQL no admite el carácter nulo en columnas de texto.
    if "\x00" in texto:
        raise ValueError("El texto contiene caracteres no permitidos.")
    return texto


Texto = Annotated[str, AfterValidator(_sin_nulos)]


class Acceso(BaseModel):
    # Correo o código anónimo.
    codigo: Texto = Field(max_length=120)
    clave: str = Field(max_length=100)


CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _correo(valor):
    valor = valor.strip().lower()
    if not CORREO.match(valor):
        raise ValueError("Escribe un correo electrónico válido.")
    return valor


def _normalizar(valor):
    return " ".join(valor.split())


def _no_vacio(valor):
    valor = _normalizar(valor)
    if not valor:
        raise ValueError("No puede estar vacío.")
    return valor


# Sin espacios de más. El obligatorio, además, no puede quedar en blanco.
Nombre = Annotated[Texto, AfterValidator(_normalizar)]
NombreObligatorio = Annotated[Texto, AfterValidator(_no_vacio)]


class Registro(BaseModel):
    correo: Annotated[Texto, AfterValidator(_correo)] = Field(max_length=120)
    nombres: NombreObligatorio = Field(min_length=1, max_length=120)
    apellidos: NombreObligatorio = Field(min_length=1, max_length=120)
    apodo: Nombre = Field("", max_length=40)
    clave: str = Field(min_length=8, max_length=100)
    codigo_inscripcion: Texto = Field(min_length=1, max_length=30)
    consentimiento: bool
    version_consentimiento: str = Field(max_length=20)


class Unirse(BaseModel):
    codigo_inscripcion: Texto = Field(min_length=1, max_length=30)


class InscripcionNueva(BaseModel):
    grupo_id: int
    vence: date | None = None


class InscripcionCambio(BaseModel):
    activo: bool | None = None
    vence: date | None = None  # nulo y presente: quita la fecha de vencimiento


class CursoNuevo(BaseModel):
    nombre: NombreObligatorio = Field(min_length=1, max_length=120)
    gestion: NombreObligatorio = Field(min_length=1, max_length=20)  # por ejemplo 1/2027


class CursoCambio(BaseModel):
    nombre: NombreObligatorio | None = Field(None, min_length=1, max_length=120)
    gestion: NombreObligatorio | None = Field(None, min_length=1, max_length=20)
    activo: bool | None = None
    mostrar_nombres: bool | None = None


class MiembroCurso(BaseModel):
    usuario: Texto = Field(min_length=1, max_length=120)  # correo o código
    # Paralelos que dicta; None si dicta todos los del curso.
    grupos: list[int] | None = Field(default=None, max_length=100)


class NotaDocente(BaseModel):
    # None borra la nota.
    nota: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)


class AlcanceDocente(BaseModel):
    grupos: list[int] | None = Field(default=None, max_length=100)


class DocenteNuevo(BaseModel):
    correo: Annotated[Texto, AfterValidator(_correo)] = Field(max_length=120)
    nombres: NombreObligatorio = Field(min_length=1, max_length=120)
    apellidos: NombreObligatorio = Field(min_length=1, max_length=120)
    clave: str = Field(min_length=8, max_length=100)
    administrador: bool = False


class DocenteCambio(BaseModel):
    clave: str | None = Field(None, min_length=8, max_length=100)
    activo: bool | None = None
    administrador: bool | None = None


class GrupoNuevo(BaseModel):
    curso_id: int
    nombre: Texto = Field(min_length=1, max_length=80)
    tipo: Literal["experimental", "control"]


class GrupoCambio(BaseModel):
    nombre: Texto | None = Field(None, min_length=1, max_length=80)
    tipo: Literal["experimental", "control"] | None = None


class EstudianteNuevo(BaseModel):
    """Cuenta creada por el docente, sin correo."""

    grupo_id: int
    codigo: Texto = Field(min_length=3, max_length=40)
    clave: str = Field(min_length=8, max_length=100)


class EstudianteCambio(BaseModel):
    codigo: Texto | None = Field(None, min_length=3, max_length=40)
    correo: Annotated[Texto, AfterValidator(_correo)] | None = Field(
        None, max_length=120)
    nombres: NombreObligatorio | None = Field(None, min_length=1, max_length=120)
    apellidos: NombreObligatorio | None = Field(None, min_length=1, max_length=120)
    apodo: Nombre | None = Field(None, max_length=40)
    clave: str | None = Field(None, min_length=8, max_length=100)


class MatriculaCambio(BaseModel):
    grupo_id: int | None = None
    activa: bool | None = None

class CasoNuevo(BaseModel):
    nombre: Texto = Field(min_length=1, max_length=100)
    entrada: Texto = Field(max_length=65536)
    salida: Texto = Field(max_length=65536)
    oculto: bool = False


class PracticaNueva(BaseModel):
    curso_id: int
    titulo: Texto = Field(min_length=1, max_length=200)
    grupo: Nombre = Field("", max_length=120)
    enunciado: Texto = Field(min_length=1, max_length=20000)
    formato_entrada: Texto = Field("", max_length=4000)
    formato_salida: Texto = Field("", max_length=4000)
    lenguaje: Literal["cpp", "python", "java", "csharp", "pascal"] = "cpp"
    limite_segundos: int = Field(2, ge=1, le=10)
    limite_memoria_mb: int = Field(256, ge=32, le=512)
    publicada: bool = False
    fecha_limite: datetime | None = None
    casos: list[CasoNuevo] = Field(min_length=1, max_length=50)


class ObservacionRevisada(BaseModel):
    id: int | None = None  # vacío en las que agrega el docente
    tipo: TipoObservacion
    linea: int = Field(0, ge=0, le=100000)
    explicacion: Texto = Field(min_length=1, max_length=4000)
    sugerencia: Texto = Field("", max_length=4000)
    valoracion: Literal["correcta", "incorrecta"] | None = None


class Revision(BaseModel):
    resumen: Texto = Field("", max_length=4000)
    fortalezas: Texto = Field("", max_length=4000)
    observaciones: list[ObservacionRevisada] = Field(max_length=30)
    publicar: bool = False


class EntregaNueva(BaseModel):
    practica_id: int
    codigo: Texto = Field(min_length=1, max_length=65536)
