"""Contexto compartido que permite identificar el horario simulado."""

from .services import hora_demo


def modo_demo(request) -> dict:
    """Permite mostrar un aviso cuando la hora es simulada."""
    return {'hora_demo': hora_demo()}
