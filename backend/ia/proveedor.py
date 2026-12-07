"""Elige el proveedor de IA según PROVEEDOR_IA en backend/.env: `claude`
(predeterminado) o `gemini`. El resto del sistema solo usa este módulo."""

import os

from . import claude, gemini

ErrorTemporal = claude.ErrorTemporal


def nombre():
    return "gemini" if os.environ.get("PROVEEDOR_IA", "").lower() == "gemini" \
        else "claude"


def _activo():
    return gemini if nombre() == "gemini" else claude


def configurada():
    return _activo().configurada()


def modelo():
    return _activo().modelo()


def generar(datos):
    return _activo().generar(datos)
