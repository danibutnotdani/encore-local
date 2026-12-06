"""Gestor de diálogo: clasificador + contexto de varios turnos + respuestas.

Flujo de cada turno (Chatbot.responder):
  recibir -> procesar -> clasificar -> consultar contexto -> decidir -> mostrar -> actualizar estado

El contexto es una máquina de estados sencilla: el bot recuerda unos "slots"
(tipo_conexion, detecta_redes, mensaje_error) y, sobre todo, la pregunta que dejó
pendiente. Así una respuesta corta como «sí», «wifi» o «ya lo hice» se interpreta según
lo que se preguntó, aunque por sí sola no diga nada al clasificador.
"""

import json
import os
import random
import re
from dataclasses import dataclass, field
from pathlib import Path

import joblib

from src.preprocesamiento import normalizar

RAIZ = Path(__file__).resolve().parent.parent

# Las intenciones que son soporte de red. Saludo, despedida, reinicio y fuera de dominio
# no lo son: PSI las deja pasar a su asistente general (atendido = False).
DOMINIO_RED = {
    "sin_internet",
    "wifi_no_conecta",
    "wifi_no_aparece",
    "internet_lento",
    "ip_conflicto_dhcp",
    "dns_falla",
    "ethernet_no_funciona",
    "contrasena_wifi",
    "impresora_red",
}

# Si las dos intenciones más probables están a menos de esta distancia, no adivinamos:
# preguntamos cuál de las dos es. Valor fijo, elegido a mano; el umbral de "no sé" sí se
# ajusta con validación cruzada (src/entrenar.py).
MARGEN_ACLARACION = 0.10

# Una respuesta corta se interpreta por contexto; un mensaje largo es un tema nuevo.
PALABRAS_RESPUESTA_CORTA = 6

COMANDO_REINICIO = {"/reiniciar", "/reset"}

_NEGATIVA = re.compile(r"^(no|nop|nel|nada|tampoco|negativo|ninguno|aun no|todavia no)\b|sigue igual|no funciona|no sirv|igual que antes")
_AFIRMATIVA = re.compile(r"^(si|sip|claro|correcto|afirmativo|asi es|simon|ok|exacto|ya funciona|ya quedo|ya jala|funciona)\b")
_HECHO = re.compile(r"^(ya|listo|hecho)\b")
_WIFI = re.compile(r"\b(wifi|wi fi|inalambric\w*|wireless|wlan)\b")
_CABLE = re.compile(r"\b(cable|ethernet|alambric\w*|cablead\w*|nodo|rj45)\b")
_PRIMERA = re.compile(r"^(1|la primera|primera|el primero|primero|la 1)$")
_SEGUNDA = re.compile(r"^(2|la segunda|segunda|el segundo|segundo|la 2)$")


@dataclass
class Estado:
    """Lo que el bot recuerda de una conversación."""

    tipo_conexion: str | None = None  # "wifi" o "ethernet"
    detecta_redes: bool | None = None  # ¿el equipo ve la red inalámbrica?
    mensaje_error: str | None = None  # el texto de error que reportó la persona
    pregunta_pendiente: str | None = None  # qué preguntó el bot en el turno anterior
    candidatos: list[str] = field(default_factory=list)  # las opciones de una aclaración
    ultima_intencion: str | None = None
    turnos: int = 0


@dataclass
class Respuesta:
    intencion: str
    confianza: float
    texto: str
    atendido: bool  # True si fue soporte de red; False si fue fallback o no es de redes


def respuesta_corta(texto: str) -> str | None:
    """'si', 'no' o 'hecho' si el texto (normalizado) es una respuesta corta; si no, None."""
    if len(texto.split()) > PALABRAS_RESPUESTA_CORTA:
        return None
    # El orden importa: «ya lo hice pero sigue igual» es un no, y «ya funciona» es un sí.
    if _NEGATIVA.search(texto):
        return "no"
    if _AFIRMATIVA.search(texto):
        return "si"
    if _HECHO.search(texto):
        return "hecho"
    return None


def tipo_conexion(texto: str) -> str | None:
    if _WIFI.search(texto):
        return "wifi"
    if _CABLE.search(texto):
        return "ethernet"
    return None


class Chatbot:
    def __init__(self, modelo, umbral: float, respuestas: dict, semilla: int | None = None):
        self.modelo = modelo
        self.umbral = umbral
        self.textos = respuestas
        self.azar = random.Random(semilla)
        url = os.environ.get("ENLACE_SOLICITUD")
        # En PSI la variable trae la ruta real de la solicitud de cómputo; fuera de PSI, texto genérico.
        self.solicitud = f"abre una [solicitud de soporte]({url})" if url else "abre una solicitud de soporte con el área de cómputo"

    @classmethod
    def cargar(cls, semilla: int | None = None) -> "Chatbot":
        config = json.loads((RAIZ / "models" / "config.json").read_text())
        modelo = joblib.load(RAIZ / "models" / f"{config['modelo']}.joblib")
        respuestas = json.loads((RAIZ / "src" / "respuestas.json").read_text())
        return cls(modelo, config["umbral"], respuestas, semilla)

    # --- utilidades de texto ------------------------------------------------------

    def _elegir(self, lista: list[str], **valores) -> str:
        """Una variante al azar, con sus huecos llenos ({solicitud}, {opcion_a}...)."""
        valores = {"solicitud": self.solicitud, "solicitud_mayuscula": self.solicitud[0].upper() + self.solicitud[1:], **valores}
        return self.azar.choice(lista).format(**valores)

    def _di(self, intencion: str) -> str:
        return self._elegir(self.textos["intenciones"][intencion]["respuestas"])

    def _sistema(self, clave: str, **valores) -> str:
        return self._elegir(self.textos["sistema"][clave], **valores)

    def _pregunta(self, estado: Estado, clave: str) -> str:
        estado.pregunta_pendiente = clave
        return self._elegir(self.textos["preguntas"][clave])

    # --- clasificación ------------------------------------------------------------

    def clasificar(self, texto: str) -> list[tuple[str, float]]:
        """Todas las intenciones con su probabilidad, de mayor a menor."""
        probas = self.modelo.predict_proba([texto])[0]
        return sorted(zip(self.modelo.classes_, map(float, probas)), key=lambda p: -p[1])

    # --- turno --------------------------------------------------------------------

    def responder(self, estado: Estado, mensaje: str) -> Respuesta:
        estado.turnos += 1
        texto = normalizar(mensaje)  # procesar
        if not texto:
            return Respuesta("vacio", 0.0, self._sistema("vacio"), False)
        if mensaje.strip().lower() in COMANDO_REINICIO:
            return self._reiniciar(estado, 1.0)

        ranking = self.clasificar(mensaje)  # clasificar
        # Los slots se llenan con cualquier mensaje: «no tengo internet en el wifi» ya dice el medio.
        estado.tipo_conexion = tipo_conexion(texto) or estado.tipo_conexion

        # Consultar contexto: si hay una pregunta pendiente, primero intentamos leer el
        # mensaje como su respuesta. Si no encaja, es un tema nuevo y se olvida la pregunta.
        if estado.pregunta_pendiente:
            contextual = self._responder_pendiente(estado, texto, mensaje, ranking)
            if contextual:
                return contextual
            estado.pregunta_pendiente = None
            estado.candidatos = []

        intencion, confianza = ranking[0]  # decidir
        if confianza < self.umbral:
            # Confianza baja: si al menos sabemos el medio («el wifi no funciona»), pedimos
            # aclaración siguiendo la ruta de "sin internet", que pregunta el dato que falta.
            # Si no entendimos nada, lo admitimos.
            if tipo_conexion(texto):
                return self._atender(estado, "sin_internet", confianza)
            return Respuesta("fallback", confianza, self._sistema("fallback"), False)
        segunda, conf_segunda = ranking[1]
        if intencion in DOMINIO_RED and segunda in DOMINIO_RED and conf_segunda >= self.umbral and confianza - conf_segunda < MARGEN_ACLARACION:
            estado.pregunta_pendiente = "aclaracion"
            estado.candidatos = [intencion, segunda]
            descripciones = self.textos["descripciones"]
            texto_aclaracion = self._sistema("aclaracion", opcion_a=descripciones[intencion], opcion_b=descripciones[segunda])
            return Respuesta(intencion, confianza, texto_aclaracion, True)
        if intencion == "reiniciar":
            return self._reiniciar(estado, confianza)
        return self._atender(estado, intencion, confianza)

    def _reiniciar(self, estado: Estado, confianza: float) -> Respuesta:
        estado.__init__()  # vuelve a los valores iniciales
        return Respuesta("reiniciar", confianza, self._di("reiniciar"), False)

    def _atender(self, estado: Estado, intencion: str, confianza: float, prefijo: str = "") -> Respuesta:
        """La respuesta de una intención y, si hace falta, la siguiente pregunta (actualizar estado)."""
        # Si seguimos en la misma intención (se acaba de contestar su pregunta), no repetimos la introducción.
        intro = [] if estado.ultima_intencion == intencion else [self._di(intencion)]
        estado.ultima_intencion = intencion
        estado.pregunta_pendiente = None
        partes = [prefijo] if prefijo else []

        if intencion == "sin_internet":
            # Sin saber el medio no hay un solo diagnóstico: preguntamos lo que falta.
            if estado.tipo_conexion is None:
                partes += [*intro, self._pregunta(estado, "tipo_conexion")]
            elif estado.tipo_conexion == "ethernet":
                return self._atender(estado, "ethernet_no_funciona", confianza, prefijo)
            elif estado.detecta_redes is None:
                partes += [*intro, self._pregunta(estado, "detecta_redes")]
            else:
                siguiente = "wifi_no_conecta" if estado.detecta_redes else "wifi_no_aparece"
                return self._atender(estado, siguiente, confianza, prefijo)
        elif intencion == "wifi_no_conecta":
            estado.tipo_conexion, estado.detecta_redes = "wifi", True
            partes += [self._di(intencion), self._pregunta(estado, "mensaje_error")]
        elif intencion == "wifi_no_aparece":
            estado.tipo_conexion, estado.detecta_redes = "wifi", False
            partes += [self._di(intencion), self._pregunta(estado, "resuelto")]
        elif intencion in ("internet_lento", "ip_conflicto_dhcp"):
            # Un reinicio resuelve muchos de estos casos (y renueva la IP): se pregunta antes de dar más pasos.
            partes += [self._di(intencion), self._pregunta(estado, "ya_reinicio")]
        elif intencion in ("dns_falla", "impresora_red", "contrasena_wifi"):
            partes += [self._di(intencion), self._pregunta(estado, "resuelto")]
        elif intencion == "ethernet_no_funciona":
            estado.tipo_conexion = "ethernet"
            partes += [self._di(intencion), self._pregunta(estado, "resuelto")]
        else:  # saludo, despedida, fuera_de_dominio: respuesta sin pregunta
            partes.append(self._di(intencion))
            if intencion == "despedida":
                estado.__init__()

        return Respuesta(intencion, confianza, "\n\n".join(partes), intencion in DOMINIO_RED)

    def _responder_pendiente(self, estado: Estado, texto: str, mensaje: str, ranking: list[tuple[str, float]]) -> Respuesta | None:
        """Interpreta el mensaje como respuesta a la pregunta pendiente; None si no lo es."""
        pendiente = estado.pregunta_pendiente
        corta = respuesta_corta(texto)
        # Lo decide el contexto, no el modelo: por eso la confianza es 1.
        contexto = lambda t: Respuesta(estado.ultima_intencion or "contexto", 1.0, t, True)  # noqa: E731

        if pendiente == "tipo_conexion":
            medio = tipo_conexion(texto)
            if medio and len(texto.split()) <= PALABRAS_RESPUESTA_CORTA:
                estado.tipo_conexion = medio
                return self._atender(estado, "sin_internet", 1.0)
        elif pendiente == "detecta_redes" and corta in ("si", "no"):
            estado.detecta_redes = corta == "si"
            return self._atender(estado, "wifi_no_conecta" if estado.detecta_redes else "wifi_no_aparece", 1.0)
        elif pendiente == "mensaje_error":
            if corta == "no":
                return contexto(self._sistema("sin_error") + "\n\n" + self._pregunta(estado, "resuelto"))
            # Cualquier otro texto es el mensaje de error. Lo clasificamos con el mismo modelo:
            # «contraseña incorrecta» o «sin IP válida» llevan a otra intención más precisa.
            estado.mensaje_error = mensaje.strip()
            intencion, confianza = ranking[0]
            if intencion in {"contrasena_wifi", "ip_conflicto_dhcp", "dns_falla"} and confianza >= self.umbral:
                prefijo = self._sistema("con_error", mensaje_error=estado.mensaje_error, descripcion=self.textos["descripciones"][intencion])
                return self._atender(estado, intencion, confianza, prefijo)
            return contexto(self._sistema("error_anotado") + "\n\n" + self._pregunta(estado, "resuelto"))
        elif pendiente == "ya_reinicio" and corta:
            if corta == "no":
                return contexto(self._sistema("reiniciar_primero"))  # la pregunta sigue pendiente
            pasos = "pasos_lento" if estado.ultima_intencion == "internet_lento" else "pasos_ip"
            return contexto(self._sistema(pasos) + "\n\n" + self._pregunta(estado, "resuelto"))
        elif pendiente == "resuelto" and corta:
            if corta == "hecho":
                return contexto(self._sistema("resuelto_hecho"))  # «ya lo hice» no dice si funcionó
            if corta == "si":
                texto_respuesta = self._sistema("resuelto_si")
                estado.__init__()  # problema resuelto: se limpia el contexto
                return Respuesta("resuelto", 1.0, texto_respuesta, True)
            estado.pregunta_pendiente = None
            return contexto(self._sistema("escalar"))
        elif pendiente == "aclaracion":
            elegido = None
            if _PRIMERA.match(texto):
                elegido = estado.candidatos[0]
            elif _SEGUNDA.match(texto):
                elegido = estado.candidatos[1]
            elif ranking[0][0] in estado.candidatos:
                elegido = ranking[0][0]
            if elegido:
                estado.candidatos = []
                return self._atender(estado, elegido, 1.0)
        return None
