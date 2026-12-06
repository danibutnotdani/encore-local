"""Servicio HTTP mínimo que expone el mismo diálogo (src/dialogo.py) a otros sistemas.

POST /mensaje   {"conversacionId": "...", "mensaje": "..."}
             -> {"intencion": "...", "confianza": 0.93, "respuesta": "...", "atendido": true, "varias": false}
GET  /salud     -> {"ok": true}

`atendido` es false cuando el bot no entendió (fallback) o cuando el mensaje no es una
duda de uso de PSI (saludo, despedida, reinicio, fuera de dominio, o un dato propio o una
acción que hay que hacer en la cuenta de la persona): quien llama decide qué hacer con él.
Una intención `accion_*` dice qué herramienta de PSI tomar; solo llega con confianza ≥
umbral_accion (por debajo llega como `accion_o_dato_propio`). `varias` es true si el mensaje
pide más de una acción. El estado de cada conversación vive en memoria y expira tras unos
minutos sin mensajes, porque el contexto solo importa durante unos cuantos turnos.

El estado en memoria exige UNA sola instancia: dos copias no compartirían las conversaciones.

Solo usa la biblioteca estándar. Uso:  python -m app.servidor
Variables: PUERTO (8000 por omisión), ESCUCHAR (0.0.0.0 por omisión).
"""

import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from src.dialogo import Chatbot, Estado

EXPIRACION_S = 30 * 60
MAX_CONVERSACIONES = 10_000
MAX_MENSAJE = 2000
MAX_CUERPO = 16_384

chatbot = Chatbot.cargar()
conversaciones: dict[str, tuple[Estado, float]] = {}
candado = threading.Lock()


def obtener_estado(conversacion_id: str) -> Estado:
    """El estado de la conversación (o uno nuevo); de paso, olvida los vencidos."""
    ahora = time.monotonic()
    for clave in [c for c, (_, t) in conversaciones.items() if ahora - t > EXPIRACION_S]:
        del conversaciones[clave]
    if conversacion_id not in conversaciones and len(conversaciones) >= MAX_CONVERSACIONES:
        # Tope de memoria: se descarta la conversación más antigua.
        del conversaciones[min(conversaciones, key=lambda c: conversaciones[c][1])]
    estado = conversaciones.get(conversacion_id, (Estado(), ahora))[0]
    conversaciones[conversacion_id] = (estado, ahora)
    return estado


def atender(cuerpo: dict) -> tuple[int, dict]:
    conversacion_id, mensaje = cuerpo.get("conversacionId"), cuerpo.get("mensaje")
    if not isinstance(conversacion_id, str) or not 0 < len(conversacion_id) <= 200:
        return 400, {"error": "conversacionId debe ser un texto de 1 a 200 caracteres"}
    if not isinstance(mensaje, str) or not 0 < len(mensaje) <= MAX_MENSAJE:
        return 400, {"error": f"mensaje debe ser un texto de 1 a {MAX_MENSAJE} caracteres"}
    # Un candado global: los turnos de una misma conversación no deben mezclarse, y el
    # clasificador tarda milisegundos, así que serializar no es un cuello de botella.
    with candado:
        estado = obtener_estado(conversacion_id)
        r = chatbot.responder(estado, mensaje)
        # Los datos de una acción los lleva quien llama (PSI guarda su borrador): aquí cada
        # mensaje se clasifica de nuevo, para que «el lunes» no se tome por el dato de una
        # acción que PSI ya cerró o abandonó.
        estado.accion, estado.datos = None, {}
    return 200, {
        "intencion": r.intencion,
        "confianza": round(r.confianza, 4),
        "respuesta": r.texto,
        "atendido": r.atendido,
        "varias": r.varias,
    }


class Manejador(BaseHTTPRequestHandler):
    def _responder(self, codigo: int, datos: dict) -> None:
        cuerpo = json.dumps(datos, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self) -> None:
        if self.path == "/salud":
            self._responder(200, {"ok": True})
        else:
            self._responder(404, {"error": "no existe"})

    def do_POST(self) -> None:
        if self.path != "/mensaje":
            return self._responder(404, {"error": "no existe"})
        largo = int(self.headers.get("content-length") or 0)
        if not 0 < largo <= MAX_CUERPO:
            return self._responder(400, {"error": "cuerpo vacío o demasiado grande"})
        try:
            cuerpo = json.loads(self.rfile.read(largo))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return self._responder(400, {"error": "el cuerpo no es JSON"})
        if not isinstance(cuerpo, dict):
            return self._responder(400, {"error": "el cuerpo debe ser un objeto JSON"})
        self._responder(*atender(cuerpo))


def main() -> None:
    puerto = int(os.environ.get("PUERTO", "8000"))
    # Con la red del anfitrión conviene escuchar solo en una IP interna, no en todas.
    direccion = os.environ.get("ESCUCHAR", "0.0.0.0")
    print(f"Ayuda de PSI escuchando en {direccion}:{puerto}", flush=True)
    ThreadingHTTPServer((direccion, puerto), Manejador).serve_forever()


if __name__ == "__main__":
    main()
