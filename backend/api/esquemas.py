"""Datos que la API recibe."""

import re
from datetime import date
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


class Registro(BaseModel):
    correo: Annotated[Texto, AfterValidator(_correo)] = Field(max_length=120)
    clave: str = Field(min_length=8, max_length=100)
    codigo_inscripcion: Texto = Field(min_length=1, max_length=30)
    consentimiento: bool
    version_consentimiento: str = Field(max_length=20)


class InscripcionNueva(BaseModel):
    grupo_id: int
    vence: date | None = None


class InscripcionCambio(BaseModel):
    activo: bool | None = None
    vence: date | None = None  # nulo y presente: quita la fecha de vencimiento


class GrupoNuevo(BaseModel):
    nombre: Texto = Field(min_length=1, max_length=80)
    tipo: Literal["experimental", "control"]


class GrupoCambio(BaseModel):
    nombre: Texto | None = Field(None, min_length=1, max_length=80)
    tipo: Literal["experimental", "control"] | None = None


class UsuarioNuevo(BaseModel):
    codigo: Texto = Field(min_length=3, max_length=40)
    clave: str = Field(min_length=8, max_length=100)
    rol: Literal["estudiante", "docente"] = "estudiante"
    grupo_id: int | None = None


class UsuarioCambio(BaseModel):
    codigo: Texto | None = Field(None, min_length=3, max_length=40)
    correo: Annotated[Texto, AfterValidator(_correo)] | None = Field(
        None, max_length=120)
    clave: str | None = Field(None, min_length=8, max_length=100)
    grupo_id: int | None = None
    activo: bool | None = None


class CasoNuevo(BaseModel):
    nombre: Texto = Field(min_length=1, max_length=100)
    entrada: Texto = Field(max_length=65536)
    salida: Texto = Field(max_length=65536)
    oculto: bool = False


class PracticaNueva(BaseModel):
    titulo: Texto = Field(min_length=1, max_length=200)
    enunciado: Texto = Field(min_length=1, max_length=20000)
    formato_entrada: Texto = Field("", max_length=4000)
    formato_salida: Texto = Field("", max_length=4000)
    lenguaje: Literal["cpp"] = "cpp"
    limite_segundos: int = Field(2, ge=1, le=10)
    limite_memoria_mb: int = Field(256, ge=32, le=512)
    publicada: bool = False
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
