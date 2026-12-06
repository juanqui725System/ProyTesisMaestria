"""Generación con la API de Claude."""

import os
import time

import anthropic

from .contexto import INSTRUCCIONES, construir_mensaje
from .esquema import Informe

MODELO_PREDETERMINADO = "claude-opus-5-5"
# Si estos modelos declinan una petición, la API la repite en otro modelo.
CON_RESPALDO = ("claude-opus-5-5", "claude-sonnet-5-5")


class ErrorTemporal(Exception):
    """Fallo ajeno a la entrega: conviene reintentar más tarde."""


def modelo():
    return os.environ.get("MODELO_IA") or MODELO_PREDETERMINADO


def configurada():
    return bool(
        os.environ.get("ANTHROPIC_API_KEY")
        or os.environ.get("ANTHROPIC_AUTH_TOKEN")
    )


def generar(datos):
    """Devuelve el informe y los datos de la llamada."""
    elegido = modelo()
    opciones = {}
    if elegido in CON_RESPALDO:
        opciones = {
            "betas": ["server-side-fallback-2026-07-01"],
            "fallbacks": "default",
        }
    inicio = time.monotonic()
    try:
        respuesta = anthropic.Anthropic(timeout=120).beta.messages.parse(
            model=elegido,
            max_tokens=16000,
            system=INSTRUCCIONES,
            messages=[{"role": "user", "content": construir_mensaje(datos)}],
            output_config={"effort": "medium"},
            output_format=Informe,
            **opciones,
        )
    except (
        anthropic.AuthenticationError, anthropic.PermissionDeniedError,
        anthropic.NotFoundError, anthropic.RateLimitError,
        anthropic.APIConnectionError, anthropic.InternalServerError,
    ) as error:
        raise ErrorTemporal(f"{type(error).__name__}: {error}") from error

    if respuesta.stop_reason != "end_turn" or respuesta.parsed_output is None:
        raise ValueError(
            f"El modelo no completó la respuesta ({respuesta.stop_reason}).")
    return {
        "informe": respuesta.parsed_output.model_dump(),
        "modelo": respuesta.model,  # puede ser el de respaldo
        "tokens_entrada": respuesta.usage.input_tokens,
        "tokens_salida": respuesta.usage.output_tokens,
        "segundos": round(time.monotonic() - inicio, 3),
    }
