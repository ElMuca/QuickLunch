from django.shortcuts import render

def index(request):
    eleccion = ""
    mensaje = "Todavía no seleccionas un almuerzo."
    confirmado = False

    if request.method == "POST":
        accion = request.POST.get("accion")
        eleccion = request.POST.get("almuerzo", "")

        if accion == "elegir":
            mensaje = "Selección pendiente de confirmar."

        elif accion == "confirmar" and eleccion:
            confirmado = True
            mensaje = "Pedido confirmado en esta demostración."

        elif accion == "cancelar":
            eleccion = ""
            mensaje = "Selección limpiada."

    return render(request, "index.html", {"eleccion": eleccion,"mensaje": mensaje,"confirmado": confirmado})