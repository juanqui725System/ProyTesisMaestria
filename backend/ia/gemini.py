"""Generación con la API de Gemini (Google AI Studio). Pensado para pruebas
con el plan gratuito; la validación debe hacerse con un solo modelo fijo."""

import json
import os
import time

import httpx
from pydantic import ValidationError

from .claude import ErrorTemporal
from .contexto import INSTRUCCIONES, construir_mensaje
from .esquema import Informe

MODELO_PREDETERMINADO = "gemini-3.5-flash-lite"
URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"


def modelo():
    return os.environ.get("MODELO_GEMINI") or MODELO_PREDETERMINADO


def configurada():
    return bool(os.environ.get("GEMINI_API_KEY"))


def _instrucciones():
    # El formato se pide en el texto y se valida al recibirlo.
    esquema = json.dumps(Informe.model_json_schema(), ensure_ascii=False)
    return (
        f"{INSTRUCCIONES}\n\nResponde únicamente con un objeto JSON que cumpla "
        f"este esquema JSON, sin texto adicional:\n{esquema}"
    )


def generar(datos):
    """Devuelve el informe y los datos de la llamada, igual que Claude."""
    elegido = modelo()
    cuerpo = {
        "systemInstruction": {"parts": [{"text": _instrucciones()}]},
        "contents": [
            {"role": "user", "parts": [{"text": construir_mensaje(datos)}]}
        ],
        "generationConfig": {
            "responseMimeType": "application/json",
            "maxOutputTokens": 16000,
        },
    }
    inicio = time.monotonic()
    try:
        respuesta = httpx.post(
            URL.format(elegido), json=cuerpo, timeout=120,
            headers={"x-goog-api-key": os.environ.get("GEMINI_API_KEY", "")})
    except httpx.HTTPError as error:
        raise ErrorTemporal(f"{type(error).__name__}: {error}") from error

    if respuesta.status_code in (401, 403, 404, 429) or respuesta.status_code >= 500:
        raise ErrorTemporal(f"Gemini {respuesta.status_code}: {respuesta.text[:300]}")
    if respuesta.status_code == 400:
        if "API key" in respuesta.text:
            raise ErrorTemporal(f"Gemini 400: {respuesta.text[:300]}")
        raise ValueError(f"Gemini rechazó la petición: {respuesta.text[:300]}")

    datos_respuesta = respuesta.json()
    candidatos = datos_respuesta.get("candidates")
    if not candidatos:
        motivo = (datos_respuesta.get("promptFeedback") or {}).get("blockReason")
        raise ValueError(f"Gemini no devolvió respuesta ({motivo or 'vacía'}).")
    candidato = candidatos[0]
    if candidato.get("finishReason") != "STOP":
        raise ValueError(
            f"El modelo no completó la respuesta ({candidato.get('finishReason')}).")
    texto = "".join(
        parte.get("text", "") for parte in candidato["content"]["parts"]
        if not parte.get("thought"))
    try:
        informe = Informe.model_validate_json(texto)
    except ValidationError as error:
        raise ValueError(f"La respuesta no cumple el formato: {error}") from error

    uso = datos_respuesta.get("usageMetadata", {})
    return {
        "informe": informe.model_dump(),
        "modelo": datos_respuesta.get("modelVersion") or elegido,
        "tokens_entrada": uso.get("promptTokenCount", 0),
        "tokens_salida": uso.get("candidatesTokenCount", 0)
        + uso.get("thoughtsTokenCount", 0),
        "segundos": round(time.monotonic() - inicio, 3),
    }
