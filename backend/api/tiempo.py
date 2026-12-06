"""Fechas: en la base todo está en UTC; los días se cuentan en hora de Bolivia."""

from datetime import datetime, time, timedelta, timezone

ZONA = timezone(timedelta(hours=-4))  # Bolivia, sin horario de verano


def en_utc(momento):
    """SQLite no conserva la zona horaria."""
    if momento.tzinfo is None:
        return momento.replace(tzinfo=timezone.utc)
    return momento.astimezone(timezone.utc)


def inicio_del_dia(dia):
    return datetime.combine(dia, time(), ZONA).astimezone(timezone.utc)


def fin_del_dia(dia):
    """El instante en que termina ese día, es decir, empieza el siguiente."""
    return inicio_del_dia(dia + timedelta(days=1))
