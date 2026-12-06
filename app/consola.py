"""Modo consola del chatbot.

Uso:  python -m app.consola
Escribe /reiniciar para empezar de cero y /salir para terminar.
"""

from src.dialogo import Chatbot, Estado


def main() -> None:
    chatbot = Chatbot.cargar()
    estado = Estado()
    print("Ayuda de PSI: dudas sobre el uso de la plataforma. Escribe /reiniciar para empezar de nuevo o /salir para terminar.\n")
    while True:
        try:
            mensaje = input("Tú: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if mensaje.strip().lower() == "/salir":
            break
        r = chatbot.responder(estado, mensaje)
        print(f"Bot: {r.texto}")
        print(f"     [{r.intencion} · confianza {r.confianza:.2f} · pendiente: {estado.pregunta_pendiente}]\n")


if __name__ == "__main__":
    main()
