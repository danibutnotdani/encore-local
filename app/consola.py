"""Modo consola de Encore local.

Uso:  python -m app.consola
Escriba /reiniciar para empezar de cero y /salir para terminar.
"""

from src.dialogo import Encore, Estado


def main() -> None:
    encore = Encore.cargar()
    estado = Estado()
    print("Encore: el asistente de PSI con un clasificador de intenciones. Escriba /reiniciar para empezar de nuevo o /salir para terminar.\n")
    while True:
        try:
            mensaje = input("Usted: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if mensaje.strip().lower() == "/salir":
            break
        r = encore.responder(estado, mensaje)
        print(f"Encore: {r.texto}")
        print(f"        [{r.intencion} · confianza {r.confianza:.2f} · pendiente: {estado.pregunta_pendiente}]\n")


if __name__ == "__main__":
    main()
