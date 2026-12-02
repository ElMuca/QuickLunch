from .services import hora_demo


def modo_demo(request):
    """Permite mostrar un aviso en todas las páginas cuando la hora es simulada."""
    return {'hora_demo': hora_demo()}
